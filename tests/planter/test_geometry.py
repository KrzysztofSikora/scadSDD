"""Geometry of the built default variant, measured on the solids."""

from __future__ import annotations

import pytest
from build123d import Align, Box, Cylinder, Pos

from cad_project.planter import parameters as p
from cad_project.planter.model import (
    INSERT,
    PART_NAMES,
    build_model,
    cup_slot_layout,
    print_oriented,
)
from cad_project.planter.validation import _radial_extent_mm, max_overhang_angle_deg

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


def test_floor_is_integrated_and_closed_except_columns_and_slots(built_result):
    """A horizontal probe just above the cup bottoms, inside the insert, between
    two columns hits insert material (the cup floor) — the floor is part of
    the insert, not a separate plate."""
    f = built_result.dimensions.functional
    (x0, y0), (x1, y1) = f.wick_column_centers_mm[0], f.wick_column_centers_mm[1]
    mid = Pos((x0 + x1) / 2, (y0 + y1) / 2, f.z_cup_bottom_mm) * Cylinder(0.5, 20, align=_BOTTOM)
    assert (built_result.insert.part & mid).volume > 0


def test_both_parts_print_without_supports(built_result):
    for name, part in built_result.parts().items():
        oriented = print_oriented(name, part)
        bed_z = oriented.bounding_box().min.Z
        assert abs(bed_z) < 1e-9
        angle, _z = max_overhang_angle_deg(oriented)
        assert angle <= p.MAX_OVERHANG_ANGLE_DEG + 0.5, name


def test_insert_stands_on_its_wick_columns(built_result):
    oriented = print_oriented(INSERT, built_result.insert.part)
    f = built_result.dimensions.functional
    bed_faces = [fc for fc in oriented.faces() if fc.bounding_box().max.Z < 1e-6]
    assert len(bed_faces) == len(f.wick_column_centers_mm)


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


def test_column_bores_open_to_soil_and_water(built_result):
    """Each column bore is free from the bottom up into the cup (soil path)."""
    f = built_result.dimensions.functional
    r = f.wick_column_radius_mm - p.WALL_THICKNESS_MM - 0.2
    for x, y in f.wick_column_centers_mm:
        probe = Pos(x, y, f.z_column_bottom_mm - 1) * Cylinder(
            r, f.z_cup_bottom_mm - f.z_column_bottom_mm + 2, align=_BOTTOM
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


def test_cup_slots(built_result):
    fi = built_result.insert.features
    assert fi.cup_slot_count == len(cup_slot_layout(built_result.dimensions.functional))
    assert fi.cup_slot_count >= fi.wick_column_count


def test_volumes_are_plausible(built_result):
    assert 200 < built_result.water_capacity_ml < 400
    # Much more soil than v1's single funnel (~997 ml), close to v2's flat plate (~1340 ml).
    assert built_result.soil_volume_ml > 1250


def test_rebuild_is_deterministic(built_result):
    second = build_model()
    assert second.reservoir.features == built_result.reservoir.features
    assert second.insert.features == built_result.insert.features
    for name, part in built_result.parts().items():
        assert second.parts()[name].volume == pytest.approx(part.volume, abs=1e-6)
