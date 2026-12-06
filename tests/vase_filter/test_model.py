"""vase-shrimp-filter-001: stack, fit to the vase, airlift path, openings and refusal rules (REQ-001..REQ-006)."""

from __future__ import annotations

import math

import pytest

from cad_project.parameters import SpecificationError
from cad_project.vase_filter import parameters as p
from cad_project.vase_filter.model import print_orientation


def test_all_checks_pass(checks):
    failed = {k: c.message for k, c in checks.items() if c.status != "passed"}
    assert not failed


def test_profile_hugs_the_glass(built):
    """REQ-002 / REQ-005: back arc concentric with the Ø153 glass at back_gap, 60 × 30 lens."""
    d = built.dimensions
    assert d.vase_inner_r_mm == pytest.approx(76.5)
    assert d.profile.back_r_mm == pytest.approx(76.5 - p.value("back_gap"))
    bb = built.profiles.outer.bounding_box()
    assert pytest.approx(d.profile.back_r_mm, abs=1e-6) == bb.max.X
    assert pytest.approx(p.value("body_depth"), abs=1e-6) == bb.size.X
    assert p.value("body_width") > bb.size.Y          # rounded corners lie inside the sharp lens


def test_stack_heights(built):
    """REQ-005: foot + module_count modules + head; the water level sits in the outlet window."""
    st = built.dimensions.stack
    n = int(p.value("module_count"))
    assert len(built.assembly()) == n + 2
    assert st.top_z_mm == pytest.approx(p.value("foot_height") + n * p.value("module_height") + p.value("head_height"))
    lo, hi = st.water_range_mm
    assert lo < p.value("water_level") < hi


def test_parts_fit_the_bed(built):
    """REQ-003: every part fits max_part_size; the module is printed module_count times."""
    for part in print_orientation(built).values():
        bb = part.bounding_box()
        assert max(bb.size.X, bb.size.Y, bb.size.Z) <= p.value("max_part_size")
        assert pytest.approx(0.0, abs=1e-6) == bb.min.Z


def test_slots_symmetric_and_clear_of_riser(built):
    """REQ-004 / REQ-006: slot field symmetric around the front axis, none on the riser bridge."""
    a = built.slot_angles_deg
    assert len(a) == built.dimensions.slots.per_module >= 8
    assert sorted(180.0 - x for x in a) == pytest.approx(sorted(x - 180.0 for x in a))
    rho = built.dimensions.profile.front_r_mm
    min_off = min(abs(math.radians(x - 180.0)) for x in a) * rho
    assert min_off > built.dimensions.riser.outer_r_mm


def test_riser_flow_area():
    r = p.derive_dimensions().riser
    assert r.flow_area_mm2 == pytest.approx(math.pi * (r.bore_r_mm ** 2 - (r.airline_d_mm / 2) ** 2))
    assert r.flow_area_mm2 >= p.value("min_riser_flow_area")


@pytest.mark.parametrize("overrides, fragment", [
    ({"back_gap": 0.3}, "touches the glass"),
    ({"seat_flat": 2.4}, "Seat does not fit"),
    ({"corner_radius": 2.0}, "Corner radius"),
    ({"body_depth": 18.0}, "Riser does not fit"),
    ({"riser_bore": 10.0}, "Riser too narrow"),
    ({"module_count": 3}, "Column too tall"),
    ({"foot_height": 40.0}, "Slots would be buried"),
    ({"water_level": 280.0}, "does not fit the head"),
    ({"slot_pitch": 2.0}, "Slots too dense"),
    ({"slot_field_half_angle_deg": 75.0}, "reaches the corners"),
    ({"intake_count": 4}, "Intakes"),
    ({"max_footprint_share": 0.06}, "too bulky"),
])
def test_infeasible_settings_are_refused(overrides, fragment):
    with pytest.raises(SpecificationError, match=fragment):
        p.derive_dimensions(**overrides)


def test_unknown_parameter_is_refused():
    with pytest.raises(SpecificationError, match="Unknown parameter"):
        p.derive_dimensions(filter_colour=1.0)
