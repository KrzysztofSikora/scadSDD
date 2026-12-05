"""Command-line entry point for the moss-pole planter pipeline.

    python -m cad_project.moss_pole_planter.cli build|export|render|validate|all|release|releases|openscad|clean

Outputs live in ``output/moss-pole-planter/``. One STL per distinct part, in
print orientation (the segment STL is printed ``segment_count`` times); the
assembly STEP/PNG show the whole stack. ``openscad`` (on demand only, not part
of ``all``/``release``) writes the parametric ``.scad`` for the MakerWorld
customizer to ``openscad/`` and checks it against the Build123d parts (REQ-025).
"""

from __future__ import annotations

import argparse
import json
import logging
import shutil
import sys
from dataclasses import asdict
from pathlib import Path

from build123d import Align, Box, Compound, Part, Pos, Rot

from cad_project.exports import ExportOutcome, export_step_file, export_stl_file, export_text_file
from cad_project.geom_utils import as_part
from cad_project.moss_pole_planter import parameters as p
from cad_project.moss_pole_planter.model import PlanterResult, build_model
from cad_project.moss_pole_planter.openscad import SCAD_NAME, makerworld_readme, render_scad
from cad_project.moss_pole_planter.validation import (
    REPORT_PATH,
    build_report,
    error_report,
    print_oriented_parts,
)
from cad_project.releases import ReleaseError, create_release, list_releases
from cad_project.rendering import RenderOutcome, render_scene_png

OUTPUT_ROOT = p.REPO_ROOT / "output" / "moss-pole-planter"
PART_NAMES = ("cover", "insert", "stem", "sieve", "segment", "reservoir", "lid")
PART_STEP = {n: OUTPUT_ROOT / "step" / f"{n}.step" for n in PART_NAMES}
PART_STL = {n: OUTPUT_ROOT / "stl" / f"{n}.stl" for n in PART_NAMES}
ASSEMBLY_STEP = OUTPUT_ROOT / "step" / "assembly.step"
OPENSCAD_FILES = {SCAD_NAME: OUTPUT_ROOT / "openscad" / SCAD_NAME,
                  "README.md": OUTPUT_ROOT / "openscad" / "README.md"}
PREVIEWS = {name: OUTPUT_ROOT / "previews" / f"{name}.png"
            for name in ("assembly", "section", "pot-section", "exploded", "parts", "joint")}
LOG_PATH = OUTPUT_ROOT / "logs" / "build.log"
STL_TOLERANCE_MM = 0.02
STL_ANGULAR_RAD = 0.1
_COLOURS = {"cover": (0.86, 0.84, 0.80), "insert": (0.72, 0.55, 0.40), "stem": (0.40, 0.40, 0.42),
            "sieve": (0.85, 0.60, 0.25), "segment": (0.47, 0.62, 0.45),
            "reservoir": (0.55, 0.70, 0.85), "lid": (0.35, 0.50, 0.70)}

logger = logging.getLogger("cad_project.moss_pole_planter")


def _setup_logging() -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    for h in (logging.FileHandler(LOG_PATH, mode="w", encoding="utf-8"), logging.StreamHandler(sys.stdout)):
        h.setFormatter(fmt)
        logger.addHandler(h)



def _colour(name: str) -> tuple[float, float, float]:
    return _COLOURS["segment" if name.startswith("segment") else name]


def _assembly(result: PlanterResult) -> Compound:
    """Assembly as a compound of separate solids (no boolean union of the threads)."""
    return Compound([part for _n, part in result.assembled()])


def _export(result: PlanterResult) -> dict[str, ExportOutcome]:
    printed = print_oriented_parts(result)
    out: dict[str, ExportOutcome] = {}
    for name, part in printed.items():
        out[f"{name}_step"] = export_step_file(part, PART_STEP[name])
        out[f"{name}_stl"] = export_stl_file(part, PART_STL[name], tolerance_mm=STL_TOLERANCE_MM,
                                             angular_tolerance_rad=STL_ANGULAR_RAD, absolute=True)
    out["assembly_step"] = export_step_file(_assembly(result), ASSEMBLY_STEP)
    for label, o in out.items():
        logger.info("Export %s: %s %s", label, o.status, o.error or o.path)
    return out


_SECTION_ROT_DEG = 10.0  # revolve seams lie on XZ: a cut exactly there fails in OCCT


def _half_cut(part: Part) -> Part:
    """Half of ``part`` behind a vertical plane through the axis (section view)."""
    keep = Rot(0, 0, _SECTION_ROT_DEG) * Pos(-500, 0, -10) * Box(
        1000, 500, 2000, align=(Align.MIN, Align.MIN, Align.MIN))
    cut = part & keep
    if cut is None or cut._wrapped is None or not cut.solids():  # noqa: SLF001
        raise RuntimeError("section cut produced no solid")
    return as_part(cut)


def _render(result: PlanterResult) -> dict[str, RenderOutcome]:
    stack = result.assembled()
    d = result.dimensions
    spread = 40.0  # exploded view: extra gap per level
    exploded = [(as_part(Pos(0, 0, spread * i) * part), _colour(n)) for i, (n, part) in enumerate(stack)]
    printed = print_oriented_parts(result)
    x, layout = 0.0, []
    for name, part in printed.items():
        w = part.bounding_box().size.X
        layout.append((as_part(Pos(x + w / 2, 0, 0) * part), _colour(name)))
        x += w + 20.0
    placed = dict(stack)
    joint = [(_half_cut(placed["segment-1"]), _colour("segment")),
             (_half_cut(placed["segment-2"]), _colour("reservoir"))]
    z_joint = next(pl.z_mm for pl in result.placements if pl.name == "segment-2")
    window = Pos(0, 0, z_joint - 15) * Box(3 * d.pole_r_mm, 3 * d.pole_r_mm, 60, align=(
        Align.CENTER, Align.CENTER, Align.MIN))
    joint = [(as_part(part & window), c) for part, c in joint]
    out = {
        "assembly": render_scene_png([(part, _colour(n)) for n, part in stack], PREVIEWS["assembly"],
                                     elevation_deg=15.0),
        "section": render_scene_png([(_half_cut(part), _colour(n)) for n, part in stack],
                                    PREVIEWS["section"], elevation_deg=10.0, azimuth_deg=-80.0 + _SECTION_ROT_DEG),
        "pot-section": render_scene_png(
            [(_half_cut(placed[n]), _colour(n)) for n in ("cover", "insert", "stem", "sieve")]
            + [(_half_cut(as_part(placed["segment-1"] & Box(
                400, 400, d.cover.height_mm + 30, align=(Align.CENTER, Align.CENTER, Align.MIN)))),
                _colour("segment"))],
            PREVIEWS["pot-section"], elevation_deg=12.0, azimuth_deg=-80.0 + _SECTION_ROT_DEG),
        "exploded": render_scene_png(exploded, PREVIEWS["exploded"], elevation_deg=12.0),
        "parts": render_scene_png(layout, PREVIEWS["parts"], elevation_deg=30.0, azimuth_deg=-60.0),
        "joint": render_scene_png(joint, PREVIEWS["joint"], elevation_deg=5.0, azimuth_deg=-80.0 + _SECTION_ROT_DEG),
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
    for name, part in print_oriented_parts(r).items():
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
    files = {"reports/validation-report.json": REPORT_PATH, "step/assembly.step": ASSEMBLY_STEP}
    files.update({f"step/{n}.step": v for n, v in PART_STEP.items()})
    files.update({f"stl/{n}.stl": v for n, v in PART_STL.items()})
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


OPENSCAD_REPORT = OUTPUT_ROOT / "openscad" / "openscad-report.json"


def cmd_openscad(args: argparse.Namespace) -> int:
    """On demand: write the MakerWorld .scad + README and check them against Build123d."""
    from cad_project.moss_pole_planter.openscad_check import check_openscad

    result = build_model()
    outs = {"scad": export_text_file(render_scad(result.dimensions), OPENSCAD_FILES[SCAD_NAME]),
            "readme": export_text_file(makerworld_readme(), OPENSCAD_FILES["README.md"])}
    for label, o in outs.items():
        logger.info("OpenSCAD %s: %s %s", label, o.status, o.error or o.path)
    if any(o.status != "passed" for o in outs.values()):
        return 1
    if getattr(args, "no_check", False):
        return 0
    matches, refusals = check_openscad(result.dimensions, print_oriented_parts(result))
    report = {"model_id": p.MODEL_ID, "spec_version": p.SPEC_VERSION,
              "status": "passed" if matches["ok"] and refusals["ok"] else "failed",
              "openscad_matches_model": matches, "openscad_refuses_infeasible_look": refusals}
    OPENSCAD_REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info("OpenSCAD check: %s -> %s", report["status"], OPENSCAD_REPORT)
    return 0 if report["status"] == "passed" else 1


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
    "build": (cmd_build, "Build every part and report basic facts."),
    "export": (cmd_export, "Export STEP/STL of every part (print orientation) + assembly STEP."),
    "render": (cmd_render, "Render assembly, section, exploded view, part layout and a joint."),
    "validate": (cmd_validate, "Validate against the spec and write the JSON report."),
    "all": (cmd_all, "Run the full pipeline end to end."),
    "release": (cmd_release, "Run the full pipeline and archive it as an immutable release."),
    "releases": (cmd_releases, "List archived releases."),
    "openscad": (cmd_openscad, "On demand: write the MakerWorld .scad (+README) and check it vs Build123d."),
    "clean": (cmd_clean, "Remove generated files (never releases)."),
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m cad_project.moss_pole_planter.cli", description=__doc__)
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
