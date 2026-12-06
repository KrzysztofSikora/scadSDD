"""Command-line entry point for the vase filter pipeline.

    python -m cad_project.vase_filter.cli build|export|render|validate|all|release|releases|clean

Outputs live in ``output/vase-filter/``: ``stl/<part>.stl`` and
``step/<part>.step`` for foot, module (print ``module_count`` times) and head
in print orientation, plus ``step/assembly.step`` (in use, in the vase).
"""

from __future__ import annotations

import argparse
import json
import logging
import shutil
import sys
from dataclasses import asdict
from pathlib import Path

from build123d import Align, Box, Compound, Pos

from cad_project.exports import ExportOutcome, export_step_file, export_stl_file
from cad_project.releases import ReleaseError, create_release, list_releases
from cad_project.rendering import RenderOutcome, render_scene_png
from cad_project.vase_filter import parameters as p
from cad_project.vase_filter.model import (
    FilterResult,
    build_model,
    print_orientation,
    sponge_envelope,
    vase_glass,
)
from cad_project.vase_filter.validation import REPORT_PATH, build_report, error_report

OUTPUT_ROOT = p.REPO_ROOT / "output" / "vase-filter"
PARTS = ("foot", "module", "head")
STL = {name: OUTPUT_ROOT / "stl" / f"vase-filter-{name}.stl" for name in PARTS}
STEP = {name: OUTPUT_ROOT / "step" / f"vase-filter-{name}.step" for name in PARTS}
ASSEMBLY_STEP = OUTPUT_ROOT / "step" / "vase-filter-assembly.step"
PREVIEWS = {name: OUTPUT_ROOT / "previews" / f"{name}.png"
            for name in ("in-vase", "front", "section-head", "section-foot", "exploded", "print")}
LOG_PATH = OUTPUT_ROOT / "logs" / "build.log"
STL_TOLERANCE_MM = 0.02
STL_ANGULAR_RAD = 0.1
_PETG = [(0.17, 0.17, 0.19), (0.24, 0.24, 0.26)]
_GLASS, _SPONGE, _WATER = (0.62, 0.78, 0.74), (0.20, 0.32, 0.40), (0.80, 0.90, 0.97)

logger = logging.getLogger("cad_project.vase_filter")


def _setup_logging() -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    for h in (logging.FileHandler(LOG_PATH, mode="w", encoding="utf-8"), logging.StreamHandler(sys.stdout)):
        h.setFormatter(fmt)
        logger.addHandler(h)


def _export(r: FilterResult) -> dict[str, ExportOutcome]:
    out: dict[str, ExportOutcome] = {}
    for name, part in print_orientation(r).items():
        out[f"{name}_stl"] = export_stl_file(part, STL[name], tolerance_mm=STL_TOLERANCE_MM,
                                             angular_tolerance_rad=STL_ANGULAR_RAD, absolute=True)
        out[f"{name}_step"] = export_step_file(part, STEP[name])
    out["assembly_step"] = export_step_file(Compound([pt for _, pt in r.assembly()]), ASSEMBLY_STEP)
    for label, o in out.items():
        logger.info("Export %s: %s %s", label, o.status, o.error or o.path)
    return out


def _render(r: FilterResult) -> dict[str, RenderOutcome]:
    d = r.dimensions
    parts = [(pt, _PETG[i % 2]) for i, (_, pt) in enumerate(r.assembly())]
    h = d.vase_height_mm
    glass = vase_glass(d)
    back = Pos(200, 0, h / 2) * Box(400, 400, h + 20)                 # glass behind the column (x > 0)
    plane = Pos(0, 200, h / 2) * Box(400, 400, h + 20)               # keep y > 0 (section on the riser axis)
    st = d.stack
    top_zone = Pos(0, 0, st.seat_z_mm[-1] - 30.0) * Box(400, 400, 100.0, align=(Align.CENTER,) * 2 + (Align.MIN,))
    foot_zone = Pos(0, 0, -5.0) * Box(400, 400, st.seat_z_mm[0] + 30.0, align=(Align.CENTER,) * 2 + (Align.MIN,))
    sponge = sponge_envelope(r)
    expl = []
    for i, (_, pt) in enumerate(r.assembly()):
        expl.append((Pos(0, 0, 25.0 * i) * pt, _PETG[i % 2]))
    print_parts = print_orientation(r)
    spaced = [(Pos(0, 45.0 * (i - 1), 0) * pt, _PETG[0]) for i, pt in enumerate(print_parts.values())]
    out = {
        "in-vase": render_scene_png(parts + [(glass & back, _GLASS)], PREVIEWS["in-vase"],
                                    elevation_deg=25.0, azimuth_deg=205.0),
        "front": render_scene_png(parts + [(glass & back, _GLASS)], PREVIEWS["front"],
                                  elevation_deg=10.0, azimuth_deg=180.0),
        "section-head": render_scene_png([(pt & plane & top_zone, c) for pt, c in parts]
                                         + [(sponge & plane & top_zone, _SPONGE)],
                                         PREVIEWS["section-head"], elevation_deg=5.0, azimuth_deg=270.0),
        "section-foot": render_scene_png([(pt & plane & foot_zone, c) for pt, c in parts]
                                         + [(sponge & plane & foot_zone, _SPONGE)],
                                         PREVIEWS["section-foot"], elevation_deg=5.0, azimuth_deg=270.0),
        "exploded": render_scene_png(expl, PREVIEWS["exploded"], elevation_deg=20.0, azimuth_deg=210.0),
        "print": render_scene_png(spaced, PREVIEWS["print"], elevation_deg=35.0, azimuth_deg=200.0),
    }
    for label, o in out.items():
        logger.info("Preview %s: %s %s", label, o.status, o.error or o.path)
    return out


def _write_report(report: dict) -> None:
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info("Validation report written to %s", REPORT_PATH)
    logger.info("Validation status: %s", report["status"])


def cmd_build(_args: argparse.Namespace) -> int:
    r = build_model()
    for name, pt in (("foot", r.foot), ("module", r.module), ("head", r.head)):
        logger.info("%s OK: volume=%.1f mm^3 bbox=%s", name, pt.volume, pt.bounding_box().size)
    return 0


def cmd_export(_args: argparse.Namespace) -> int:
    outs = _export(build_model())
    return 0 if all(o.status == "passed" for o in outs.values()) else 1


def cmd_render(_args: argparse.Namespace) -> int:
    _render(build_model())
    return 0  # a render failure never fails the pipeline (reported separately)


def _pipeline(do_files: bool) -> int:
    try:
        r = build_model()
    except Exception as exc:  # noqa: BLE001 - reported, never hidden
        logger.error("Build failed: %s", exc)
        _write_report(error_report(exc, "build"))
        return 1
    exports = {k: asdict(v) for k, v in _export(r).items()} if do_files else {}
    previews = {k: asdict(v) for k, v in _render(r).items()} if do_files else {}
    report = build_report(r, exports, previews)
    for c in report["checks"]:
        logger.info("  [%s] %s = %s %s", c["status"], c["id"], str(c["actual"])[:200], c["message"])
    if any(e["status"] != "passed" for e in exports.values()):
        report["status"] = "failed"
    _write_report(report)
    return 0 if report["status"] == "passed" else 1


def cmd_validate(_args: argparse.Namespace) -> int:
    return _pipeline(do_files=False)


def cmd_all(_args: argparse.Namespace) -> int:
    return _pipeline(do_files=True)


def _release_files() -> dict[str, Path]:
    files: dict[str, Path] = {"reports/validation-report.json": REPORT_PATH,
                              "step/vase-filter-assembly.step": ASSEMBLY_STEP}
    files.update({f"stl/{v.name}": v for v in STL.values()})
    files.update({f"step/{v.name}": v for v in STEP.values()})
    files.update({f"previews/{k}.png": v for k, v in PREVIEWS.items() if v.is_file()})
    return files


def cmd_release(args: argparse.Namespace) -> int:
    rc = cmd_all(args)
    if rc != 0:
        logger.error("Full pipeline did not pass — nothing released.")
        return rc
    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    try:
        outcome = create_release(output_root=OUTPUT_ROOT, model_id=p.MODEL_ID,
                                 spec_version=p.SPEC_VERSION, report=report, files=_release_files())
    except ReleaseError as exc:
        logger.error("Release refused: %s", exc)
        return 1
    logger.info("Released %s v%s -> %s", p.MODEL_ID, p.SPEC_VERSION, outcome.path)
    return 0


def cmd_releases(_args: argparse.Namespace) -> int:
    manifests = list_releases(OUTPUT_ROOT)
    if not manifests:
        print(f"No releases under {OUTPUT_ROOT / 'releases'}.")
    for m in manifests:
        git = m.get("git") or {}
        print(f"v{m['spec_version']} {m['released_at']} commit={git.get('commit')} "
              f"dirty={git.get('dirty')} -> {m['path']}")
    return 0


def cmd_clean(_args: argparse.Namespace) -> int:
    removed = 0
    for sub in ("step", "stl", "previews", "reports", "logs"):
        target = OUTPUT_ROOT / sub
        if target.exists():
            for entry in target.iterdir():
                if entry.name != ".gitkeep":
                    entry.unlink() if entry.is_file() else shutil.rmtree(entry)
                    removed += 1
    print(f"Removed {removed} generated file(s) under {OUTPUT_ROOT} (releases are never cleaned).")
    return 0


_COMMANDS = {
    "build": (cmd_build, "Build foot, module and head and report basic facts."),
    "export": (cmd_export, "Export STL/STEP of every part (print orientation) and the assembly STEP."),
    "render": (cmd_render, "Render the filter in the vase, front, section, exploded and print views."),
    "validate": (cmd_validate, "Validate against the spec and write the JSON report."),
    "all": (cmd_all, "Run the full pipeline end to end."),
    "release": (cmd_release, "Run the full pipeline and archive it as an immutable release."),
    "releases": (cmd_releases, "List archived releases."),
    "clean": (cmd_clean, "Remove generated files (never releases)."),
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m cad_project.vase_filter.cli", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, (_fn, help_text) in _COMMANDS.items():
        sub.add_parser(name, help=help_text)
    args = parser.parse_args(argv)
    _setup_logging()
    return _COMMANDS[args.command][0](args)


if __name__ == "__main__":
    sys.exit(main())
