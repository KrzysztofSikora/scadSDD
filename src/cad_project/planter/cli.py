"""Command-line entry point for the self-watering planter pipeline.

Same command vocabulary as the other models (build, export, render,
validate, all, clean) plus ``variants``, ``release`` and ``releases``.
Every command takes ``--variant <id>`` (default: ``default_variant`` from
``specs/planter/parameters.yaml``) and writes to
``output/planter/<variant>/``. Run as
``python -m cad_project.planter.cli <command> [--variant ID]``.
"""

from __future__ import annotations

import argparse
import json
import logging
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from build123d import Part, Pos

from cad_project.exports import (
    ExportOutcome,
    existing_export_outcome,
    export_step_file,
    export_stl_file,
)
from cad_project.geom_utils import as_part
from cad_project.measurements import Measurements, measure
from cad_project.mesh_union import TriangleMesh, write_stl
from cad_project.planter import parameters as p
from cad_project.planter.diagrams import render_section_diagram
from cad_project.planter.forms import RoseDimensions
from cad_project.planter.model import (
    INSERT,
    PART_NAMES,
    RESERVOIR,
    PlanterResult,
    build_model,
    ensure_exact_mesh,
    half_section_keep_box,
    petal_solid,
    print_oriented,
)
from cad_project.planter.rose_bloom import PlacedPetal, RoseBloomDimensions
from cad_project.planter.validation import (
    OUTPUT_ROOT,
    build_report,
    error_report,
    output_dir,
    report_path,
)
from cad_project.releases import ReleaseError, create_release, list_releases
from cad_project.rendering import RenderOutcome, existing_preview_outcome, render_scene_png

logger = logging.getLogger("cad_project.planter")


# Presentation renders besides one per part (see _render).
EXTRA_PREVIEWS = ("assembly", "assembly-exploded", "assembly-section", "section-diagram")
# Rose Bloom: the reservoir alone from five sides and the petal module alone.
# (name, elevation, azimuth); the camera's azimuth -90 looks at the front.
BLOOM_RESERVOIR_VIEWS = (("front", 4.0, -90.0), ("side", 4.0, 0.0), ("back", 4.0, 90.0),
                         ("top", 89.0, -90.0), ("iso", 28.0, -60.0))
BLOOM_PETAL_VIEWS = (("front", 2.0, -90.0), ("side", 2.0, 0.0), ("top", 89.0, -90.0),
                     ("iso", 25.0, -55.0))
BLOOM_PREVIEWS = (*(f"reservoir-{n}" for n, _e, _a in BLOOM_RESERVOIR_VIEWS),
                  *(f"petal-{n}" for n, _e, _a in BLOOM_PETAL_VIEWS))

RESERVOIR_COLOR = (0.86, 0.83, 0.78)
# Organic Bowl STL: ABSOLUTE chordal deflection / angular deflection — smooth
# grooves in the slicer (0.05 mm << 0.2 mm layers, 0.4 mm nozzle), ~10 MB.
BOWL_STL_TOLERANCE_MM = 0.05
BOWL_STL_ANGULAR_RAD = 0.15
INSERT_COLOR = (0.45, 0.62, 0.48)


@dataclass(frozen=True)
class VariantPaths:
    root: Path
    report: Path
    log: Path

    def step(self, name: str) -> Path:
        return self.root / "step" / f"{name}.step"

    def stl(self, name: str) -> Path:
        return self.root / "stl" / f"{name}.stl"

    def preview(self, name: str) -> Path:
        return self.root / "previews" / f"{name}.png"

    def extra_preview(self, name: str) -> Path:
        return self.root / "previews" / f"{name}.png"

    def release_files(self) -> dict[str, Path]:
        files: dict[str, Path] = {}
        for name in PART_NAMES:
            files[f"step/{name}.step"] = self.step(name)
            files[f"stl/{name}.stl"] = self.stl(name)
            files[f"previews/{name}.png"] = self.preview(name)
        for name in EXTRA_PREVIEWS:
            files[f"previews/{name}.png"] = self.extra_preview(name)
        for name in BLOOM_PREVIEWS:  # Rose Bloom only (absent elsewhere)
            if self.extra_preview(name).exists():
                files[f"previews/{name}.png"] = self.extra_preview(name)
        files["reports/validation-report.json"] = self.report
        return files


def paths_for(variant_id: str) -> VariantPaths:
    root = output_dir(variant_id)
    return VariantPaths(
        root=root,
        report=report_path(variant_id),
        log=root / "logs" / "build.log",
    )


def _setup_logging(log_path: Path | None) -> None:
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    if log_path is not None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_path, mode="w", encoding="utf-8"))
    for handler in handlers:
        handler.setFormatter(formatter)
        logger.addHandler(handler)


def _measure(result: PlanterResult) -> dict[str, Measurements]:
    density = p.MATERIAL_DENSITY_KG_MM3
    return {name: measure(part, density_kg_mm3=density) for name, part in result.parts().items()}


def _build(variant_id: str) -> PlanterResult:
    logger.info("Building '%s' v%s, variant '%s'...", p.MODEL_ID, p.SPEC_VERSION, variant_id)
    result = build_model(variant_id)
    logger.info(
        "Water capacity %.0f ml (to Z=%.1f mm), soil volume %.0f ml",
        result.water_capacity_ml, result.nominal_water_level_z_mm, result.soil_volume_ml,
    )
    return result


def _write_print_mesh(mesh: TriangleMesh, path: Path) -> ExportOutcome:
    """Binary STL of a print mesh (already in the print orientation: the
    reservoir is built standing on Z=0)."""
    try:
        write_stl(mesh, path)
    except Exception as exc:  # reported, never raised (like export_stl_file)
        return ExportOutcome(status="failed", path=str(path), error=str(exc))
    return ExportOutcome(status="passed", path=str(path), error=None)


def _export(result: PlanterResult, paths: VariantPaths) -> dict[str, tuple[ExportOutcome, ExportOutcome]]:
    """STEP in the assembled position (open all three together = assembly),
    STL in the print orientation (ready for the slicer, no supports)."""
    outcomes = {}
    for name, part in result.parts().items():
        step = export_step_file(part, paths.step(name))
        if name == RESERVOIR and result.reservoir.print_mesh is not None:
            # Rose Bloom with texture: the print mesh (cup + textured petals
            # united on the mesh) — STEP stays the exact, untextured model.
            stl = _write_print_mesh(result.reservoir.print_mesh, paths.stl(name))
        elif name == RESERVOIR and isinstance(result.dimensions.bowl, RoseDimensions):
            # Rose: the model attached exact grid meshes to the petal faces;
            # the default (relative) STL path keeps them and meshes the other
            # faces finely (an absolute-deflection mesh would re-mesh the grid
            # faces: many minutes, ~60 triangles per flat cell).
            oriented = print_oriented(name, part)
            ensure_exact_mesh(oriented)
            stl = export_stl_file(oriented, paths.stl(name))
        elif name == RESERVOIR and result.dimensions.bowl is not None:
            # Lofted freeform skin: absolute deflection (build123d's is
            # relative to edge size — several mm on the bowl: faceted texture).
            stl = export_stl_file(print_oriented(name, part), paths.stl(name),
                                  tolerance_mm=BOWL_STL_TOLERANCE_MM,
                                  angular_tolerance_rad=BOWL_STL_ANGULAR_RAD,
                                  absolute=True)
        else:
            stl = export_stl_file(print_oriented(name, part), paths.stl(name))
        for o in (step, stl):
            logger.info("Export: %s -> %s", o.status, o.path)
        outcomes[name] = (step, stl)
    return outcomes


def _render(result: PlanterResult, paths: VariantPaths) -> tuple[dict[str, RenderOutcome], dict[str, RenderOutcome]]:
    """Per-part renders (print orientation; the insert seen from below so the
    wick columns show) + assembly, exploded view, 3D half-section and the
    annotated 2D section of the self-watering mechanism."""
    res_color = result.dimensions.variant.form.render_color or RESERVOIR_COLOR
    colors = {RESERVOIR: res_color, INSERT: INSERT_COLOR}

    rose = isinstance(result.dimensions.bowl, RoseDimensions)

    def meshed(part: Part) -> Part:
        """The part, its Rose grid meshes re-attached (bounding_box() drops them)."""
        if rose:
            ensure_exact_mesh(part)
        return part

    previews = {
        RESERVOIR: render_scene_png(
            [(meshed(print_oriented(RESERVOIR, result.reservoir.part)), res_color)],
            paths.preview(RESERVOIR),
        ),
        INSERT: render_scene_png(
            [(print_oriented(INSERT, result.insert.part), INSERT_COLOR)],
            paths.preview(INSERT),
            elevation_deg=-28.0,
        ),
    }
    keep = half_section_keep_box(result)
    explode = result.dimensions.functional.height_mm * 0.75
    extra = {
        "assembly": render_scene_png(
            [(meshed(result.reservoir.part), res_color), (result.insert.part, INSERT_COLOR)],
            paths.extra_preview("assembly"),
        ),
        "assembly-exploded": render_scene_png(
            [
                (meshed(result.reservoir.part), res_color),
                (Pos(0, 0, explode) * result.insert.part, INSERT_COLOR),
            ],
            paths.extra_preview("assembly-exploded"),
            elevation_deg=18.0,
        ),
        "assembly-section": render_scene_png(
            [(part & keep, colors[name]) for name, part in result.parts().items()],
            paths.extra_preview("assembly-section"),
            elevation_deg=20.0,
        ),
        "section-diagram": render_section_diagram(result, paths.extra_preview("section-diagram")),
    }
    if isinstance(result.dimensions.bowl, RoseBloomDimensions):
        extra.update(_bloom_renders(result, paths, res_color))
    for o in (*previews.values(), *extra.values()):
        if o.status == "passed":
            logger.info("Preview rendered: %s", o.path)
        else:
            logger.warning("Preview failed (does not block STEP/STL): %s", o.error)
    return previews, extra


def _bloom_renders(result: PlanterResult, paths: VariantPaths,
                   color: tuple[float, float, float]) -> dict[str, RenderOutcome]:
    """Rose Bloom control renders: the reservoir from the front, side, back,
    top and in isometry, and ONE petal module (the top layer's, without the
    per-petal variation) from the front, side, top and in isometry."""
    b = result.dimensions.bowl
    assert isinstance(b, RoseBloomDimensions)
    out = {}
    # The textured print mesh when there is one (the exact model is smooth).
    pm = result.reservoir.print_mesh
    shown: Part | np.ndarray = result.reservoir.part if pm is None else pm.vertices[pm.faces]
    for name, el, az in BLOOM_RESERVOIR_VIEWS:
        key = f"reservoir-{name}"
        out[key] = render_scene_png([(shown, color)], paths.extra_preview(key),
                                    elevation_deg=el, azimuth_deg=az)
    top = len(b.spec.layers) - 1
    layer = b.spec.layers[top]
    try:
        petal = as_part(petal_solid(b, PlacedPetal(top, 0, -90.0, layer.base_height_mm, layer.petal)))
    except Exception as exc:  # noqa: BLE001 - a render never blocks the exports
        return {**out, **{f"petal-{n}": RenderOutcome(status="failed", path=str(paths.extra_preview(f"petal-{n}")),
                                                      error=str(exc)) for n, _e, _a in BLOOM_PETAL_VIEWS}}
    for name, el, az in BLOOM_PETAL_VIEWS:
        key = f"petal-{name}"
        out[key] = render_scene_png([(petal, color)], paths.extra_preview(key),
                                    elevation_deg=el, azimuth_deg=az)
    return out


def _write_report(report: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    logger.info("Validation report written to %s", path)


def _report_and_log(
    result: PlanterResult,
    paths: VariantPaths,
    exports: dict[str, tuple[ExportOutcome, ExportOutcome]],
    previews: dict[str, RenderOutcome],
    extra: dict[str, RenderOutcome],
) -> int:
    report = build_report(
        result,
        _measure(result),
        {name: (*exports[name], previews[name]) for name in PART_NAMES},
        extra,
    )
    _write_report(report, paths.report)
    logger.info("Validation status: %s", report["status"])
    for check in report["checks"]:
        if check["status"] != "passed":
            logger.warning("Check failed: %s - %s", check["id"], check.get("message", ""))
    return 0 if report["status"] == "passed" else 1


def cmd_variants(_args: argparse.Namespace) -> int:
    for vid in p.variant_ids():
        v = p.get_variant(vid)
        marker = " (default)" if vid == p.DEFAULT_VARIANT else ""
        print(
            f"{vid}{marker}: D={v.outer_diameter_mm} mm, H={v.height_mm} mm, "
            f"texture={v.texture.type} — {v.description}"
        )
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    result = _build(args.variant)
    for name, m in _measure(result).items():
        bb = m.bounding_box_mm
        logger.info(
            "%s OK: solids=%d bbox=(%.1f, %.1f, %.1f) volume=%.0f mm^3 mass=%.0f g",
            name, m.solid_count, bb.x_mm, bb.y_mm, bb.z_mm, m.volume_mm3,
            (m.mass_kg or 0) * 1000,
        )
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    outcomes = _export(_build(args.variant), paths_for(args.variant))
    return 0 if all(o.status == "passed" for pair in outcomes.values() for o in pair) else 1


def cmd_render(args: argparse.Namespace) -> int:
    previews, extra = _render(_build(args.variant), paths_for(args.variant))
    return 0 if all(o.status == "passed" for o in (*previews.values(), *extra.values())) else 1


def cmd_validate(args: argparse.Namespace) -> int:
    paths = paths_for(args.variant)
    result = _build(args.variant)
    exports = {
        name: (
            existing_export_outcome(paths.step(name), f"{name} STEP"),
            existing_export_outcome(paths.stl(name), f"{name} STL"),
        )
        for name in PART_NAMES
    }
    previews = {name: existing_preview_outcome(paths.preview(name)) for name in PART_NAMES}
    extra = {name: existing_preview_outcome(paths.extra_preview(name)) for name in EXTRA_PREVIEWS}
    return _report_and_log(result, paths, exports, previews, extra)


def cmd_all(args: argparse.Namespace) -> int:
    paths = paths_for(args.variant)
    result = _build(args.variant)
    exports = _export(result, paths)
    previews, extra = _render(result, paths)
    return _report_and_log(result, paths, exports, previews, extra)


def cmd_release(args: argparse.Namespace) -> int:
    rc = cmd_all(args)
    paths = paths_for(args.variant)
    if rc != 0:
        logger.error("Full pipeline did not pass — nothing released.")
        return rc
    report = json.loads(paths.report.read_text(encoding="utf-8"))
    try:
        outcome = create_release(
            output_root=OUTPUT_ROOT,
            model_id=p.MODEL_ID,
            spec_version=p.SPEC_VERSION,
            report=report,
            files=paths.release_files(),
            variant=args.variant,
        )
    except ReleaseError as exc:
        logger.error("Release refused: %s", exc)
        return 1
    logger.info("Released %s v%s (%s) -> %s", p.MODEL_ID, p.SPEC_VERSION, args.variant, outcome.path)
    return 0


def cmd_releases(_args: argparse.Namespace) -> int:
    manifests = list_releases(OUTPUT_ROOT)
    if not manifests:
        print(f"No releases under {OUTPUT_ROOT / 'releases'}.")
    for m in manifests:
        git = m.get("git") or {}
        print(
            f"v{m['spec_version']} [{m.get('variant')}] {m['released_at']} "
            f"commit={git.get('commit')} dirty={git.get('dirty')} -> {m['path']}"
        )
    return 0


def cmd_clean(args: argparse.Namespace) -> int:
    root = paths_for(args.variant).root
    removed = 0
    for sub in ("step", "stl", "previews", "reports", "logs"):
        target = root / sub
        if target.exists():
            for entry in target.iterdir():
                if entry.name != ".gitkeep":
                    entry.unlink() if entry.is_file() else shutil.rmtree(entry)
                    removed += 1
    print(f"Removed {removed} generated file(s) under {root} (releases are never cleaned).")
    return 0


_COMMANDS = {
    "variants": (cmd_variants, "List the variants declared in specs/planter/parameters.yaml."),
    "build": (cmd_build, "Build both parts and report basic geometry facts."),
    "export": (cmd_export, "Export STEP (assembled) + STL (print orientation) per part."),
    "render": (cmd_render, "Render parts, assembly, exploded view, 3D section and mechanism diagram."),
    "validate": (cmd_validate, "Validate against the spec and write the JSON report."),
    "all": (cmd_all, "Run the full pipeline end to end."),
    "release": (cmd_release, "Run the full pipeline and archive it as an immutable release."),
    "releases": (cmd_releases, "List archived releases."),
    "clean": (cmd_clean, "Remove generated files of one variant (never releases)."),
}
_NO_LOG_COMMANDS = {"variants", "releases", "clean"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m cad_project.planter.cli",
        description="Spec-driven CAD pipeline for the self-watering planter system.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name, (_fn, help_text) in _COMMANDS.items():
        sub = subparsers.add_parser(name, help=help_text)
        sub.add_argument(
            "--variant",
            default=p.DEFAULT_VARIANT,
            choices=p.variant_ids(),
            help=f"Variant id (default: {p.DEFAULT_VARIANT}).",
        )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    log_path = None if args.command in _NO_LOG_COMMANDS else paths_for(args.variant).log
    _setup_logging(log_path)
    handler = _COMMANDS[args.command][0]
    try:
        return handler(args)
    except Exception as exc:  # noqa: BLE001 - surfaced to the user and the report
        logger.exception("Unhandled exception during stage '%s'", args.command)
        if args.command in ("validate", "all", "release"):
            _write_report(error_report(exc, args.command, args.variant), report_path(args.variant))
        return 1


if __name__ == "__main__":
    sys.exit(main())
