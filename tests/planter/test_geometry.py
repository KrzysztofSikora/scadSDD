"""Geometry of the built default variant, measured on the solids."""

from __future__ import annotations

import pytest
from build123d import Align, Box, Cylinder, Pos

from cad_project.planter import parameters as p
from cad_project.planter.model import (
    INSERT,
    PART_NAMES,
    build_model,
    funnel_slot_layout,
    print_oriented,
)
from cad_project.planter.validation import (
    _radial_extent_mm,
    floor_underside_z,
    max_overhang_angle_deg,
    measured_funnel_slope_deg,
)

_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


def test_exactly_two_parts(built_result):
    assert tuple(built_result.parts()) == PART_NAMES
    assert len(PART_NAMES) == 2


def test_both_parts_are_single_valid_solids(built_result):
    for part in built_result.parts().values():
        assert len(part.solids()) == 1
        assert part.is_valid
        assert part.volume > 0


def test_outer_diameter_and_height(built_result):
    f = built_result.dimensions.functional
    assert 2 * _radial_extent_mm(built_result.reservoir.part) == pytest.approx(
        f.outer_diameter_mm, abs=p.tolerance_for("outer_diameter_tolerance")
    )
    top = built_result.insert.part.bounding_box().max.Z
    bottom = built_result.reservoir.part.bounding_box().min.Z
    assert top - bottom == pytest.approx(f.height_mm, abs=p.tolerance_for("height_tolerance"))


def test_parts_do_not_interfere(built_result):
    assert (built_result.reservoir.part & built_result.insert.part).volume < 1.0


def test_wick_columns_hang_above_reservoir_floor(built_result):
    gap = built_result.insert.part.bounding_box().min.Z - p.FLOOR_THICKNESS_MM
    assert gap == pytest.approx(p.WICK_COLUMN_FLOOR_GAP_MM, abs=1e-6)


def test_floor_is_integrated_into_the_insert(built_result):
    """A vertical probe through the funnel area (away from slots and tube) hits
    insert material — the funnel is part of the insert, not a separate plate."""
    f = built_result.dimensions.functional
    probe = Pos(0, -50, f.z_cup_bottom_mm) * Cylinder(0.5, 25, align=_BOTTOM)
    assert (built_result.insert.part & probe).volume > 0


def test_single_wick_column(built_result):
    fi = built_result.insert.features
    assert fi.wick_column_count == 1
    assert fi.wick_column_outer_diameter_mm == pytest.approx(p.WICK_COLUMN_DIAMETER_MAX_MM)


def test_wick_column_height(built_result):
    """REQ-019: the column runs 10 mm from its bottom to the funnel valleys."""
    import math

    f = built_result.dimensions.functional
    a = math.pi / p.FLOOR_SLOT_COUNT  # between two funnel slots
    r = f.wick_column_radius_mm + 0.5
    valley = floor_underside_z(built_result.insert.part, r * math.cos(a), r * math.sin(a),
                               f.z_cup_bottom_mm - 3, f.height_mm)
    bottom = built_result.insert.part.bounding_box().min.Z
    assert valley is not None
    assert valley - bottom == pytest.approx(p.WICK_COLUMN_HEIGHT_MM, abs=0.2)


def test_wick_column_bottom_retains_soil(built_result):
    """REQ-020: the column has a bottom plate; between the narrow slots it is
    solid, and a probe wider than a slot cannot pass anywhere on a slot line."""
    from cad_project.planter.model import wick_bottom_slot_offsets
    from cad_project.planter.validation import wick_bottom_open_fraction

    f = built_result.dimensions.functional
    fi = built_result.insert.features
    assert fi.wick_bottom_slot_count == len(wick_bottom_slot_offsets(f)) >= 1
    assert 0.0 < wick_bottom_open_fraction(built_result) < 0.6
    # Solid bar half-way between two slots.
    bar_y = p.WICK_BOTTOM_SLOT_PITCH_MM / 2
    bar = Pos(0, bar_y, f.z_column_bottom_mm) * Cylinder(0.3, p.WICK_BOTTOM_THICKNESS_MM,
                                                        align=_BOTTOM)
    assert (built_result.insert.part & bar).volume > 0
    # A slot is open...
    slot = Pos(0, 0, f.z_column_bottom_mm - 0.5) * Cylinder(
        p.WICK_BOTTOM_SLOT_WIDTH_MM / 2 - 0.1, p.WICK_BOTTOM_THICKNESS_MM + 1, align=_BOTTOM)
    hit = built_result.insert.part & slot
    assert hit is None or hit.volume < 1e-6
    # ...but a grain wider than the slot is blocked.
    grain = Pos(0, 0, f.z_column_bottom_mm - 0.5) * Cylinder(
        p.WICK_BOTTOM_SLOT_WIDTH_MM / 2 + 0.3, p.WICK_BOTTOM_THICKNESS_MM + 1, align=_BOTTOM)
    assert (built_result.insert.part & grain).volume > 0


def test_soil_side_of_the_funnel_is_smooth(built_result):
    """REQ-018: on the soil side the funnel is a smooth cone — the top surface
    has the same height at two angles for the same radius."""
    import math

    f = built_result.dimensions.functional
    soil = built_result.insert.soil_space
    r = (f.wick_column_radius_mm + f.insert_inner_radius_mm) / 2 + 6
    heights = []
    for a in (math.pi / p.FLOOR_SLOT_COUNT, 3 * math.pi / p.FLOOR_SLOT_COUNT + 0.2):
        z = floor_underside_z(soil, r * math.cos(a), r * math.sin(a), f.z_column_bottom_mm,
                              f.height_mm)
        assert z is not None
        heights.append(z)
    assert heights[0] == pytest.approx(heights[1], abs=0.01)
    expected = f.z_funnel_top_at_column_mm + math.tan(
        math.radians(f.funnel_top_slope_deg)) * (r - f.wick_column_radius_mm)
    assert heights[0] == pytest.approx(expected, abs=0.05)


def test_funnel_is_smooth_on_both_sides(built_result):
    """REQ-021: the funnel is a smooth cone on both sides — underside and soil
    side have the same height at any angle for a given radius, and the
    measured slope matches the spec."""
    import math

    f = built_result.dimensions.functional
    assert measured_funnel_slope_deg(built_result) == pytest.approx(
        p.FUNNEL_RADIAL_SLOPE_DEG, abs=p.tolerance_for("funnel_radial_slope_deg")
    )
    r = (f.wick_column_radius_mm + f.insert_inner_radius_mm) / 2 + 6
    under, top = [], []
    for k in range(5):
        a = math.pi / p.FLOOR_SLOT_COUNT + k * 2 * math.pi / 5 + 0.3
        x, y = r * math.cos(a), r * math.sin(a)
        under.append(floor_underside_z(built_result.insert.part, x, y, f.z_column_bottom_mm,
                                       f.height_mm))
        top.append(floor_underside_z(built_result.insert.soil_space, x, y, f.z_column_bottom_mm,
                                     f.height_mm))
    assert None not in under and None not in top
    assert max(under) - min(under) < 0.02
    assert max(top) - min(top) < 0.02
    assert top[0] - under[0] == pytest.approx(f.floor_vertical_thickness_mm, abs=0.02)


def test_reservoir_prints_without_supports(built_result):
    oriented = print_oriented("reservoir", built_result.reservoir.part)
    assert abs(oriented.bounding_box().min.Z) < 1e-9
    angle, _z = max_overhang_angle_deg(oriented)
    assert angle <= p.MAX_OVERHANG_ANGLE_DEG + 0.5


def test_insert_needs_supports_only_under_the_funnel(built_result):
    """REQ-005/REQ-021: the smooth funnel underside is the only overhang."""
    from cad_project.planter.validation import _insert_supports_check

    check = _insert_supports_check(built_result)
    assert check.status == "passed", check.actual
    assert check.actual["funnel_underside_area_mm2"] > 0


def test_insert_stands_on_its_wick_column(built_result):
    oriented = print_oriented(INSERT, built_result.insert.part)
    bed_faces = [fc for fc in oriented.faces() if fc.bounding_box().max.Z < 1e-6]
    assert len(bed_faces) == 1


def test_overhang_scan_detects_a_horizontal_ceiling():
    stem = Cylinder(5, 10, align=_BOTTOM)
    cap = Pos(0, 0, 10) * Box(30, 30, 2, align=_BOTTOM)
    angle, z = max_overhang_angle_deg(stem + cap)
    assert angle == pytest.approx(90.0)
    assert z == pytest.approx(10.0)


def test_fill_tube_opens_into_the_reservoir(built_result):
    fi = built_result.insert.features
    probe = Pos(fi.fill_tube_center_radius_mm, 0, 0) * Cylinder(
        fi.fill_tube_inner_diameter_mm / 2 - 0.1, 200, align=_BOTTOM
    )
    hit = built_result.insert.part & probe
    assert hit is None or hit.volume == pytest.approx(0.0, abs=1e-6)


def test_column_bore_is_open_from_the_bottom_plate_up(built_result):
    """The wick bore is free from its bottom plate up into the funnel (soil path)."""
    f = built_result.dimensions.functional
    r = f.wick_column_radius_mm - p.WALL_THICKNESS_MM - 0.2
    z0 = f.z_column_bottom_mm + p.WICK_BOTTOM_THICKNESS_MM + 0.01
    for x, y in f.wick_column_centers_mm:
        probe = Pos(x, y, z0) * Cylinder(
            r, f.z_cup_bottom_mm - z0 + 2, align=_BOTTOM
        )
        hit = built_result.insert.part & probe
        assert hit is None or hit.volume < 1e-6, (x, y)


def test_grip_notches_lower_the_rim(built_result):
    f = built_result.dimensions.functional
    r_mid = (f.insert_inner_radius_mm + f.seat_radius_mm) / 2
    probe = Pos(0, r_mid, f.height_mm - p.GRIP_NOTCH_DEPTH_MM + 0.2) * Box(1, 1, 0.1, align=_BOTTOM)
    hit = built_result.insert.part & probe
    assert hit is None or hit.volume == pytest.approx(0.0, abs=1e-9)


def test_label_is_embossed_on_reservoir_floor(built_result):
    fr = built_result.reservoir.features
    assert fr.label_text == f"medium v{p.SPEC_VERSION}"
    above_floor = Pos(0, 0, p.FLOOR_THICKNESS_MM) * Cylinder(
        40, p.LABEL_EMBOSS_HEIGHT_MM, align=_BOTTOM
    )
    assert (built_result.reservoir.part & above_floor).volume > 0


def test_funnel_slots(built_result):
    fi = built_result.insert.features
    slots = funnel_slot_layout(built_result.dimensions.functional)
    assert fi.funnel_slot_count == len(slots)
    assert fi.funnel_slot_count >= p.FLOOR_SLOT_COUNT / 2


def test_funnel_slots_are_open(built_result):
    """A probe inside one slot (valley at 180 deg) finds no material."""
    f = built_result.dimensions.functional
    r = f.wick_column_radius_mm + p.FLOOR_SLOT_INNER_OFFSET_MM + p.FLOOR_SLOT_LENGTH_MM / 2
    probe = Pos(-r, 0, f.z_column_bottom_mm) * Cylinder(0.4, 40, align=_BOTTOM)
    hit = built_result.insert.part & probe
    assert hit is None or hit.volume < 1e-6


def test_volumes_are_plausible(built_result):
    # REQ-019: 10 mm wick -> shallow reservoir (~150 ml for medium).
    assert 100 < built_result.water_capacity_ml < 250
    # Much more soil than v1's steep funnel (~997 ml), close to v2's flat plate (~1340 ml).
    assert built_result.soil_volume_ml > 1250


def test_rebuild_is_deterministic(built_result):
    second = build_model()
    assert second.reservoir.features == built_result.reservoir.features
    assert second.insert.features == built_result.insert.features
    for name, part in built_result.parts().items():
        assert second.parts()[name].volume == pytest.approx(part.volume, abs=1e-6)
