"""Derived dimensions and variant preconditions (no geometry build needed)."""

from __future__ import annotations

import dataclasses

import pytest

from cad_project.parameters import SpecificationError
from cad_project.planter import parameters as p
from cad_project.planter.parameters import TextureSpec, Variant, derive_dimensions


def _variant(d=140.0, h=130.0, texture=None) -> Variant:
    return Variant(
        id="t", description="test", outer_diameter_mm=d, height_mm=h,
        texture=texture or TextureSpec(type="smooth"),
    )


def test_medium_functional_dimensions_match_spec():
    f = p.check_engineering_preconditions("medium").functional
    assert f.reservoir_height_mm == pytest.approx(127.0)
    assert f.wall_outer_radius_mm == pytest.approx(68.5)
    assert f.reservoir_inner_radius_mm == pytest.approx(66.5)
    assert f.insert_outer_radius_mm * 2 == pytest.approx(132.0)
    assert f.insert_inner_radius_mm * 2 == pytest.approx(128.0)
    assert f.z_column_bottom_mm == pytest.approx(4.0)
    assert f.wick_column_centers_mm == ((0.0, 0.0),)
    assert f.wick_column_radius_mm == pytest.approx(25.0)
    assert f.funnel_slope_deg == pytest.approx(15.0)
    assert f.funnel_top_slope_deg == pytest.approx(f.funnel_slope_deg)
    assert f.z_cup_bottom_mm == pytest.approx(14.0)
    # tan(15 deg) * (R_ins 66.0 - R_col 25.0)
    assert f.floor_outer_rise_mm == pytest.approx(10.986, abs=0.005)
    assert f.soil_depth_mm == pytest.approx(103.48, abs=0.01)


def test_functional_geometry_is_identical_for_every_pattern():
    """Swapping the pattern must not change anything the insert depends on."""
    functional = {p.check_engineering_preconditions(v).functional for v in p.variant_ids()}
    assert len(functional) == 1
    textures = {p.get_variant(v).texture.type for v in p.variant_ids()}
    assert any(p.get_variant(v).form.type == "organic_bowl" for v in p.variant_ids())
    assert {"spiral_ribs", "waves", "diamonds"} <= textures


def test_pattern_depth_never_exceeds_the_decor_zone():
    for v in p.variant_ids():
        dec = p.check_engineering_preconditions(v).decor
        assert dec.texture.depth_mm <= p.DECOR_ZONE_DEPTH_MM
        assert dec.relief_base_radius_mm >= dec.zone_inner_radius_mm


def test_single_wick_column_fits_and_clears_the_tube():
    f = p.check_engineering_preconditions().functional
    assert len(f.wick_column_centers_mm) == 1
    assert f.wick_column_radius_mm < f.insert_inner_radius_mm - p.WALL_THICKNESS_MM
    assert f.fill_tube_center_radius_mm - f.fill_tube_outer_radius_mm > (
        f.wick_column_radius_mm + p.WICK_COLUMN_WALL_MARGIN_MM
    )


def test_floor_is_much_lower_than_a_plain_45_degree_funnel():
    """A smooth 45 deg funnel to the same column would rise r_ins - r_col."""
    f = p.check_engineering_preconditions().functional
    plain = f.insert_outer_radius_mm - f.wick_column_radius_mm
    assert f.floor_outer_rise_mm < plain / 2


def test_wick_column_scales_down_for_small_pots():
    """REQ-017: the wick shrinks with the pot so the whole 80-200 mm range works;
    Ø = min(max, D - 44) for this system's wall/clearance/tube values."""
    small = derive_dimensions(_variant(d=80.0, h=100.0)).functional
    assert 2 * small.wick_column_radius_mm == pytest.approx(36.0)
    assert small.soil_depth_mm >= p.MIN_SOIL_DEPTH_MM
    big = derive_dimensions(_variant(d=200.0, h=130.0)).functional
    assert 2 * big.wick_column_radius_mm == pytest.approx(p.WICK_COLUMN_DIAMETER_MAX_MM)
    for d in (80.0, 94.0, 140.0, 200.0):
        f = derive_dimensions(_variant(d=d, h=120.0)).functional
        assert len(f.wick_column_centers_mm) == 1
        assert f.fill_tube_center_radius_mm - f.fill_tube_outer_radius_mm >= (
            f.wick_column_radius_mm + p.WICK_COLUMN_WALL_MARGIN_MM - 1e-9
        )


@pytest.mark.parametrize(
    ("variant", "match"),
    [
        (_variant(d=70.0), "outside the allowed range"),
        (_variant(d=210.0), "outside the allowed range"),
        (_variant(h=60.0), "outside the allowed range"),
        (_variant(texture=TextureSpec("spiral_ribs", 2.0, 24, 60.0)), "decor_zone_depth"),
        (_variant(texture=TextureSpec("waves", 1.0, 2, 0.0)), "count >= 3"),
        (_variant(texture=TextureSpec("spiral_ribs", 1.4, 120, 10.0)), "rib radius"),
        (_variant(texture=TextureSpec("spiral_ribs", 1.2, 24, 180.0)), "helix angle"),
        (_variant(texture=TextureSpec("diamonds", 1.0, 16, 0.0)), "non-zero twist"),
    ],
)
def test_infeasible_variants_are_refused(variant, match):
    with pytest.raises(SpecificationError, match=match):
        derive_dimensions(variant)


def test_too_shallow_soil_is_refused_with_minimum_height(monkeypatch):
    monkeypatch.setattr(p, "MIN_SOIL_DEPTH_MM", 120.0)
    with pytest.raises(SpecificationError, match=r"at least \d+\.\d mm"):
        derive_dimensions(_variant(h=130.0))


def test_derive_dimensions_is_pure():
    v = p.get_variant()
    assert derive_dimensions(v) == derive_dimensions(dataclasses.replace(v))
