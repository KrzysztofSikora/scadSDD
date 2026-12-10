"""Explicit, rule-based validation for the two-part self-watering planter.

Same report shape as the other models (``status``, ``checks``, ``exports``,
...), plus a ``variant`` section and the water/soil volumes, for the two
printed parts (reservoir, insert). The support-free check runs on each part
in its print orientation (``model.print_oriented``); a dedicated check
proves the decorative pattern never touches the functional geometry. Values come
from measuring the built solids (``cad_project.measurements`` and direct
OCCT queries in this module) — never from the expected values.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
from build123d import Align, Box, Compound, Cylinder, GeomType, Part, Pos

from cad_project.exports import ExportOutcome
from cad_project.geom_utils import revolve_profile
from cad_project.measurements import Measurements, measure
from cad_project.mesh_union import check_mesh, overhang_area_mm2
from cad_project.planter import parameters as p
from cad_project.planter.forms import PetalDimensions, _insert_envelope_radius
from cad_project.planter.model import (
    INSERT,
    PART_NAMES,
    RESERVOIR,
    PlanterResult,
    build_model,
    print_oriented,
    reservoir_functional_shell,
)
from cad_project.planter.rose_bloom import RoseBloomDimensions
from cad_project.printability import max_overhang_angle_deg, overhang_faces
from cad_project.rendering import RenderOutcome

PASSED = "passed"
FAILED = "failed"

OUTPUT_ROOT: Path = p.REPO_ROOT / "output" / "planter"

__all__ = ["build_report", "error_report", "max_overhang_angle_deg", "report_path"]


def output_dir(variant_id: str) -> Path:
    return OUTPUT_ROOT / variant_id


def report_path(variant_id: str) -> Path:
    return output_dir(variant_id) / "reports" / "validation-report.json"


@dataclass(frozen=True)
class ValidationCheck:
    id: str
    description: str
    expected: Any
    actual: Any
    tolerance: Any
    status: str
    message: str = ""

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _dimension_check(
    check_id: str, description: str, expected: float, actual: float, tolerance: float
) -> ValidationCheck:
    ok = abs(actual - expected) <= tolerance
    return ValidationCheck(
        id=check_id,
        description=description,
        expected=expected,
        actual=actual,
        tolerance=tolerance,
        status=PASSED if ok else FAILED,
        message="" if ok else f"Expected {expected} +/- {tolerance}, got {actual}.",
    )


def _bool_check(check_id: str, description: str, ok: bool, actual: Any, message: str) -> ValidationCheck:
    return ValidationCheck(
        id=check_id,
        description=description,
        expected=True,
        actual=actual,
        tolerance=None,
        status=PASSED if ok else FAILED,
        message="" if ok else message,
    )


def _solid_checks(prefix: str, m: Measurements) -> list[ValidationCheck]:
    return [
        _bool_check(
            f"{prefix}_solid_count",
            f"Część '{prefix}' składa się z dokładnie jednej bryły.",
            m.solid_count == 1,
            m.solid_count,
            f"Expected exactly 1 solid for '{prefix}', found {m.solid_count}.",
        ),
        _bool_check(
            f"{prefix}_geometry_valid",
            f"Bryła '{prefix}' przechodzi test poprawności OCCT.",
            m.is_valid,
            m.is_valid,
            f"'{prefix}' failed OCCT validity test.",
        ),
        _bool_check(
            f"{prefix}_volume_positive",
            f"Bryła '{prefix}' ma dodatnią objętość.",
            m.volume_mm3 > 0,
            m.volume_mm3,
            f"'{prefix}' volume is zero or negative.",
        ),
    ]


_MESH_FACET_ALLOWANCE_DEG = 3.0
_MESH_STEEP_AREA_MAX_MM2 = 1.0


def _overhang_check(prefix: str, part: Part) -> ValidationCheck:
    angle, z = max_overhang_angle_deg(part)
    limit = p.MAX_OVERHANG_ANGLE_DEG
    # 0.5 deg numerical allowance for sampled normals on exactly-45 deg cones.
    ok = angle <= limit + 0.5
    return ValidationCheck(
        id=f"{prefix}_printable_without_supports",
        description=(
            f"Żadna powierzchnia '{prefix}' skierowana w dół (poza stołem) nie przekracza "
            f"{limit} deg od pionu."
        ),
        expected=f"<= {limit}",
        actual=round(angle, 3),
        tolerance=0.5,
        status=PASSED if ok else FAILED,
        message="" if ok else f"Worst overhang {angle:.1f} deg at Z={z} mm.",
    )


def _print_mesh_checks(result: PlanterResult) -> list[ValidationCheck]:
    """The textured print mesh (STL) of a reservoir whose exact model leaves
    the texture out (Rose Bloom): one closed body, printable, and the same
    object as the measured model plus at most the texture height."""
    mesh = result.reservoir.print_mesh
    assert mesh is not None
    mc = check_mesh(mesh)
    limit = p.MAX_OVERHANG_ANGLE_DEG
    steep = overhang_area_mm2(mesh, limit + _MESH_FACET_ALLOWANCE_DEG)
    part = result.reservoir.part
    bb = part.bounding_box()
    b = result.dimensions.bowl
    texture = b.spec.texture.amplitude_mm if isinstance(b, RoseBloomDimensions) else 0.0
    grow = texture + 0.1
    inside = (all(mc.bbox_min[i] >= lo - grow for i, lo in enumerate((bb.min.X, bb.min.Y, bb.min.Z)))
              and all(mc.bbox_max[i] <= hi + grow for i, hi in enumerate((bb.max.X, bb.max.Y, bb.max.Z))))
    vol_ok = part.volume * 0.995 <= mc.volume_mm3 <= part.volume * 1.10
    return [
        _bool_check(
            "reservoir_print_mesh_watertight",
            "Siatka STL zbiornika (z teksturą) to jedna zamknięta, spójnie zorientowana bryła bez "
            "zdegenerowanych trójkątów i zamkniętych kieszeni.",
            mc.watertight,
            {"components": mc.components, "open_or_shared_edges": mc.open_or_shared_edges,
             "inconsistent_edges": mc.inconsistent_edges, "degenerate": mc.degenerate_triangles,
             "triangles": mc.triangles},
            "The print mesh is not one closed manifold body.",
        ),
        ValidationCheck(
            id="reservoir_print_mesh_printable",
            description=(f"Siatka STL zbiornika: trójkąty skierowane w dół bardziej stromo niż "
                         f"{limit} + {_MESH_FACET_ALLOWANCE_DEG} deg (fasetowanie siatki) "
                         f"poza stołem zajmują <= {_MESH_STEEP_AREA_MAX_MM2} mm^2."),
            expected=f"<= {_MESH_STEEP_AREA_MAX_MM2} mm^2",
            actual={"steep_area_mm2": round(steep, 3), "worst_triangle_deg": round(mc.max_overhang_deg, 2)},
            tolerance=None,
            status=PASSED if steep <= _MESH_STEEP_AREA_MAX_MM2 else FAILED,
            message="" if steep <= _MESH_STEEP_AREA_MAX_MM2 else f"{steep:.2f} mm^2 too steep.",
        ),
        _bool_check(
            "reservoir_print_mesh_matches_model",
            "Siatka STL zbiornika = zmierzony model + tekstura: obrys w granicach modelu powiększonego "
            "o wysokość tekstury, objętość od 99.5 % do 110 % modelu.",
            inside and vol_ok,
            {"mesh_volume_mm3": round(mc.volume_mm3, 1), "model_volume_mm3": round(part.volume, 1),
             "bbox_min": [round(x, 2) for x in mc.bbox_min], "bbox_max": [round(x, 2) for x in mc.bbox_max]},
            "The print mesh does not match the measured model.",
        ),
    ]


def _radial_extent_mm(part: Part) -> float:
    """Max distance of the solid from the Z axis, measured on sampled edge
    points (rib tips are curved edges, not vertices) and on a dense grid over
    every large freeform (B-spline) face — a lofted bowl's widest point lies
    inside its skin face, far from any edge."""
    best = 0.0
    for vertex in part.vertices():
        best = max(best, math.hypot(vertex.X, vertex.Y))
    for edge in part.edges():
        if edge.geom_type == GeomType.LINE:
            continue  # the distance to the axis is convex along a line: max at a vertex
        for k in range(17):
            pt = edge.position_at(k / 16)
            best = max(best, math.hypot(pt.X, pt.Y))
    for face in part.faces():
        if face.geom_type != GeomType.BSPLINE or face.area < _FREEFORM_FACE_MIN_AREA_MM2:
            continue
        for i in range(_FREEFORM_U_SAMPLES):
            for j in range(_FREEFORM_V_SAMPLES):
                pt = face.position_at(i / (_FREEFORM_U_SAMPLES - 1), j / (_FREEFORM_V_SAMPLES - 1))
                best = max(best, math.hypot(pt.X, pt.Y))
    return best


# Dense sampling of large freeform faces for the outer-diameter measurement
# (about 10 samples per spiral groove around, ~1 mm vertically).
_FREEFORM_FACE_MIN_AREA_MM2 = 1000.0
_FREEFORM_U_SAMPLES = 361
_FREEFORM_V_SAMPLES = 128


def _skin_margin_mm(result: PlanterResult, r_of: Callable[[float], float], z_lo: float,
                    z_hi: float) -> float:
    """Smallest (outer boundary radius − region radius r_of(z)) for z in
    [z_lo, z_hi], analytic — the freeform skin is built through these exact
    values. Below the edge chamfer the 45 deg foot cone; up to the reservoir
    top the profile minus the groove depth (the petal relief only adds
    material, so the cup profile is a lower bound); above it the Petal
    Crown's inner face, the Rose Bloom's petals (no material above the top
    of other forms)."""
    b = result.dimensions.bowl
    assert b is not None
    c = p.EDGE_CHAMFER_MM
    r_c = b.outer_radius(c)
    h = b.reservoir_height_mm
    zs = np.arange(max(0.0, z_lo), min(h, z_hi) + 0.05, 0.05)
    margins = [((r_c - c + z) if z < c else (b.outer_radius(z) - b.groove_amplitude(z))) - r_of(z)
               for z in zs]
    if isinstance(b, PetalDimensions) and z_hi > h:
        margins += [b.crown_inner_radius(z) - r_of(z)
                    for z in np.arange(h, min(z_hi, b.crown_top_mm) + 0.05, 0.05)]
    if isinstance(b, RoseBloomDimensions) and z_hi > h:
        # Above the round rim only petals: none comes inside this radius
        # (sampled by derive_rose_bloom; 0.5 mm kept for the surface between
        # the samples).
        r_petals = result.dimensions.functional.wall_outer_radius_mm + b.min_opening_clearance_mm - 0.5
        margins += [r_petals - r_of(z) for z in np.arange(h, min(z_hi, b.top_z_mm) + 0.05, 0.05)]
    return float(min(margins))


def _reservoir_material(result: PlanterResult, region: Part, r_max: float | Callable[[float], float],
                        z_lo: float, z_hi: float) -> tuple[Part | None, str]:
    """``reservoir ∩ region`` (region inside radius ``r_max`` — a constant or
    a function of z — for z in [z_lo, z_hi]).

    Cylinder: the plain boolean. Freeform forms (Organic Bowl, Petal Crown):
    the pot is the solid bounded by its outer skin minus its cavity, so
    inside the skin (checked analytically: the skin stays outside the
    region's radius at every height) the intersection is exactly ``region
    (below the top) − cavity`` — the same result without a boolean against
    the freeform skin (those took minutes and up to 8 GB of RAM).
    """
    b = result.dimensions.bowl
    if b is None:
        return result.reservoir.part & region, "boolean"
    r_of = r_max if callable(r_max) else (lambda _z: r_max)
    margin = _skin_margin_mm(result, r_of, z_lo, z_hi)
    if margin <= 0:
        raise ValueError(f"region reaches the outer skin (margin {margin:.2f} mm)")
    below_top = Pos(0, 0, -1) * Cylinder(_radial_extent_mm(region) + 1, b.reservoir_height_mm + 1,
                                         align=(Align.CENTER, Align.CENTER, Align.MIN))
    return (region & below_top) - result.reservoir.cavity, (
        f"region − cavity (skin >= {margin:.2f} mm outside the region)")


def _interference_check(name_a: str, a: Part, name_b: str, b: Part,
                        result: PlanterResult | None = None) -> ValidationCheck:
    if result is not None and result.dimensions.bowl is not None:
        # The insert's radius at each height: its envelope (column, funnel,
        # body, seat), never more than its measured extent (the rim).
        f, r_ext = result.dimensions.functional, _radial_extent_mm(b)
        hit, _how = _reservoir_material(
            result, b, lambda z: min(r_ext, max(_insert_envelope_radius(z, f), 0.0)) if z >= 0 else r_ext,
            0.0, b.bounding_box().max.Z)
        overlap = hit.volume if hit is not None else 0.0
    else:
        overlap = (a & b).volume
    return ValidationCheck(
        id=f"no_interference_{name_a}_{name_b}",
        description=f"Części '{name_a}' i '{name_b}' w pozycji złożonej nie przenikają się.",
        expected="< 1.0 mm^3",
        actual=overlap,
        tolerance=None,
        status=PASSED if overlap < 1.0 else FAILED,
        message="" if overlap < 1.0 else f"Parts overlap by {overlap:.2f} mm^3.",
    )


def _min_check(check_id: str, description: str, minimum: float, actual: float) -> ValidationCheck:
    ok = actual >= minimum
    return ValidationCheck(
        id=check_id,
        description=description,
        expected=f">= {minimum}",
        actual=actual,
        tolerance=None,
        status=PASSED if ok else FAILED,
        message="" if ok else f"Expected >= {minimum}, got {actual}.",
    )


def _pattern_confinement_check(result: PlanterResult) -> ValidationCheck:
    """Everything inside the functional wall's outer surface must be exactly
    the functional shell (+ label): the pattern lives only in the decor zone."""
    f = result.dimensions.functional
    inner = Pos(0, 0, -1) * Cylinder(
        f.wall_outer_radius_mm - 0.6, f.reservoir_height_mm + 2,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    )
    actual = (result.reservoir.part & inner).volume
    expected = (reservoir_functional_shell(result.dimensions) & inner).volume
    diff = abs(actual - expected)
    return ValidationCheck(
        id="pattern_confined_to_decor_zone",
        description=(
            "Wzór dekoracyjny nie zmienia geometrii funkcjonalnej: zbiornik wewnątrz "
            "ścianki funkcjonalnej jest identyczny z powłoką funkcjonalną."
        ),
        expected=0.0,
        actual=diff,
        tolerance=1e-3,
        status=PASSED if diff <= 1e-3 else FAILED,
        message="" if diff <= 1e-3 else f"Pattern changes functional geometry by {diff:.4f} mm^3.",
    )


def not_applicable_checks(result: PlanterResult) -> dict[str, str]:
    """Checks deliberately not run for this variant, with the reason (written
    to the report, so the requirements ledger can tell "not applicable" from
    "missing")."""
    na: dict[str, str] = {}
    if result.reservoir.print_mesh is None:
        reason = ("brak osobnej siatki do druku: STL to zsiatkowany model B-rep (tylko Rose Bloom "
                  "z teksturą łączy siatkę w manifold3d)")
        na = {f"reservoir_print_mesh_{k}": reason for k in ("watertight", "printable", "matches_model")}
    if result.dimensions.bowl is not None:
        return {
            **na,
            "pattern_confined_to_decor_zone": (
                f"forma {result.dimensions.variant.form.type} nie przyjmuje wzorów dekoracyjnych "
                "(derive_dimensions wymusza texture: smooth); interfejs wkładu "
                "sprawdzają rim_seat_matches_insert i insert_clearance_min"
            ),
        }
    return na


def floor_underside_z(part: Part, x: float, y: float, z_from: float, z_to: float) -> float | None:
    """Lowest Z of ``part`` material on a thin vertical probe at (x, y)."""
    probe = Pos(x, y, z_from) * Cylinder(0.15, z_to - z_from, align=(Align.CENTER, Align.CENTER, Align.MIN))
    hit = part & probe
    if hit is None or hit.volume <= 0:
        return None
    return hit.bounding_box().min.Z


def measured_funnel_slope_deg(result: PlanterResult) -> float | None:
    """Funnel slope measured on the solid (underside), half-way between two
    radial slots, between two radii inside the column/wall."""
    f = result.dimensions.functional
    a = math.pi / p.FLOOR_SLOT_COUNT  # half-way between two radial slots
    r1 = f.wick_column_radius_mm + 4.0
    r2 = f.insert_inner_radius_mm - 4.0
    zs = []
    for r in (r1, r2):
        z = floor_underside_z(result.insert.part, r * math.cos(a), r * math.sin(a),
                              f.z_column_bottom_mm, f.height_mm)
        if z is None:
            return None
        zs.append(z)
    return math.degrees(math.atan((zs[1] - zs[0]) / (r2 - r1)))


def wick_bottom_open_fraction(result: PlanterResult) -> float:
    """Open (slot) fraction of the wick column's bottom plate, measured on
    the solid: 1 − material / disc volume over the bore and plate height."""
    f = result.dimensions.functional
    r_bore = f.wick_column_radius_mm - p.WALL_THICKNESS_MM
    disc = Pos(0, 0, f.z_column_bottom_mm) * Cylinder(
        r_bore, p.WICK_BOTTOM_THICKNESS_MM, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )
    hit = result.insert.part & disc
    material = hit.volume if hit is not None else 0.0
    return 1.0 - material / disc.volume


def _wick_bottom_check(result: PlanterResult) -> ValidationCheck:
    """REQ-020: the wick column is closed by a plate whose openings are only
    the narrow slots (soil stays in, water gets in)."""
    fi = result.insert.features
    open_fraction = wick_bottom_open_fraction(result)
    ok = (
        0.0 < open_fraction < 0.6
        and fi.wick_bottom_slot_count >= 1
        and fi.wick_bottom_slot_width_mm <= p.WICK_BOTTOM_SLOT_WIDTH_MM + 1e-9
    )
    return ValidationCheck(
        id="wick_column_bottom_closed",
        description=(
            "Kolumna knotowa zamknięta od dołu dnem z wąskimi szczelinami "
            f"(≤ {p.WICK_BOTTOM_SLOT_WIDTH_MM} mm); udział otworów mierzony na bryle."
        ),
        expected=f"0 < open fraction < 0.6, slots <= {p.WICK_BOTTOM_SLOT_WIDTH_MM} mm",
        actual={"open_fraction": round(open_fraction, 3),
                "slot_count": fi.wick_bottom_slot_count,
                "slot_width_mm": fi.wick_bottom_slot_width_mm},
        tolerance=None,
        status=PASSED if ok else FAILED,
        message="" if ok else "Wick column bottom is open or has too wide openings.",
    )


def _funnel_slope_check(result: PlanterResult) -> ValidationCheck:
    measured = measured_funnel_slope_deg(result)
    tol = p.tolerance_for("funnel_radial_slope_deg")
    ok = measured is not None and abs(measured - p.FUNNEL_RADIAL_SLOPE_DEG) <= tol
    return ValidationCheck(
        id="funnel_radial_slope",
        description="Zmierzony na bryle spadek gładkiego lejka (spód) zgodny ze specyfikacją.",
        expected=p.FUNNEL_RADIAL_SLOPE_DEG,
        actual=measured,
        tolerance=tol,
        status=PASSED if ok else FAILED,
        message="" if ok else f"Measured funnel slope {measured} deg.",
    )


def _rim_seat_check(result: PlanterResult) -> ValidationCheck:
    """The insert interface at the top (inner wall r_in + 45 deg seat) must be
    identical to the functional shell's for every reservoir form."""
    f = result.dimensions.functional
    b = result.dimensions.bowl
    # Cylinder: the whole 6 mm top band. Organic Bowl (no rim band): the
    # interface proper — the r_in band under the seat and the 45 deg seat;
    # below it the bowl's wall deliberately leaves r_in (clearance checked
    # by insert_clearance_min).
    band = 6.0 if b is None else f.reservoir_height_mm - b.interface_start_mm()
    r_out = f.wall_outer_radius_mm - p.EDGE_CHAMFER_MM - 0.1
    region = revolve_profile([
        (f.reservoir_inner_radius_mm - 1.0, f.reservoir_height_mm - band),
        (r_out, f.reservoir_height_mm - band),
        (r_out, f.reservoir_height_mm + 1.0),
        (f.reservoir_inner_radius_mm - 1.0, f.reservoir_height_mm + 1.0),
    ])
    actual_hit, _how = _reservoir_material(result, region, r_out, f.reservoir_height_mm - band,
                                           f.reservoir_height_mm + 1.0)
    expected_hit = reservoir_functional_shell(result.dimensions) & region
    actual = actual_hit.volume if actual_hit is not None else 0.0
    expected = expected_hit.volume if expected_hit is not None else 0.0
    diff = abs(actual - expected)
    return ValidationCheck(
        id="rim_seat_matches_insert",
        description="Rant i gniazdo 45° zbiornika identyczne z interfejsem wkładu (każda forma).",
        expected=round(expected, 3),
        actual=round(actual, 3),
        tolerance=1e-2,
        status=PASSED if diff <= 1e-2 else FAILED,
        message="" if diff <= 1e-2 else f"Rim band differs by {diff:.3f} mm^3.",
    )


def _insert_clearance_check(result: PlanterResult) -> ValidationCheck:
    """Smallest gap between the reservoir's inner surface and the insert below
    the seat, measured with an exact OCCT distance. The inner surface is the
    boundary of the reservoir cavity (a simple solid), so the distance is
    taken to the cavity's faces — not to the whole (possibly lofted) pot."""
    f = result.dimensions.functional
    z_cut = f.z_seat_start_mm - 0.5
    below = Pos(0, 0, -1) * Box(1000, 1000, z_cut + 1,
                                align=(Align.CENTER, Align.CENTER, Align.MIN))
    inner_faces = []
    for fc in result.reservoir.cavity.faces():
        face_bottom = fc.bounding_box().min.Z
        if face_bottom < z_cut:
            inner_faces.append(fc)
    gap = Compound(children=inner_faces).distance_to(result.insert.part & below)
    ok = gap >= p.FIT_CLEARANCE_MM - p.tolerance_for("fit_clearance")
    return ValidationCheck(
        id="insert_clearance_min",
        description="Najmniejszy luz zbiornik–wkład poniżej gniazda (zmierzony na bryłach).",
        expected=f">= {p.FIT_CLEARANCE_MM - p.tolerance_for('fit_clearance')}",
        actual=round(gap, 4),
        tolerance=p.tolerance_for("fit_clearance"),
        status=PASSED if ok else FAILED,
        message="" if ok else f"Insert comes within {gap:.3f} mm of the reservoir.",
    )


def _floor_closed_check(result: PlanterResult) -> ValidationCheck:
    """The reservoir floor is a full, closed slab under the whole cavity."""
    f = result.dimensions.functional
    b = result.dimensions.bowl
    r_floor = b.floor_inner_radius_mm if b is not None else f.reservoir_inner_radius_mm
    slab = Pos(0, 0, 0.7) * Cylinder(r_floor, p.FLOOR_THICKNESS_MM - 0.7,
                                     align=(Align.CENTER, Align.CENTER, Align.MIN))
    hit, _how = _reservoir_material(result, slab, r_floor, 0.7, p.FLOOR_THICKNESS_MM)
    filled = (hit.volume if hit is not None else 0.0) / slab.volume
    ok = filled >= 1 - 1e-6
    return ValidationCheck(
        id="reservoir_floor_closed",
        description="Dno zbiornika jest pełne i szczelne pod całym wnętrzem.",
        expected=1.0,
        actual=round(filled, 9),
        tolerance=1e-6,
        status=PASSED if ok else FAILED,
        message="" if ok else "Reservoir floor has openings.",
    )


def _geometry_checks(result: PlanterResult, measurements: dict[str, Measurements]) -> list[ValidationCheck]:
    f = result.dimensions.functional
    res, ins = result.reservoir, result.insert
    parts = result.parts()

    res_bb = res.part.bounding_box()
    ins_bb = ins.part.bounding_box()
    measured_outer_d = 2 * _radial_extent_mm(res.part)
    assembled_height = ins_bb.max.Z - res_bb.min.Z
    column_gap = ins_bb.min.Z - p.FLOOR_THICKNESS_MM
    measured_clearance = res.features.inner_diameter_mm / 2 - ins.features.outer_diameter_mm / 2
    soil_depth = ins.features.top_z_mm - ins.features.floor_top_max_z_mm
    max_footprint = max(
        max(m.bounding_box_mm.x_mm, m.bounding_box_mm.y_mm) for m in measurements.values()
    )
    fi = ins.features
    probe = Pos(fi.fill_tube_center_radius_mm, 0, 0) * Cylinder(
        fi.fill_tube_inner_diameter_mm / 2 - 0.1, 2 * f.height_mm,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    )
    tube_hit = ins.part & probe
    tube_blockage = tube_hit.volume if tube_hit is not None else 0.0

    checks = [
        _dimension_check(
            "outer_diameter",
            "Zmierzona średnica zewnętrzna zbiornika (z wzorem / brzuśca misy) zgodna z wariantem.",
            res.features.outer_diameter_mm,
            measured_outer_d,
            p.tolerance_for("outer_diameter_tolerance"),
        ),
        _dimension_check(
            "assembled_height",
            "Zmierzona wysokość po złożeniu (dno zbiornika -> góra wkładu) zgodna z wariantem.",
            f.height_mm,
            assembled_height,
            p.tolerance_for("height_tolerance"),
        ),
        _dimension_check(
            "reservoir_wall_thickness",
            "Grubość ścianki funkcjonalnej zbiornika zgodna ze specyfikacją.",
            p.WALL_THICKNESS_MM,
            (res.features.functional_wall_outer_diameter_mm - res.features.inner_diameter_mm) / 2,
            p.tolerance_for("wall_thickness"),
        ),
        _dimension_check(
            "fit_clearance",
            "Luz promieniowy wkład/zbiornik zgodny ze specyfikacją.",
            p.FIT_CLEARANCE_MM,
            measured_clearance,
            p.tolerance_for("fit_clearance"),
        ),
        _dimension_check(
            "wick_column_floor_gap",
            "Zmierzony prześwit kolumn knotowych nad dnem zbiornika.",
            p.WICK_COLUMN_FLOOR_GAP_MM,
            column_gap,
            p.tolerance_for("wick_column_floor_gap"),
        ),
        _min_check(
            "soil_depth",
            "Głębokość ziemi nad najwyższym punktem dna nie mniejsza niż min_soil_depth.",
            p.MIN_SOIL_DEPTH_MM,
            soil_depth,
        ),
        _dimension_check(
            "fill_tube_inner_diameter",
            "Średnica rurki do dolewania zgodna ze specyfikacją.",
            p.FILL_TUBE_INNER_DIAMETER_MM,
            fi.fill_tube_inner_diameter_mm,
            p.tolerance_for("fill_tube_inner_diameter"),
        ),
        ValidationCheck(
            id="fill_tube_unobstructed",
            description="Otwór rurki do dolewania jest drożny na całej wysokości wkładu, do zbiornika.",
            expected="0 mm^3",
            actual=tube_blockage,
            tolerance=1e-6,
            status=PASSED if tube_blockage <= 1e-6 else FAILED,
            message="" if tube_blockage <= 1e-6 else "Material inside the fill-tube bore.",
        ),
        ValidationCheck(
            id="wick_column_count",
            description="Dokładnie jedna kolumna knotowa (jeden knot).",
            expected=1,
            actual=fi.wick_column_count,
            tolerance=0,
            status=PASSED if fi.wick_column_count == len(f.wick_column_centers_mm) == 1 else FAILED,
        ),
        ValidationCheck(
            id="wick_slot_count",
            description="Liczba szczelin na kolumnę zgodna ze specyfikacją.",
            expected=p.WICK_SLOT_COUNT,
            actual=fi.wick_slot_count,
            tolerance=0,
            status=PASSED if fi.wick_slot_count == p.WICK_SLOT_COUNT else FAILED,
        ),
        _min_check(
            "funnel_slot_count",
            "Lejek ma otwory poprzeczne (co najmniej połowa docelowej liczby).",
            math.ceil(p.FLOOR_SLOT_COUNT / 2),
            fi.funnel_slot_count,
        ),
        _funnel_slope_check(result),
        _wick_bottom_check(result),
        ValidationCheck(
            id="grip_notch_count",
            description="Kołnierz wkładu ma dwa wycięcia na palce.",
            expected=2,
            actual=fi.grip_notch_count,
            tolerance=0,
            status=PASSED if fi.grip_notch_count == 2 else FAILED,
        ),
        ValidationCheck(
            id="water_capacity_positive",
            description="Zbiornik ma dodatnią pojemność wody do poziomu nominalnego (zmierzone na geometrii).",
            expected="> 0 ml",
            actual=result.water_capacity_ml,
            tolerance=None,
            status=PASSED if result.water_capacity_ml > 0 else FAILED,
        ),
        ValidationCheck(
            id="fits_printer_bed",
            description="Obrys każdej części mieści się na stole drukarki.",
            expected=f"<= {p.PRINTER_BED_SIZE_MM}",
            actual=max_footprint,
            tolerance=None,
            status=PASSED if max_footprint <= p.PRINTER_BED_SIZE_MM else FAILED,
        ),
        ValidationCheck(
            id="exactly_two_parts",
            description="Doniczka składa się dokładnie z dwóch drukowanych części.",
            expected=2,
            actual=len(parts),
            tolerance=0,
            status=PASSED if len(parts) == 2 else FAILED,
        ),
        *([_pattern_confinement_check(result)] if result.dimensions.bowl is None else []),
        _rim_seat_check(result),
        _insert_clearance_check(result),
        _floor_closed_check(result),
        _interference_check(RESERVOIR, parts[RESERVOIR], INSERT, parts[INSERT], result),
    ]
    checks.append(_overhang_check(RESERVOIR, print_oriented(RESERVOIR, parts[RESERVOIR])))
    checks.append(_insert_supports_check(result))
    if result.reservoir.print_mesh is not None:
        checks.extend(_print_mesh_checks(result))
    return checks


def _insert_supports_check(result: PlanterResult) -> ValidationCheck:
    """REQ-005/REQ-021: the only surfaces of the insert steeper than the
    overhang limit must be the smooth funnel underside (printed on slicer
    supports by the user's choice) — measured on the solid."""
    f = result.dimensions.functional
    oriented = print_oriented(INSERT, result.insert.part)
    shift = oriented.bounding_box().min.Z - result.insert.part.bounding_box().min.Z
    z_lo = f.z_cup_bottom_mm + shift - 0.01
    z_hi = f.z_cup_bottom_mm + f.floor_outer_rise_mm + shift + 0.01
    offending = []
    supported_area = 0.0
    for angle, face in overhang_faces(oriented, p.MAX_OVERHANG_ANGLE_DEG):
        bb = face.bounding_box()
        under_funnel = (
            z_lo <= bb.min.Z and z_hi >= bb.max.Z
            and abs(angle - (90.0 - f.funnel_slope_deg)) <= 0.5
        )
        if under_funnel:
            supported_area += face.area
        else:
            offending.append((round(angle, 1), round(bb.min.Z, 2)))
    ok = not offending
    return ValidationCheck(
        id="insert_supports_only_under_funnel",
        description=(
            "Wkład: jedyne nawisy > limitu to gładki spód lejka (podpory w slicerze, "
            "REQ-021); poza nim brak nawisów."
        ),
        expected="overhangs only on the funnel underside",
        actual={"funnel_underside_area_mm2": round(supported_area, 1),
                "other_overhangs": offending},
        tolerance=None,
        status=PASSED if ok else FAILED,
        message="" if ok else f"Unexpected overhangs (angle, z): {offending}",
    )


def rebuild_and_determinism_checks(first: PlanterResult) -> list[ValidationCheck]:
    try:
        second = build_model(first.dimensions.variant.id)
    except Exception as exc:  # noqa: BLE001 - deliberately captured for the report
        return [
            ValidationCheck(
                id="rebuild_succeeds",
                description="Wszystkie części dają się odbudować bez błędu.",
                expected="no exception",
                actual=f"{type(exc).__name__}: {exc}",
                tolerance=None,
                status=FAILED,
                message="Rebuilding raised an unhandled exception.",
            )
        ]

    def same(a: Part, b: Part) -> bool:
        ma, mb = measure(a, density_kg_mm3=p.MATERIAL_DENSITY_KG_MM3), measure(
            b, density_kg_mm3=p.MATERIAL_DENSITY_KG_MM3
        )
        return (
            ma.solid_count == mb.solid_count
            and abs(ma.volume_mm3 - mb.volume_mm3) < 1e-6
            and abs(ma.surface_area_mm2 - mb.surface_area_mm2) < 1e-6
            and ma.bounding_box_mm == mb.bounding_box_mm
        )

    identical = (
        all(same(first.parts()[n], second.parts()[n]) for n in PART_NAMES)
        and first.reservoir.features == second.reservoir.features
        and first.insert.features == second.insert.features
    )
    return [
        ValidationCheck(
            id="rebuild_succeeds",
            description="Wszystkie części dają się odbudować bez błędu.",
            expected="no exception",
            actual="no exception",
            tolerance=None,
            status=PASSED,
        ),
        ValidationCheck(
            id="rebuild_deterministic",
            description="Dwa niezależne budowania dają identyczne pomiary i cechy wszystkich części.",
            expected="identical",
            actual="identical" if identical else "differs",
            tolerance=None,
            status=PASSED if identical else FAILED,
            message="" if identical else "Rebuilt parts differ from the first build.",
        ),
    ]


def _measurements_dict(m: Measurements) -> dict[str, Any]:
    return {
        "solid_count": m.solid_count,
        "is_valid": m.is_valid,
        "volume_mm3": m.volume_mm3,
        "surface_area_mm2": m.surface_area_mm2,
        "bounding_box_mm": {
            "x": m.bounding_box_mm.x_mm,
            "y": m.bounding_box_mm.y_mm,
            "z": m.bounding_box_mm.z_mm,
        },
        "mass_kg": m.mass_kg,
    }


def _outcome_dict(outcome: ExportOutcome | RenderOutcome) -> dict[str, Any]:
    d: dict[str, Any] = {"status": outcome.status, "path": outcome.path}
    if outcome.error:
        d["error"] = outcome.error
    return d


PartExports = tuple[ExportOutcome, ExportOutcome, RenderOutcome]


def build_report(
    result: PlanterResult,
    measurements: dict[str, Measurements],
    exports: dict[str, PartExports],
    extra_previews: dict[str, RenderOutcome],
    *,
    include_rebuild_checks: bool = True,
) -> dict[str, Any]:
    """``measurements``/``exports`` keyed by part name (PART_NAMES);
    ``extra_previews`` = assembly / exploded / section renders."""
    checks: list[ValidationCheck] = []
    for name in PART_NAMES:
        checks.extend(_solid_checks(name, measurements[name]))
    checks.extend(_geometry_checks(result, measurements))
    if include_rebuild_checks:
        checks.extend(rebuild_and_determinism_checks(result))

    for name in PART_NAMES:
        step, stl, _preview = exports[name]
        for kind, outcome in (("step", step), ("stl", stl)):
            label = f"{name}_export_{kind}_exists"
            checks.append(
                ValidationCheck(
                    id=label,
                    description=f"{label.replace('_', ' ')} succeeded and produced a non-empty file.",
                    expected=PASSED,
                    actual=outcome.status,
                    tolerance=None,
                    status=outcome.status,
                    message=outcome.error or "",
                )
            )

    overall = PASSED if all(c.status == PASSED for c in checks) else FAILED
    variant = result.dimensions.variant
    f = result.dimensions.functional
    features: dict[str, dict[str, Any]] = {
        RESERVOIR: asdict(result.reservoir.features),
        INSERT: asdict(result.insert.features),
    }
    report: dict[str, Any] = {
        "status": overall,
        "spec_version": p.SPEC_VERSION,
        "model_id": p.MODEL_ID,
        "variant": {
            "id": variant.id,
            "description": variant.description,
            "outer_diameter_mm": variant.outer_diameter_mm,
            "height_mm": variant.height_mm,
            "pattern": asdict(variant.texture),
        },
        "generated_at": datetime.now(UTC).isoformat(),
        "volumes": {
            "nominal_water_level_z_mm": result.nominal_water_level_z_mm,
            "water_capacity_ml": result.water_capacity_ml,
            "soil_volume_ml": result.soil_volume_ml,
        },
        "functional": {
            "wick_column_centers_mm": [list(c) for c in f.wick_column_centers_mm],
            "floor_outer_rise_mm": f.floor_outer_rise_mm,
            "floor_inner_rise_mm": f.floor_inner_rise_mm,
            "soil_depth_mm": f.soil_depth_mm,
        },
        "parts": {
            name: {
                "model": _measurements_dict(measurements[name]),
                "features": features[name],
                "print_orientation": "upright (insert stands on its wick columns)"
                if name == INSERT
                else "upright",
            }
            for name in PART_NAMES
        },
        "checks": [c.as_dict() for c in checks],
        "not_applicable_checks": not_applicable_checks(result),
        "exports": {
            **{
                name: {
                    "step": _outcome_dict(exports[name][0]),
                    "stl": _outcome_dict(exports[name][1]),
                    "preview": _outcome_dict(exports[name][2]),
                }
                for name in PART_NAMES
            },
            "previews": {k: _outcome_dict(v) for k, v in extra_previews.items()},
        },
    }
    warnings = [
        f"{name} preview rendering failed (reported independently): {exports[name][2].error}"
        for name in PART_NAMES
        if exports[name][2].status != PASSED
    ] + [
        f"{k} preview rendering failed (reported independently): {v.error}"
        for k, v in extra_previews.items()
        if v.status != PASSED
    ]
    if warnings:
        report["warnings"] = warnings
    return report


def error_report(exc: Exception, stage: str, variant_id: str) -> dict[str, Any]:
    skipped = {"status": "skipped", "path": ""}
    return {
        "status": FAILED,
        "spec_version": p.SPEC_VERSION,
        "model_id": p.MODEL_ID,
        "variant": {"id": variant_id},
        "generated_at": datetime.now(UTC).isoformat(),
        "parts": None,
        "checks": [
            ValidationCheck(
                id="no_unhandled_exceptions",
                description=f"Pipeline stage '{stage}' completes without raising.",
                expected="no exception",
                actual=f"{type(exc).__name__}: {exc}",
                tolerance=None,
                status=FAILED,
                message=f"Unhandled exception during '{stage}': {exc}",
            ).as_dict()
        ],
        "exports": {
            **{name: {"step": skipped, "stl": skipped, "preview": skipped} for name in PART_NAMES},
            "previews": {},
        },
    }
