"""Command-line entry point for the modular aquarium lid pipeline.

    python -m cad_project.aquarium_lid.cli build|export|render|validate|all|release|releases|clean

Outputs live in ``output/aquarium-lid/``: ``stl/{base,hood}.stl`` and
``step/{base,hood}.step`` in print orientation (both upside down),
``step/assembly.step`` in the use position (hood locked).
"""

from __future__ import annotations

import argparse
import json
import logging
import shutil
import sys
from dataclasses import asdict
from pathlib import Path

from build123d import Box, Pos

from cad_project.aquarium_lid import parameters as p
from cad_project.aquarium_lid.model import (
    AquariumLidResult,
    build_model,
    bulb_envelope,
    holder_envelope,
    plexi_disc,
    print_orientation,
    vase_ring,
)
from cad_project.aquarium_lid.validation import REPORT_PATH, build_report, error_report
from cad_project.exports import ExportOutcome, export_step_file, export_stl_file
from cad_project.releases import ReleaseError, create_release, list_releases
from cad_project.rendering import RenderOutcome, render_scene_png

OUTPUT_ROOT = p.REPO_ROOT / "output" / "aquarium-lid"
PARTS = ("base", "hood")
PART_STL = {n: OUTPUT_ROOT / "stl" / f"{n}.stl" for n in PARTS}
PART_STEP = {n: OUTPUT_ROOT / "step" / f"{n}.step" for n in PARTS}
ASSEMBLY_STEP = OUTPUT_ROOT / "step" / "assembly.step"
PREVIEWS = {name: OUTPUT_ROOT / "previews" / f"{name}.png"
            for name in ("on-vase", "exploded", "section", "hood-inside", "base")}
LOG_PATH = OUTPUT_ROOT / "logs" / "build.log"
STL_TOLERANCE_MM = 0.02
STL_ANGULAR_RAD = 0.1
_LID, _BASE, _GLASS, _PLEXI, _BULB = (0.20, 0.20, 0.23), (0.36, 0.36, 0.40), (0.62, 0.78, 0.74), (0.80, 0.90, 0.97), \
    (0.98, 0.80, 0.35)

logger = logging.getLogger("cad_project.aquarium_lid")


def _setup_logging() -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    for h in (logging.FileHandler(LOG_PATH, mode="w", encoding="utf-8"), logging.StreamHandler(sys.stdout)):
        h.setFormatter(fmt)
        logger.addHandler(h)


def _export(r: AquariumLidResult) -> dict[str, ExportOutcome]:
    out: dict[str, ExportOutcome] = {}
    for name, part in (("base", r.base), ("hood", r.hood)):
        printed = print_orientation(part)
        out[f"{name}_stl"] = export_stl_file(printed, PART_STL[name], tolerance_mm=STL_TOLERANCE_MM,
                                             angular_tolerance_rad=STL_ANGULAR_RAD, absolute=True)
        out[f"{name}_step"] = export_step_file(printed, PART_STEP[name])
    out["assembly_step"] = export_step_file(r.base + r.hood, ASSEMBLY_STEP)
    for label, o in out.items():
        logger.info("Export %s: %s %s", label, o.status, o.error or o.path)
    return out


def _render(r: AquariumLidResult) -> dict[str, RenderOutcome]:
    d = r.dimensions
    glass = vase_ring(d, height=45.0)
    plexi = plexi_disc(d)
    bulb, holder = bulb_envelope(d), holder_envelope(d)
    keep = Pos(0, -d.hood.outer_r_mm - 5, 30) * Box(4 * d.hood.outer_r_mm, 2 * d.hood.outer_r_mm + 10, 200)
    lift = Pos(0, 0, 70)
    out = {
        "on-vase": render_scene_png([(r.hood, _LID), (r.base, _BASE), (glass, _GLASS)], PREVIEWS["on-vase"],
                                    elevation_deg=20.0),
        "exploded": render_scene_png([(lift * r.hood, _LID), (r.base, _BASE), (Pos(0, 0, -25) * plexi, _PLEXI),
                                      (Pos(0, 0, -60) * glass, _GLASS)], PREVIEWS["exploded"], elevation_deg=15.0),
        "section": render_scene_png([(r.hood & keep, _LID), (r.base & keep, _BASE), (plexi & keep, _PLEXI),
                                     (glass & keep, _GLASS), (bulb & keep, _BULB), (holder & keep, (0.85, 0.85, 0.8))],
                                    PREVIEWS["section"], elevation_deg=10.0, azimuth_deg=100.0),
        "hood-inside": render_scene_png([(print_orientation(r.hood), _LID)], PREVIEWS["hood-inside"],
                                        elevation_deg=55.0),
        "base": render_scene_png([(r.base, _BASE)], PREVIEWS["base"], elevation_deg=35.0),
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
    for name, part in (("base", r.base), ("hood", r.hood)):
        logger.info("%s OK: volume=%.1f mm^3 bbox=%s", name, part.volume, part.bounding_box().size)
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
    files = {"reports/validation-report.json": REPORT_PATH, "step/assembly.step": ASSEMBLY_STEP}
    files.update({f"stl/{n}.stl": v for n, v in PART_STL.items()})
    files.update({f"step/{n}.step": v for n, v in PART_STEP.items()})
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
    "build": (cmd_build, "Build the base and the hood and report basic facts."),
    "export": (cmd_export, "Export STL/STEP of both parts (print orientation) + assembly STEP."),
    "render": (cmd_render, "Render on the vase, exploded, section with the bulb, hood inside, base."),
    "validate": (cmd_validate, "Validate against the spec and write the JSON report."),
    "all": (cmd_all, "Run the full pipeline end to end."),
    "release": (cmd_release, "Run the full pipeline and archive it as an immutable release."),
    "releases": (cmd_releases, "List archived releases."),
    "clean": (cmd_clean, "Remove generated files (never releases)."),
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m cad_project.aquarium_lid.cli", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, (_fn, help_text) in _COMMANDS.items():
        sub.add_parser(name, help=help_text)
    args = parser.parse_args(argv)
    _setup_logging()
    return _COMMANDS[args.command][0](args)


if __name__ == "__main__":
    sys.exit(main())
