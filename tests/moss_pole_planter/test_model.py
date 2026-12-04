"""Moss-pole planter geometry, measured on the built solids."""

from __future__ import annotations

import pytest
from build123d import Align, Cylinder, Pos

from cad_project.moss_pole_planter import parameters as p
from cad_project.moss_pole_planter.model import lid_print_oriented
from cad_project.parameters import SpecificationError

_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


def test_all_validation_checks_pass(checks):
    failed = [(c.id, c.actual, c.message) for c in checks.values() if c.status != "passed"]
    assert failed == []


def test_system_has_all_parts(built):
    """REQ-002: pole (segments + reservoir + lid) and pot (+ saucer)."""
    names = [pl.name for pl in built.placements]
    n = p.value("segment_count")
    assert names == ["saucer", "pot", *[f"segment-{i + 1}" for i in range(int(n))], "reservoir", "lid"]
    zs = [pl.z_mm for pl in built.placements]
    assert zs == sorted(zs)


def _spigot_outer_diameter(part, z_lo: float, z_hi: float) -> float:
    band = part & (Pos(0, 0, z_lo) * Cylinder(100, z_hi - z_lo, align=_BOTTOM))
    bb = band.bounding_box()
    return max(bb.size.X, bb.size.Y)


def test_one_thread_everywhere(built, checks):
    """REQ-009: the same external thread on segment, reservoir and lid; the
    same internal thread in segment, reservoir and pot socket."""
    t = built.dimensions.thread
    z_lo, z_hi = t.pitch_mm, t.engagement_mm - t.pitch_mm  # full-depth turns, away from the fades
    for name in ("segment", "reservoir", "lid"):
        bp = getattr(built, name)
        assert bp.features.male_thread
        assert _spigot_outer_diameter(bp.part, z_lo, z_hi) == pytest.approx(2 * t.male_apex_r_mm, abs=0.05)
    for name in ("segment", "reservoir", "pot"):
        assert getattr(built, name).features.female_thread
    assert not built.lid.features.female_thread
    # the same male part screws into each kind of socket without collision
    assert checks["pot_socket_thread_fits"].status == "passed"
    assert checks["assembly_no_interference"].status == "passed"


def test_lid_prints_flat_side_down(built):
    lid = lid_print_oriented(built.lid.part)
    bb = lid.bounding_box()
    assert abs(bb.min.Z) < 1e-6
    disc = lid & Cylinder(100, 0.5, align=_BOTTOM)
    assert max(disc.bounding_box().size.X, disc.bounding_box().size.Y) == pytest.approx(
        p.value("pole_outer_diameter"), abs=0.01)


def test_segment_windows_are_declared(built):
    d = built.dimensions
    assert built.segment.features.window_count == d.window_rows * d.windows_per_row
    assert built.reservoir.features.window_count == 0  # the reservoir must hold water


def _derive_with(**overrides: float):
    saved = {k: dict(p.PARAMETERS[k]) for k in overrides}
    try:
        for k, v in overrides.items():
            p.PARAMETERS[k]["value"] = v
        return p.derive_dimensions()
    finally:
        for k, v in saved.items():
            p.PARAMETERS[k].clear()
            p.PARAMETERS[k].update(v)


@pytest.mark.parametrize("overrides, fragment", [
    ({"thread_flank_angle_deg": 40.0}, "overhang"),
    ({"thread_pitch": 3.0}, "does not fit in the pitch"),
    ({"segment_length": 240.0}, "max_part_size"),
    ({"pot_bottom_diameter": 210.0}, "overhang"),
    ({"drain_hole_radius": 30.0}, "socket"),
    ({"saucer_outer_diameter": 175.0}, "Saucer"),
    ({"windows_per_row": 16}, "Web between windows"),
    ({"reservoir_length": 40.0}, "Reservoir too short"),
])
def test_infeasible_specs_are_refused(overrides, fragment):
    with pytest.raises(SpecificationError, match=fragment):
        _derive_with(**overrides)
