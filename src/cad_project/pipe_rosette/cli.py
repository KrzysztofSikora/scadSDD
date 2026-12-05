"""Command-line entry point for the pipe rosette pipeline.

    python -m cad_project.pipe_rosette.cli build|export|render|validate|all|release|releases|openscad|clean

Outputs live in ``output/pipe-rosette/``. One half per outline × profile
(print it twice, back on the bed): ``stl/<outline>-<profile>.stl``.
``openscad`` (on demand only, not part of ``all``/``release``) writes the
MakerWorld ``.scad`` to ``openscad/`` and checks it against Build123d.
"""

from __future__ import annotations

import argparse
import json
import logging
import shutil
import sys
from dataclasses import asdict
from pathlib import Path

from build123d import Pos, Rot

from cad_project.exports import ExportOutcome, export_step_file, export_stl_file, export_text_file
from cad_project.pipe_rosette import parameters as p
from cad_project.pipe_rosette.model import RosetteResult
from cad_project.pipe_rosette.openscad import SCAD_NAME, makerworld_readme, render_scad
from cad_project.pipe_rosette.validation import REPORT_PATH, build_all, build_report, error_report
from cad_project.releases import ReleaseError, create_release, list_releases
from cad_project.rendering import RenderOutcome, render_scene_png

OUTPUT_ROOT = p.REPO_ROOT / "output" / "pipe-rosette"
COMBOS = [f"{o}-{pr}" for o in p.OUTLINES for pr in p.PROFILES]
HALF_STL = {k: OUTPUT_ROOT / "stl" / f"{k}.stl" for k in COMBOS}
HALF_STEP = {k: OUTPUT_ROOT / "step" / f"{k}.step" for k in COMBOS}
DEFAULT = f"{p.choice('outline')}-{p.choice('profile')}"
ASSEMBLY_STEP = OUTPUT_ROOT / "step" / f"assembly-{DEFAULT}.step"
PREVIEWS = {name: OUTPUT_ROOT / "previews" / f"{name}.png"
            for name in ("assembly", "exploded", "back", "lineup")}
OPENSCAD_FILES = {SCAD_NAME: OUTPUT_ROOT / "openscad" / SCAD_NAME,
                  "README.md": OUTPUT_ROOT / "openscad" / "README.md"}
OPENSCAD_REPORT = OUTPUT_ROOT / "openscad" / "openscad-report.json"
LOG_PATH = OUTPUT_ROOT / "logs" / "build.log"
STL_TOLERANCE_MM = 0.02
STL_ANGULAR_RAD = 0.1
_A, _B = (0.20, 0.20, 0.22), (0.38, 0.38, 0.41)

logger = logging.getLogger("cad_project.pipe_rosette")


def _setup_logging() -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    for h in (logging.FileHandler(LOG_PATH, mode="w", encoding="utf-8"), logging.StreamHandler(sys.stdout)):
        h.setFormatter(fmt)
        logger.addHandler(h)


def _export(built: dict[str, RosetteResult]) -> dict[str, ExportOutcome]:
    out: dict[str, ExportOutcome] = {}
    for k, r in built.items():
        out[f"{k}_stl"] = export_stl_file(r.half, HALF_STL[k], tolerance_mm=STL_TOLERANCE_MM,
                                          angular_tolerance_rad=STL_ANGULAR_RAD, absolute=True)
        out[f"{k}_step"] = export_step_file(r.half, HALF_STEP[k])
    d = built[DEFAULT]
    out["assembly_step"] = export_step_file(d.half + d.other_half, ASSEMBLY_STEP)
    for label, o in out.items():
        logger.info("Export %s: %s %s", label, o.status, o.error or o.path)
    return out


def _render(built: dict[str, RosetteResult]) -> dict[str, RenderOutcome]:
    d = built[DEFAULT]
    gap = d.dimensions.snap.beam_len_mm + 4
    lineup = []
    for i, r in enumerate(built.values()):
        col, row = i % 3, i // 3
        place = Pos(col * 2.6 * r.dimensions.split_r_mm, -row * 2.6 * r.dimensions.split_r_mm, 0)
        lineup += [(place * r.half, _A), (place * r.other_half, _B)]
    out = {
        "assembly": render_scene_png([(d.half, _A), (d.other_half, _B)], PREVIEWS["assembly"]),
        "exploded": render_scene_png([(d.half, _A), (Pos(0, -gap, 0) * d.other_half, _B)],
                                     PREVIEWS["exploded"], elevation_deg=45.0),
        "back": render_scene_png([(Rot(180, 0, 0) * d.half, _A)], PREVIEWS["back"], elevation_deg=50.0),
        "lineup": render_scene_png(lineup, PREVIEWS["lineup"], elevation_deg=40.0),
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
    for k, r in build_all().items():
        logger.info("%s OK: half volume=%.1f mm^3 bbox=%s", k, r.half.volume, r.half.bounding_box().size)
    return 0


def cmd_export(_args: argparse.Namespace) -> int:
    outs = _export(build_all())
    return 0 if all(o.status == "passed" for o in outs.values()) else 1


def cmd_render(_args: argparse.Namespace) -> int:
    _render(build_all())
    return 0  # a render failure never fails the pipeline (reported separately)


def _pipeline(do_files: bool) -> int:
    try:
        built = build_all()
    except Exception as exc:  # noqa: BLE001 - reported, never hidden
        logger.error("Build failed: %s", exc)
        _write_report(error_report(exc, "build"))
        return 1
    exports = {k: asdict(v) for k, v in _export(built).items()} if do_files else {}
    previews = {k: asdict(v) for k, v in _render(built).items()} if do_files else {}
    report = build_report(built, exports, previews)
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
    files = {"reports/validation-report.json": REPORT_PATH, f"step/{ASSEMBLY_STEP.name}": ASSEMBLY_STEP}
    files.update({f"stl/{k}.stl": v for k, v in HALF_STL.items()})
    files.update({f"step/{k}.step": v for k, v in HALF_STEP.items()})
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


def cmd_openscad(args: argparse.Namespace) -> int:
    """On demand: write the MakerWorld .scad + README and check them against Build123d."""
    from cad_project.pipe_rosette.openscad_check import check_openscad

    outs = {"scad": export_text_file(render_scad(), OPENSCAD_FILES[SCAD_NAME]),
            "readme": export_text_file(makerworld_readme(), OPENSCAD_FILES["README.md"])}
    for label, o in outs.items():
        logger.info("OpenSCAD %s: %s %s", label, o.status, o.error or o.path)
    if any(o.status != "passed" for o in outs.values()):
        return 1
    if getattr(args, "no_check", False):
        return 0
    matches, refusals = check_openscad()
    report = {"model_id": p.MODEL_ID, "spec_version": p.SPEC_VERSION,
              "status": "passed" if matches["ok"] and refusals["ok"] else "failed",
              "openscad_matches_model": matches, "openscad_refuses_infeasible": refusals}
    OPENSCAD_REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info("OpenSCAD check: %s -> %s", report["status"], OPENSCAD_REPORT)
    return 0 if report["status"] == "passed" else 1


def cmd_clean(_args: argparse.Namespace) -> int:
    removed = 0
    for sub in ("step", "stl", "openscad", "previews", "reports", "logs"):
        target = OUTPUT_ROOT / sub
        if target.exists():
            for entry in target.iterdir():
                if entry.name != ".gitkeep":
                    entry.unlink() if entry.is_file() else shutil.rmtree(entry)
                    removed += 1
    print(f"Removed {removed} generated file(s) under {OUTPUT_ROOT} (releases are never cleaned).")
    return 0


_COMMANDS = {
    "build": (cmd_build, "Build every outline × profile half and report basic facts."),
    "export": (cmd_export, "Export STL/STEP of every half (print twice) + assembly STEP of the default."),
    "render": (cmd_render, "Render assembly, exploded, back (snap) and the lineup of all combinations."),
    "validate": (cmd_validate, "Validate against the spec and write the JSON report."),
    "all": (cmd_all, "Run the full pipeline end to end."),
    "release": (cmd_release, "Run the full pipeline and archive it as an immutable release."),
    "releases": (cmd_releases, "List archived releases."),
    "openscad": (cmd_openscad, "On demand: write the MakerWorld .scad (+README) and check it vs Build123d."),
    "clean": (cmd_clean, "Remove generated files (never releases)."),
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m cad_project.pipe_rosette.cli", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, (_fn, help_text) in _COMMANDS.items():
        sp = sub.add_parser(name, help=help_text)
        if name == "openscad":
            sp.add_argument("--no-check", action="store_true",
                            help="only write the .scad, skip the OpenSCAD comparison (needs openscad)")
    args = parser.parse_args(argv)
    _setup_logging()
    return _COMMANDS[args.command][0](args)


if __name__ == "__main__":
    sys.exit(main())
