"""pipe-rosette-001: geometry, snap and refusal rules (REQ-002..REQ-005)."""

from __future__ import annotations

import pytest
from build123d import Pos

from cad_project.parameters import SpecificationError
from cad_project.pipe_rosette import parameters as p


def test_all_checks_pass(checks):
    failed = {k: c.message for k, c in checks.items() if c.status != "passed"}
    assert not failed


def test_six_combinations_are_built(built):
    """REQ-002 / REQ-003: round + hex outline, each with flat / chamfer / rounded profile."""
    assert set(built) == {f"{o}-{pr}" for o in ("round", "hex") for pr in ("flat", "chamfer", "rounded")}


def test_hex_outline_across_flats_and_corners(built):
    r = built["hex-chamfer"]
    bb = (r.half + r.other_half).bounding_box()
    assert pytest.approx(p.value("rosette_diameter"), abs=1e-3) == bb.size.Y
    assert pytest.approx(p.value("rosette_diameter") * 2 / 3 ** 0.5, abs=1e-3) == bb.size.X


def test_snap_catches_only_beyond_axial_play(built):
    """REQ-005: the barb collides with the shoulder once the seam opens beyond the play."""
    r = built["round-flat"]
    s = r.dimensions.snap
    for dy, collides in ((s.axial_play_mm - 0.05, False), (s.axial_play_mm + 0.05, True)):
        inter = r.half & (Pos(0, -dy, 0) * r.other_half)
        vol = sum(x.volume for x in inter.solids()) if inter else 0.0
        assert (vol > 1e-4) is collides, dy


def test_snap_strain_within_limit():
    s = p.derive_dimensions().snap
    assert s.strain == pytest.approx(1.5 * s.beam_t_mm * s.deflection_mm / (s.beam_len_mm - s.barb_len_mm) ** 2)
    assert s.strain <= p.value("max_snap_strain")


@pytest.mark.parametrize("overrides, fragment", [
    ({"profile": "flat", "thickness": 6.0}, "too thin for the snap"),
    ({"pipe_diameter": 40.0}, "Snap window does not fit"),
    ({"rosette_diameter": 24.0}, "too small for the pipe hole"),
    ({"edge_thickness": 12.0}, "edge_thickness must be"),
    ({"outline": "oval"}, "outline"),
    ({"profile": "wavy"}, "profile"),
])
def test_infeasible_settings_are_refused(overrides, fragment):
    with pytest.raises(SpecificationError, match=fragment):
        p.derive_dimensions(**overrides)


def test_locked_parameters_cannot_be_overridden():
    with pytest.raises(SpecificationError, match="Only look/size"):
        p.derive_dimensions(snap_clearance=0.0)
