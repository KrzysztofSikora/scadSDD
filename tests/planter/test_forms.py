"""Reservoir forms — the Organic Bowl variant (v5.1.0, REQ-022..REQ-026).

One session-scoped bowl build (~1 min, lofted spiral skin); the insert is
shared with the default variant because its geometry does not depend on
the reservoir form.
"""

from __future__ import annotations

import json
import math

import numpy as np
import pytest
from build123d import Align, Box, Cylinder, Pos, import_step

from cad_project.parameters import SpecificationError
from cad_project.planter import parameters as p
from cad_project.planter.forms import (
    FORM_ORGANIC_BOWL,
    FORM_PETAL_CROWN,
    FORM_ROSE,
    FormSpec,
    PetalDimensions,
    RoseDimensions,
    derive_bowl,
    derive_petal,
)
from cad_project.planter.model import print_oriented
from cad_project.planter.validation import (
    _floor_closed_check,
    _insert_clearance_check,
    _interference_check,
    _radial_extent_mm,
    _rim_seat_check,
    max_overhang_angle_deg,
)

BOWL = "organic-bowl"
_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


def test_bowl_shape_matches_the_design(bowl_result):
    """Wide rounded belly, narrower base and opening, flat base, rounded
    smooth top edge, spiral grooves (REQ-022) — on the profile and the solid."""
    b = bowl_result.dimensions.bowl
    assert b is not None
    assert b.belly_radius_mm > b.base_radius_mm and b.belly_radius_mm > b.top_radius_mm
    assert 2 * _radial_extent_mm(bowl_result.reservoir.part) == pytest.approx(
        2 * b.belly_radius_mm, abs=p.tolerance_for("outer_diameter_tolerance")
    )
    assert abs(b.outer_slope(b.belly_height_mm)) < 1e-9  # smooth belly
    # Grooves: none on the flat base, full on the body, faded out at the lip.
    assert b.groove_window(0.0) == 0.0
    assert b.groove_window(b.lip_start_mm()) == 0.0
    assert b.groove_window(b.belly_height_mm) == pytest.approx(1.0)
    f = bowl_result.reservoir.features
    assert f.form == FORM_ORGANIC_BOWL and f.groove_count == b.groove_count


def test_bowl_is_a_ball_on_a_wide_flat_base(bowl_result, built_result):
    """REQ-027: ball-like section like the reference photo — convex from the
    base up to the small rim fillet (no waist/neck), the lower body is one
    spherical arc whose flat base is a chord (no visible foot), and the base
    is at least as wide as the cylinder pot's, so it tips no easier."""
    b = bowl_result.dimensions.bowl
    r_lo = b._arcs()[0]
    h = b.reservoir_height_mm
    zs = [i * 0.25 for i in range(int(h * 4) + 1)]
    slopes = [b.outer_slope(z) for z in zs]
    assert all(s2 <= s1 + 1e-9 for s1, s2 in zip(slopes, slopes[1:], strict=False))  # convex
    for z in (0.0, b.belly_height_mm / 2):  # lower body on one sphere centred at the belly
        assert math.hypot(b.outer_radius(z) - (b.belly_radius_mm - r_lo),
                          z - b.belly_height_mm) == pytest.approx(r_lo)
    assert b.outer_slope(0.0) > 0  # leaves the table on the curve: no vertical foot band
    assert 2 * b.base_radius_mm >= built_result.dimensions.functional.outer_diameter_mm


def test_bowl_has_no_rim_and_a_rounded_opening(bowl_result):
    """REQ-028: no cylindrical rim band or collar — the convex wall runs
    tangent-continuously up to the opening, the spiral texture reaches just
    below the rounded top edge and fades out there; the insert interface
    (r_in + 45 deg seat) is inside the thickened top of the wall."""
    b = bowl_result.dimensions.bowl
    f = bowl_result.dimensions.functional
    h, z_lip = b.reservoir_height_mm, b.lip_start_mm()
    # No vertical band anywhere above the belly: the wall keeps closing in.
    assert all(b.outer_slope(z) < -1e-6 for z in (b.belly_height_mm + 0.5 + i * 0.25
                                                   for i in range(int((h - 51) * 4))))
    # Tangent continuity (no step/kink): slopes match across both joints.
    for z in (b.belly_height_mm, z_lip):
        assert b.outer_slope(z - 1e-6) == pytest.approx(b.outer_slope(z + 1e-6), abs=1e-3)
    # Rounded top edge: the lip ends at the flat top face at 70 deg.
    assert math.degrees(math.atan(-b.outer_slope(h - 1e-9))) == pytest.approx(70.0, abs=0.1)
    assert h - z_lip < b.lip_radius_mm
    # Texture reaches the top: grooves still >= half depth 1.5 fade-heights
    # below the lip, zero at the lip.
    assert b.groove_window(z_lip - 0.5 * b.groove_top_fade_height_mm) > 0.4
    assert h - z_lip + b.groove_top_fade_height_mm < 10.0
    # Insert interface inside: exactly r_in from interface start to the seat.
    z_if = b.interface_start_mm()
    for z in (z_if, (z_if + h - b.seat_chamfer_mm) / 2, h - b.seat_chamfer_mm):
        assert b.inner_radius(z) == pytest.approx(f.reservoir_inner_radius_mm, abs=1e-9)
    assert b.top_radius_mm >= f.wall_outer_radius_mm  # top face no narrower than before
    top_z = bowl_result.reservoir.part.bounding_box().max.Z
    assert abs(top_z - h) < 1e-3


def test_insert_is_unchanged_and_fits_the_bowl(bowl_result, built_result):
    """REQ-023: identical insert, identical seat, >= fit clearance, no overlap."""
    assert bowl_result.dimensions.functional == built_result.dimensions.functional
    assert bowl_result.insert.features == built_result.insert.features
    assert bowl_result.insert.part.volume == pytest.approx(built_result.insert.part.volume,
                                                           abs=1e-6)
    assert _rim_seat_check(bowl_result).status == "passed"
    assert _insert_clearance_check(bowl_result).status == "passed"
    assert (bowl_result.reservoir.part & bowl_result.insert.part).volume < 1.0


def test_bowl_prints_without_supports_and_has_a_closed_floor(bowl_result):
    """REQ-024 — dense overhang scan of the lofted skin + full floor slab."""
    oriented = print_oriented("reservoir", bowl_result.reservoir.part)
    angle, _z = max_overhang_angle_deg(oriented)
    assert angle <= p.MAX_OVERHANG_ANGLE_DEG + 0.5
    assert bowl_result.dimensions.bowl.max_outer_slope_deg <= p.MAX_OVERHANG_ANGLE_DEG
    assert _floor_closed_check(bowl_result).status == "passed"
    assert len(bowl_result.reservoir.part.solids()) == 1
    assert bowl_result.reservoir.part.is_valid


def _bowl_form(**over: float) -> FormSpec:
    base = dict(p.get_variant(BOWL).form.params)
    base.update(over)
    return FormSpec(type=FORM_ORGANIC_BOWL, params=tuple(base.items()))


def _derive(form: FormSpec):
    return derive_bowl(
        form, p.check_engineering_preconditions(BOWL).functional, variant_id="t",
        floor_thickness=p.FLOOR_THICKNESS_MM, fit_clearance=p.FIT_CLEARANCE_MM,
        max_overhang_deg=p.MAX_OVERHANG_ANGLE_DEG, max_diameter=p.OUTER_DIAMETER_MAX_MM,
        bed_size=p.PRINTER_BED_SIZE_MM,
    )


def test_bowl_parameters_drive_the_geometry():
    """REQ-025: shape, texture intensity, wall thickness and groove count are
    parameters — each one changes the derived geometry or is checked."""
    ref = _derive(_bowl_form())
    wider = _derive(_bowl_form(belly_diameter=170.0))
    assert wider.belly_radius_mm == 85.0 and wider.max_outer_slope_deg < ref.max_outer_slope_deg
    deeper = _derive(_bowl_form(groove_depth=0.9))
    z = 60.0
    crest = math.radians(ref.groove_twist_deg) * z / ref.reservoir_height_mm  # spiral phase φ(z)
    valley = crest + math.pi / ref.groove_count
    assert deeper.textured_radius(crest, z) == pytest.approx(ref.textured_radius(crest, z))
    assert deeper.textured_radius(valley, z) < ref.textured_radius(valley, z)
    assert _derive(_bowl_form(groove_count=48)).groove_count == 48
    with pytest.raises(SpecificationError, match="wall_thickness"):
        _derive(_bowl_form(wall_thickness=3.0))  # rim band = the insert's seat
    with pytest.raises(SpecificationError, match="overhang"):
        _derive(_bowl_form(base_diameter=90.0))  # too steep for FDM
    with pytest.raises(SpecificationError, match="insert"):
        _derive(_bowl_form(base_diameter=104.0, belly_diameter=150.0,
                           belly_height=60.0))  # hits the insert


def test_existing_variants_are_unchanged(built_result):
    """REQ-026: the new form did not change the existing medium variant —
    same reservoir as the released v5.0.0, except the embossed release label
    on the floor, whose text carries the spec version ("v5.0.0" → current)."""
    release = p.REPO_ROOT / "output/planter/releases/v5.0.0/medium"
    released_model = json.loads(
        (release / "reports/validation-report.json").read_text(encoding="utf-8")
    )["parts"]["reservoir"]["model"]
    part = built_result.reservoir.part
    assert built_result.dimensions.variant.form.type == "cylinder"
    assert built_result.reservoir.features.label_text == f"medium v{p.SPEC_VERSION}"
    bb = part.bounding_box()
    for axis, size in zip("xyz", (bb.size.X, bb.size.Y, bb.size.Z), strict=True):
        assert size == pytest.approx(released_model["bounding_box_mm"][axis], abs=1e-3)
    # Compare against the released STEP layer by layer, never by subtracting
    # the two near-identical solids from each other: OCCT silently returns
    # the whole operand for such a cut (seen with the "v5.2.0" label). Cuts
    # with a plain box are reliable. Outside the label's layer on the floor
    # (z ∈ [floor, floor + emboss]) both solids must be identical; inside it
    # only the glyphs may differ.
    released = import_step(release / "step/reservoir.step")
    z_lo = p.FLOOR_THICKNESS_MM
    z_hi = p.FLOOR_THICKNESS_MM + p.LABEL_EMBOSS_HEIGHT_MM
    big = 2 * max(bb.size.X, bb.size.Y)

    def layer(shape, z0: float, z1: float):  # noqa: ANN001, ANN202
        return shape & (Pos(0, 0, z0) * Box(big, big, z1 - z0, align=_BOTTOM))

    for z0, z1 in ((-1.0, z_lo), (z_hi, bb.max.Z + 1.0)):
        new, old = layer(part, z0, z1), layer(released, z0, z1)
        assert new.volume == pytest.approx(old.volume, abs=1e-3), (z0, z1)
        assert new.area == pytest.approx(old.area, abs=1e-2), (z0, z1)
    new, old = layer(part, z_lo, z_hi), layer(released, z_lo, z_hi)
    assert new.volume != pytest.approx(old.volume, abs=1e-6), \
        "label text changed, so the label layer must differ"
    assert abs(part.volume - released.volume) < 50.0  # a few glyphs, not a wall


def test_bowl_floor_holds_the_wick_and_water(bowl_result):
    b = bowl_result.dimensions.bowl
    f = bowl_result.dimensions.functional
    assert b.floor_inner_radius_mm > f.wick_column_radius_mm + p.FIT_CLEARANCE_MM
    assert bowl_result.water_capacity_ml > 50
    probe = Pos(0, 0, p.FLOOR_THICKNESS_MM + 0.1) * Cylinder(b.floor_inner_radius_mm - 1, 0.1,
                                                            align=_BOTTOM)
    hit = bowl_result.reservoir.part & probe
    # only the embossed label touches the floor surface layer
    assert hit is None or hit.volume < 0.1 * probe.volume


# --- Petal Crown (v5.3.0, REQ-029) -------------------------------------------

PETAL = "petal-crown"


def test_petal_crown_shape_matches_the_design(petal_result, built_result):
    """REQ-029: a cup widening upwards, covered by staggered rows of
    `petal_count` petals whose lower rows stand further out (every petal edge
    faces upwards), ending above the reservoir in a scalloped crown of the
    top row's petals — the insert and its seat are unchanged."""
    b = petal_result.dimensions.bowl
    assert isinstance(b, PetalDimensions)
    f = petal_result.reservoir.features
    assert f.form == FORM_PETAL_CROWN
    assert f.petal_count == 5 and f.petal_rows == b.petal_rows
    assert b.base_radius_mm < b.top_radius_mm  # cup widens upwards
    # Rows: staggered by half a petal, lower rows stand further out.
    pitch = 2 * math.pi / b.petal_count
    tips = b.row_tips_mm()
    assert tips[-1] == pytest.approx(b.crown_top_mm)
    assert all(t1 < t2 for t1, t2 in zip(tips, tips[1:], strict=False))
    centre = np.array([0.5 * pitch])  # row 0 petal centre (u = 0)
    z_low = tips[0] - b.petal_bulge_fade_mm
    assert b.relief(centre, np.array([z_low]))[0] > b.relief(centre + 0.5 * pitch,
                                                               np.array([z_low]))[0] - 1e-9
    # Crown: scalloped rim above the reservoir height, tips 5x around.
    thetas = np.linspace(0, 2 * math.pi, 2000, endpoint=False)
    rim = b.top_edge(thetas)
    assert rim.min() > b.reservoir_height_mm and rim.max() == pytest.approx(b.crown_top_mm, abs=0.05)
    peaks = np.sum((rim > np.roll(rim, 1)) & (rim >= np.roll(rim, -1)))
    assert peaks == b.petal_count
    # Solid matches the description: height to the crown tips, measured width.
    bb = petal_result.reservoir.part.bounding_box()
    assert pytest.approx(b.crown_top_mm, abs=0.05) == bb.max.Z
    assert 2 * _radial_extent_mm(petal_result.reservoir.part) == pytest.approx(
        2 * b.belly_radius_mm, abs=p.tolerance_for("outer_diameter_tolerance"))
    # The crown's inner face is outside the insert rim: the insert can be lifted out.
    fn = petal_result.dimensions.functional
    assert b.crown_inner_radius(b.reservoir_height_mm) >= fn.wall_outer_radius_mm


def test_petal_crown_keeps_the_insert_and_fits(petal_result, built_result):
    """REQ-023 / REQ-029: identical insert, seat check, clearance, no overlap."""
    assert petal_result.dimensions.functional == built_result.dimensions.functional
    assert petal_result.insert.features == built_result.insert.features
    assert petal_result.insert.part.volume == pytest.approx(built_result.insert.part.volume,
                                                            abs=1e-6)
    assert _rim_seat_check(petal_result).status == "passed"
    assert _insert_clearance_check(petal_result).status == "passed"
    # Overlap via region − cavity with the analytic skin proof (a boolean
    # against the B-spline petal skin takes minutes).
    assert _interference_check("reservoir", petal_result.reservoir.part, "insert",
                               petal_result.insert.part, petal_result).status == "passed"


def test_petal_crown_prints_without_supports_and_is_one_valid_solid(petal_result):
    """REQ-024 / REQ-029: every face within the overhang limit, closed floor."""
    b = petal_result.dimensions.bowl
    assert b.max_outer_slope_deg <= p.MAX_OVERHANG_ANGLE_DEG
    assert b.max_inner_slope_deg <= p.MAX_OVERHANG_ANGLE_DEG
    oriented = print_oriented("reservoir", petal_result.reservoir.part)
    angle, _z = max_overhang_angle_deg(oriented)
    assert angle <= p.MAX_OVERHANG_ANGLE_DEG + 0.5
    assert _floor_closed_check(petal_result).status == "passed"
    part = petal_result.reservoir.part
    assert len(part.solids()) == 1 and part.volume > 0
    assert part.is_valid


def _petal_form(**over: float) -> FormSpec:
    base = dict(p.get_variant(PETAL).form.params)
    base.update(over)
    return FormSpec(type=FORM_PETAL_CROWN, params=tuple(base.items()))


def _derive_petal(form: FormSpec):
    return derive_petal(
        form, p.check_engineering_preconditions(PETAL).functional, variant_id="t",
        floor_thickness=p.FLOOR_THICKNESS_MM, fit_clearance=p.FIT_CLEARANCE_MM,
        max_overhang_deg=p.MAX_OVERHANG_ANGLE_DEG, max_diameter=p.OUTER_DIAMETER_MAX_MM,
        bed_size=p.PRINTER_BED_SIZE_MM,
    )


def test_petal_crown_rejects_infeasible_parameters():
    """REQ-029: an infeasible petal crown is refused, never adjusted."""
    assert _derive_petal(_petal_form()).petal_count == 5
    assert _derive_petal(_petal_form(petal_count=7.0)).petal_count == 7
    with pytest.raises(SpecificationError, match="wall_thickness"):
        _derive_petal(_petal_form(wall_thickness=3.0))
    with pytest.raises(SpecificationError, match="top_diameter too small"):
        _derive_petal(_petal_form(top_diameter=140.0))
    with pytest.raises(SpecificationError, match="overhang"):
        _derive_petal(_petal_form(crown_flare=12.0))
    with pytest.raises(SpecificationError, match="wide"):
        _derive_petal(_petal_form(base_diameter=176.0, top_diameter=196.0))
    with pytest.raises(SpecificationError, match="vein_depth"):
        _derive_petal(_petal_form(vein_depth=3.0))


# --- Rose (v5.4.0, REQ-030) --------------------------------------------------

ROSE = "rose"


def test_rose_petals_overlap_in_a_spiral(rose_result, built_result):
    """REQ-030: rose petals — in every row each petal's raised left edge lies
    on its neighbour's tucked right side (a step at every boundary, all in
    the same direction: spiral overlap), the boundaries lean, the petal is
    fuller towards its free edge, the tip rolls outwards and fine striations
    run across the petal; the insert, its seat and fit are unchanged."""
    b = rose_result.dimensions.bowl
    assert isinstance(b, RoseDimensions)
    f = rose_result.reservoir.features
    assert f.form == FORM_ROSE and f.petal_count == 5
    pitch = 2 * math.pi / b.petal_count
    k = 0
    z = b.row_tips_mm()[0] - 20.0  # well inside the bottom row
    shift = b.petal_lean * (z - b.row_tips_mm()[0]) / b.top_radius_mm
    eps = 2 * b.petal_edge_width_mm / b.top_radius_mm  # past the lip ramp
    for j in range(b.petal_count):
        edge = shift + j * pitch  # left edge of petal j (u = -1)
        left_of = float(b.relief(edge - 1e-4, z))   # neighbour's tucked side
        right_of = float(b.relief(edge + eps, z))   # petal j's raised edge
        assert right_of - left_of >= 0.8 * b.petal_edge_lip_mm
    # Boundaries lean (spiral) and the step faces upwards when printed:
    # going up at the boundary angle, the surface steps inwards, not out.
    assert b.petal_lean > 0
    th = shift + eps
    assert float(b.relief(th, z + 3.0)) < float(b.relief(th, z))
    # Fuller towards the free edge; tip flares out below the top edge.
    us = np.linspace(-1, 1, 2001)
    assert us[np.argmax(b.fullness(us))] < -0.1
    tip_th = np.array(shift + 0.5 * pitch + (k % 2) * 0.5 * pitch)
    z_top = float(b._top_of(k, b._u_at(k, tip_th, np.array(b.row_tips_mm()[0]))))
    assert float(b.relief(tip_th, z_top - 1.0)) > float(b.relief(tip_th, z_top - 12.0))
    # Striations: the relief across the petal middle ripples ~striation_count times.
    ths = shift + pitch * np.linspace(0.3, 0.7, 4000)
    rel = b.relief(ths, np.full(ths.shape, z))
    ripples = int(np.sum(np.diff(np.sign(np.diff(rel))) < 0))
    assert 0.3 * b.striation_count <= ripples <= b.striation_count
    # Solid: one valid solid up to the crown tips; insert unchanged and fits.
    part = rose_result.reservoir.part
    assert len(part.solids()) == 1 and part.is_valid
    assert pytest.approx(b.crown_top_mm, abs=0.05) == part.bounding_box().max.Z
    assert rose_result.dimensions.functional == built_result.dimensions.functional
    assert rose_result.insert.features == built_result.insert.features
    assert _rim_seat_check(rose_result).status == "passed"
    assert _insert_clearance_check(rose_result).status == "passed"
    assert _interference_check("reservoir", part, "insert", rose_result.insert.part,
                               rose_result).status == "passed"
    assert _floor_closed_check(rose_result).status == "passed"
    assert b.max_outer_slope_deg <= p.MAX_OVERHANG_ANGLE_DEG


def _rose_form(**over: float) -> FormSpec:
    base = dict(p.get_variant(ROSE).form.params)
    base.update(over)
    return FormSpec(type=FORM_ROSE, params=tuple(base.items()))


def test_rose_rejects_infeasible_parameters():
    """REQ-030: an infeasible rose is refused, never adjusted — reversed or
    no lean (lips would overhang), rows too close for the petal relief,
    striations deeper than the bulge, steep tip flare."""
    assert isinstance(_derive_petal(_rose_form()), RoseDimensions)
    with pytest.raises(SpecificationError, match="petal_lean"):
        _derive_petal(_rose_form(petal_lean=0.0))
    with pytest.raises(SpecificationError, match="petal_lean"):
        _derive_petal(_rose_form(petal_lean=-0.35))
    with pytest.raises(SpecificationError, match="petal_relief"):
        _derive_petal(_rose_form(petal_relief=3.0))
    with pytest.raises(SpecificationError, match="striation_depth"):
        _derive_petal(_rose_form(striation_depth=3.0))
    with pytest.raises(SpecificationError, match="overhang"):
        _derive_petal(_rose_form(tip_flare=6.0, tip_flare_length=3.0))


def test_rose_stl_is_the_exact_grid_mesh_and_watertight(rose_result, tmp_path):
    """REQ-030: the Rose STL is the grid's own mesh (two triangles per cell,
    re-attached after any bounding_box()), written in seconds, closed
    (every edge shared by exactly two triangles) and of the solid's volume."""
    import time

    from cad_project.exports import export_stl_file
    from cad_project.planter.model import ensure_exact_mesh
    from cad_project.stl_mesh import measure_mesh, read_stl

    part = print_oriented("reservoir", rose_result.reservoir.part)
    t0 = time.monotonic()
    ensure_exact_mesh(part)
    out = export_stl_file(part, tmp_path / "rose.stl")
    assert out.status == "passed" and time.monotonic() - t0 < 60
    tri = read_stl(tmp_path / "rose.stl")
    _, inv = np.unique(np.round(tri.reshape(-1, 3), 4), axis=0, return_inverse=True)
    idx = inv.reshape(-1, 3)
    edges = np.sort(np.concatenate([idx[:, [0, 1]], idx[:, [1, 2]], idx[:, [2, 0]]]), axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    assert np.all(counts == 2)
    b = rose_result.dimensions.bowl
    grid_cells = b.petal_count * 240 * 1  # columns of the petal grid (>= 2 triangles each per row)
    assert measure_mesh(tri).triangles > 2 * grid_cells * 200
    assert measure_mesh(tri).volume_mm3 == pytest.approx(part.volume, rel=0.01)
