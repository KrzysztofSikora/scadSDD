"""vase-aquarium-lid-001: base + GU10 hood on a bayonet (REQ-001..REQ-005)."""

from __future__ import annotations

import pytest

from cad_project.aquarium_lid import parameters as p
from cad_project.aquarium_lid.model import hood_at
from cad_project.parameters import SpecificationError


def _vol(shape):
    return sum(s.volume for s in shape.solids()) if shape else 0.0


def test_all_checks_pass(checks):
    failed = {k: c.message for k, c in checks.items() if c.status != "passed"}
    assert not failed


def test_vase_dimensions_as_vase_lid():
    """REQ-002: the same vase as vase-lid-001."""
    b = p.derive_dimensions().base
    assert (2 * b.R_mm, 2 * b.vase_inner_r_mm, 2 * b.opening_r_mm) == pytest.approx((161.0, 153.0, 131.0))


def test_bayonet_holds_only_when_turned(built):
    """REQ-003: locked → lifting collides beyond the play; at the entry angle the hood lifts off."""
    k = built.dimensions.bayonet
    assert _vol(built.base & hood_at(built.hood, 0.0, k.axial_play_mm + 0.05)) > 1e-4
    assert _vol(built.base & hood_at(built.hood, -k.turn_deg, 10.0)) < 1e-6


def test_bulb_face_above_plexi():
    h = p.derive_dimensions().hood
    assert h.bulb_face_z_mm >= h.bulb_min_clearance_mm


@pytest.mark.parametrize("overrides, fragment", [
    ({"flange_width": 6.0}, "Flange too narrow"),
    ({"rib_interference": 0.3}, "Ribs lose grip"),
    ({"lug_bottom_z": 3.0}, "Bayonet lug does not fit"),
    ({"lug_arc_deg": 90.0}, "Bayonet slots overlap"),
    ({"hood_wall": 2.4, "lug_radial": 2.0}, "Hood wall too thin"),
    ({"bulb_gap": 2.0}, "Bulb too close to plastic"),
    ({"holder_diameter": 55.0}, "GU10 holder wider"),
    ({"holder_hole_spacing": 6.0}, "Holder bosses do not fit"),
    ({"cable_gland_radius": 15.0}, "Cable gland hole does not fit"),
    ({"tube_radius": 72.0}, "Tube hole does not fit"),
    ({"vent_length": 40.0}, "Vents do not fit"),
])
def test_infeasible_settings_are_refused(overrides, fragment):
    with pytest.raises(SpecificationError, match=fragment):
        p.derive_dimensions(**overrides)


def test_unknown_parameter_is_refused():
    with pytest.raises(SpecificationError, match="Unknown parameter"):
        p.derive_dimensions(lamp_colour=1.0)
