"""Derived dimensions and variant preconditions (no geometry build needed)."""

from __future__ import annotations

import dataclasses
import math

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
    assert f.z_cup_bottom_mm == pytest.approx(24.0)
    assert len(f.wick_column_centers_mm) == 19
    assert f.floor_outer_rise_mm == pytest.approx(13.0, abs=0.1)
    assert f.soil_depth_mm == pytest.approx(90.2, abs=0.1)


def test_functional_geometry_is_identical_for_every_pattern():
    """Swapping the pattern must not change anything the insert depends on."""
    functional = {p.check_engineering_preconditions(v).functional for v in p.variant_ids()}
    assert len(functional) == 1
    textures = {p.get_variant(v).texture.type for v in p.variant_ids()}
    assert {"spiral_ribs", "waves", "diamonds"} <= textures


def test_pattern_depth_never_exceeds_the_decor_zone():
    for v in p.variant_ids():
        dec = p.check_engineering_preconditions(v).decor
        assert dec.texture.depth_mm <= p.DECOR_ZONE_DEPTH_MM
        assert dec.relief_base_radius_mm >= dec.zone_inner_radius_mm


def test_wick_columns_fit_inside_the_insert_and_clear_the_tube():
    f = p.check_engineering_preconditions().functional
    r_c = f.wick_column_radius_mm
    for x, y in f.wick_column_centers_mm:
        assert math.hypot(x, y) + r_c <= f.insert_inner_radius_mm - p.WICK_COLUMN_WALL_MARGIN_MM + 1e-6
        assert math.hypot(x - f.fill_tube_center_radius_mm, y) >= (
            r_c + f.fill_tube_outer_radius_mm + p.WICK_COLUMN_WALL_MARGIN_MM - 1e-6
        )


def test_floor_is_much_lower_than_a_single_funnel():
    """v1's single 45 deg funnel rose ~50 mm; the multi-cup floor must stay low."""
    f = p.check_engineering_preconditions().functional
    single_funnel_rise = f.insert_outer_radius_mm - 16.575
    assert f.floor_outer_rise_mm < single_funnel_rise / 3


def test_small_smooth_variant_is_feasible():
    f = derive_dimensions(_variant(d=80.0, h=100.0)).functional
    assert len(f.wick_column_centers_mm) >= 1
    assert f.soil_depth_mm >= p.MIN_SOIL_DEPTH_MM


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
