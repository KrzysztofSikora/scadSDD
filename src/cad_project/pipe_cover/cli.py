"""Command-line entry point for the pipe cover pipeline.

    python -m cad_project.pipe_cover.cli build|export|render|validate|all|release|releases|clean

Outputs live in ``output/pipe-cover/``. One half is exported (print it
twice); the STEP/PNG of the assembly show both halves.
"""

from __future__ import annotations

import argparse
import json
import logging
import shutil
import sys
from dataclasses import asdict
from pathlib import Path

from cad_project.exports import ExportOutcome, export_step_file, export_stl_file
from cad_project.pipe_cover import parameters as p
from cad_project.pipe_cover.model import PipeCoverResult, build_model
from cad_project.pipe_cover.validation import REPORT_PATH, build_report, error_report
from cad_project.releases import ReleaseError, create_release, list_releases
from cad_project.rendering import RenderOutcome, render_scene_png

OUTPUT_ROOT = p.REPO_ROOT / "output" / "pipe-cover"
HALF_STEP = OUTPUT_ROOT / "step" / "half.step"
ASSEMBLY_STEP = OUTPUT_ROOT / "step" / "assembly.step"
HALF_STL = OUTPUT_ROOT / "stl" / "half.stl"
PREVIEWS = {name: OUTPUT_ROOT / "previews" / f"{name}.png"
            for name in ("half", "assembly", "assembly-back", "exploded")}
LOG_PATH = OUTPUT_ROOT / "logs" / "build.log"
STL_TOLERANCE_MM = 0.02
STL_ANGULAR_RAD = 0.1
_HALF_COLOUR = (0.92, 0.92, 0.90)
_OTHER_COLOUR = (0.70, 0.72, 0.75)

logger = logging.getLogger("cad_project.pipe_cover")


def _setup_logging() -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    for h in (logging.FileHandler(LOG_PATH, mode="w", encoding="utf-8"), logging.StreamHandler(sys.stdout)):
        h.setFormatter(fmt)
        logger.addHandler(h)


def _export(result: PipeCoverResult) -> dict[str, ExportOutcome]:
    out = {
        "half_step": export_step_file(result.half, HALF_STEP),
        "assembly_step": export_step_file(result.half + result.other_half, ASSEMBLY_STEP),
        "half_stl": export_stl_file(result.half, HALF_STL, tolerance_mm=STL_TOLERANCE_MM,
                                    angular_tolerance_rad=STL_ANGULAR_RAD, absolute=True),
    }
    for label, o in out.items():
        logger.info("Export %s: %s %s", label, o.status, o.error or o.path)
    return out


def _render(result: PipeCoverResult) -> dict[str, RenderOutcome]:
    from build123d import Pos

    gap = Pos(-12, 0, 0)
    out = {
        "half": render_scene_png([(result.half, _HALF_COLOUR)], PREVIEWS["half"]),
        "assembly": render_scene_png([(result.half, _HALF_COLOUR), (result.other_half, _OTHER_COLOUR)],
                                     PREVIEWS["assembly"]),
        "assembly-back": render_scene_png(
            [(result.half, _HALF_COLOUR), (result.other_half, _OTHER_COLOUR)],
            PREVIEWS["assembly-back"], elevation_deg=-35.0),
        "exploded": render_scene_png(
            [(result.half, _HALF_COLOUR), (gap * result.other_half, _OTHER_COLOUR)],
            PREVIEWS["exploded"], elevation_deg=55.0),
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
    logger.info("Half OK: volume=%.1f mm^3 bbox=%s", r.half.volume, r.half.bounding_box())
    return 0


def cmd_export(_args: argparse.Namespace) -> int:
    outs = _export(build_model())
    return 0 if all(o.status == "passed" for o in outs.values()) else 1


def cmd_render(_args: argparse.Namespace) -> int:
    _render(build_model())
    return 0  # a render failure never fails the pipeline (reported separately)


def _pipeline(do_files: bool) -> int:
    try:
        result = build_model()
    except Exception as exc:  # noqa: BLE001 - reported, never hidden
        logger.error("Build failed: %s", exc)
        _write_report(error_report(exc, "build"))
        return 1
    exports = {k: asdict(v) for k, v in _export(result).items()} if do_files else {}
    previews = {k: asdict(v) for k, v in _render(result).items()} if do_files else {}
    report = build_report(result, exports, previews)
    for c in report["checks"]:
        logger.info("  [%s] %s = %s %s", c["status"], c["id"], c["actual"], c["message"])
    if any(e["status"] != "passed" for e in exports.values()):
        report["status"] = "failed"
    _write_report(report)
    return 0 if report["status"] == "passed" else 1


def cmd_validate(_args: argparse.Namespace) -> int:
    return _pipeline(do_files=False)


def cmd_all(_args: argparse.Namespace) -> int:
    return _pipeline(do_files=True)


def _release_files() -> dict[str, Path]:
    files = {"reports/validation-report.json": REPORT_PATH, "step/half.step": HALF_STEP,
             "step/assembly.step": ASSEMBLY_STEP, "stl/half.stl": HALF_STL}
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
    "build": (cmd_build, "Build the half and report basic facts."),
    "export": (cmd_export, "Export STEP (half + assembly) and STL (half, print twice)."),
    "render": (cmd_render, "Render half, assembly (front/back) and exploded view."),
    "validate": (cmd_validate, "Validate against the spec and write the JSON report."),
    "all": (cmd_all, "Run the full pipeline end to end."),
    "release": (cmd_release, "Run the full pipeline and archive it as an immutable release."),
    "releases": (cmd_releases, "List archived releases."),
    "clean": (cmd_clean, "Remove generated files (never releases)."),
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m cad_project.pipe_cover.cli", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, (_fn, help_text) in _COMMANDS.items():
        sub.add_parser(name, help=help_text)
    args = parser.parse_args(argv)
    _setup_logging()
    return _COMMANDS[args.command][0](args)


if __name__ == "__main__":
    sys.exit(main())
