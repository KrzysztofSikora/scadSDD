"""Reservoir forms — the Organic Bowl variant (v5.1.0, REQ-022..REQ-026).

One session-scoped bowl build (~1 min, lofted spiral skin); the insert is
shared with the default variant because its geometry does not depend on
the reservoir form.
"""

from __future__ import annotations

import json
import math

import pytest
from build123d import Align, Cylinder, Pos, import_step

from cad_project.parameters import SpecificationError
from cad_project.planter import parameters as p
from cad_project.planter.forms import FORM_ORGANIC_BOWL, FormSpec, derive_bowl
from cad_project.planter.model import build_model, print_oriented
from cad_project.planter.validation import (
    _floor_closed_check,
    _insert_clearance_check,
    _radial_extent_mm,
    _rim_seat_check,
    max_overhang_angle_deg,
)

BOWL = "organic-bowl"
_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


@pytest.fixture(scope="session")
def bowl_result():
    return build_model(BOWL)


def test_bowl_shape_matches_the_design(bowl_result):
    """Wide rounded belly, narrower base and opening, flat base, smooth rim,
    spiral grooves (REQ-022) — measured on the profile and the solid."""
    b = bowl_result.dimensions.bowl
    assert b is not None
    assert b.belly_radius_mm > b.base_radius_mm and b.belly_radius_mm > b.rim_radius_mm
    assert 2 * _radial_extent_mm(bowl_result.reservoir.part) == pytest.approx(
        2 * b.belly_radius_mm, abs=p.tolerance_for("outer_diameter_tolerance")
    )
    # Smooth transitions: vertical tangents at the belly and into the rim band.
    for z in (b.belly_height_mm, b.rim_band_start_mm):
        assert abs(b.outer_slope(z)) < 1e-9
    # Grooves only on the body: none at the base and in the rim band.
    assert b.groove_window(0.0) == 0.0
    assert b.groove_window(b.rim_band_start_mm) == 0.0
    assert b.groove_window(b.belly_height_mm) == pytest.approx(1.0)
    f = bowl_result.reservoir.features
    assert f.form == FORM_ORGANIC_BOWL and f.groove_count == b.groove_count


def test_bowl_is_a_ball_on_a_wide_flat_base(bowl_result, built_result):
    """REQ-027: ball-like section like the reference photo — convex from the
    base up to the small rim fillet (no waist/neck), the lower body is one
    spherical arc whose flat base is a chord (no visible foot), and the base
    is at least as wide as the cylinder pot's, so it tips no easier."""
    b = bowl_result.dimensions.bowl
    r_lo, _r_up, z_t, _c = b._arcs()
    zs = [i * 0.5 for i in range(int(z_t * 2))]
    slopes = [b.outer_slope(z) for z in zs]
    assert all(s2 <= s1 + 1e-9 for s1, s2 in zip(slopes, slopes[1:], strict=False))  # convex
    assert b.rim_band_start_mm - z_t < b.rim_fillet_radius_mm  # concave part only at the rim
    for z in (0.0, b.belly_height_mm / 2):  # lower body on one sphere centred at the belly
        assert math.hypot(b.outer_radius(z) - (b.belly_radius_mm - r_lo),
                          z - b.belly_height_mm) == pytest.approx(r_lo)
    assert b.outer_slope(0.0) > 0  # leaves the table on the curve: no vertical foot band
    assert 2 * b.base_radius_mm >= built_result.dimensions.functional.outer_diameter_mm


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
        _derive(_bowl_form(base_diameter=100.0, belly_diameter=140.0,
                           belly_height=60.0))  # hits the insert


def test_existing_variants_are_unchanged(built_result):
    """REQ-026: the new form did not change the existing medium variant —
    same reservoir as the released v5.0.0, except the embossed release label
    on the floor, whose text carries the spec version ("v5.0.0" → "v5.1.0")."""
    release = p.REPO_ROOT / "output/planter/releases/v5.0.0/medium"
    released_model = json.loads(
        (release / "reports/validation-report.json").read_text(encoding="utf-8")
    )["parts"]["reservoir"]["model"]
    part = built_result.reservoir.part
    assert built_result.dimensions.variant.form.type == "cylinder"
    assert built_result.reservoir.features.label_text == "medium v5.1.0"
    bb = part.bounding_box()
    for axis, size in zip("xyz", (bb.size.X, bb.size.Y, bb.size.Z), strict=True):
        assert size == pytest.approx(released_model["bounding_box_mm"][axis], abs=1e-3)
    # Geometric diff against the released STEP: whatever differs must lie in
    # the label's layer on the floor (z ∈ [floor, floor + emboss]).
    released = import_step(release / "step/reservoir.step")
    diff = [s for s in ((part - released), (released - part)) if s is not None]
    changed = [solid for shape in diff for solid in shape.solids() if solid.volume > 1e-6]
    assert changed, "label text changed, so some geometry must differ"
    for solid in changed:
        sbb = solid.bounding_box()
        assert sbb.min.Z >= p.FLOOR_THICKNESS_MM - 1e-3
        assert sbb.max.Z <= p.FLOOR_THICKNESS_MM + p.LABEL_EMBOSS_HEIGHT_MM + 1e-3
    assert sum(s.volume for s in changed) < 50.0  # a few glyphs, not a wall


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
