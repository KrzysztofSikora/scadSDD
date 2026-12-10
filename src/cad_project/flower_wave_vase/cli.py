"""Command-line entry point for the flower-wave vase pipeline.

    python -m cad_project.flower_wave_vase.cli build|export|render|validate|all|release|releases|clean

Outputs live in ``output/flower-wave-vase/``: ``stl/flower-wave-vase.stl``
and ``step/flower-wave-vase.step`` in print orientation (base on the bed).
Previews follow the graphic's views: front, side, back, isometric, top,
bottom and section A–A.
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

from cad_project.exports import ExportOutcome, export_step_file, export_stl_file
from cad_project.flower_wave_vase import parameters as p
from cad_project.flower_wave_vase.model import VaseResult, build_model
from cad_project.flower_wave_vase.validation import REPORT_PATH, build_report, error_report
from cad_project.geom_utils import as_part
from cad_project.releases import ReleaseError, create_release, list_releases
from cad_project.rendering import RenderOutcome, render_scene_png

OUTPUT_ROOT = p.REPO_ROOT / "output" / "flower-wave-vase"
VASE_STL = OUTPUT_ROOT / "stl" / "flower-wave-vase.stl"
VASE_STEP = OUTPUT_ROOT / "step" / "flower-wave-vase.step"
# name -> (elevation, azimuth); azimuth −90 looks along +Y (front of the graphic)
_VIEWS = {"front": (8.0, -90.0), "side": (8.0, 0.0), "back": (8.0, 90.0), "isometric": (30.0, -60.0),
          "top": (89.0, -90.0), "bottom": (-89.0, -90.0)}
PREVIEWS = {name: OUTPUT_ROOT / "previews" / f"{name}.png" for name in (*_VIEWS, "section")}
LOG_PATH = OUTPUT_ROOT / "logs" / "build.log"
STL_TOLERANCE_MM = 0.05
STL_ANGULAR_RAD = 0.15
_PINK = (0.93, 0.36, 0.63)

logger = logging.getLogger("cad_project.flower_wave_vase")


def _setup_logging() -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    for h in (logging.FileHandler(LOG_PATH, mode="w", encoding="utf-8"), logging.StreamHandler(sys.stdout)):
        h.setFormatter(fmt)
        logger.addHandler(h)


def _export(r: VaseResult) -> dict[str, ExportOutcome]:
    out = {"vase_stl": export_stl_file(r.vase, VASE_STL, tolerance_mm=STL_TOLERANCE_MM,
                                       angular_tolerance_rad=STL_ANGULAR_RAD, absolute=True),
           "vase_step": export_step_file(r.vase, VASE_STEP)}
    for label, o in out.items():
        logger.info("Export %s: %s %s", label, o.status, o.error or o.path)
    return out


def _render(r: VaseResult) -> dict[str, RenderOutcome]:
    d = r.dimensions
    out = {name: render_scene_png([(as_part(r.vase), _PINK)], PREVIEWS[name], elevation_deg=el, azimuth_deg=az)
           for name, (el, az) in _VIEWS.items()}
    big = 2 * d.max_part_size_mm
    back_half = Pos(0, big / 2, 0) * Box(big, big, big)          # section A–A: keep y > 0, look along +Y
    half = r.vase & back_half
    out["section"] = (render_scene_png([(as_part(half), _PINK)], PREVIEWS["section"],
                                       elevation_deg=8.0, azimuth_deg=-90.0) if half is not None
                      else RenderOutcome(status="failed", path=str(PREVIEWS["section"]),
                                         error="section A-A is empty"))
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
    logger.info("Vase OK: volume=%.1f mm^3 bbox=%s", r.vase.volume, r.vase.bounding_box().size)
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
    files = {"reports/validation-report.json": REPORT_PATH, "stl/flower-wave-vase.stl": VASE_STL,
             "step/flower-wave-vase.step": VASE_STEP}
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
    "build": (cmd_build, "Build the vase and report basic facts."),
    "export": (cmd_export, "Export STL/STEP of the vase (print orientation)."),
    "render": (cmd_render, "Render the graphic's views: front, side, back, isometric, top, bottom, section A-A."),
    "validate": (cmd_validate, "Validate against the spec and write the JSON report."),
    "all": (cmd_all, "Run the full pipeline end to end."),
    "release": (cmd_release, "Run the full pipeline and archive it as an immutable release."),
    "releases": (cmd_releases, "List archived releases."),
    "clean": (cmd_clean, "Remove generated files (never releases)."),
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m cad_project.flower_wave_vase.cli", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, (_fn, help_text) in _COMMANDS.items():
        sub.add_parser(name, help=help_text)
    args = parser.parse_args(argv)
    _setup_logging()
    return _COMMANDS[args.command][0](args)


if __name__ == "__main__":
    sys.exit(main())
