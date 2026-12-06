"""vase-lid-001: geometry, fit to the vase, plexi pocket and refusal rules (REQ-001, 002, 004..006)."""

from __future__ import annotations

import pytest

from cad_project.parameters import SpecificationError
from cad_project.vase_lid import parameters as p


def test_all_checks_pass(checks):
    failed = {k: c.message for k, c in checks.items() if c.status != "passed"}
    assert not failed


def test_user_dimensions(built):
    """REQ-002 / REQ-005 / REQ-006: Ø161 lid, 18 mm ring (plexi seat 8 + 3 = 11 mm), 10 mm collar, 4 mm glass."""
    d = built.dimensions
    assert d.R_mm == pytest.approx(80.5)
    assert d.vase_inner_r_mm == pytest.approx(76.5)
    assert 2 * d.opening_r_mm == pytest.approx(125.0)
    assert d.collar_inner_r_mm - d.opening_r_mm == pytest.approx(11.0)
    assert d.collar_depth_mm == pytest.approx(10.0)
    bb = built.lid.bounding_box()
    assert pytest.approx(d.plate_mm + 10.0, abs=1e-6) == bb.size.Z


def test_collar_is_smooth(built):
    """REQ-005: no snap tongues — the lid is exactly the revolved ring + collar profile."""
    from cad_project.geom_utils import revolve_profile
    from cad_project.vase_lid.model import body_profile
    ref = revolve_profile(body_profile(built.dimensions))
    assert built.lid.volume == pytest.approx(ref.volume, rel=1e-9)
    assert not hasattr(built, "rib_angles_deg")
    assert not any(k.startswith("rib_") for k in p.PARAMETERS)


def test_plexi_range_for_hand_cutting():
    """REQ-004 / REQ-006: a glued disc of 131..146 mm fits; the recommended size lies inside."""
    d = p.derive_dimensions()
    assert (d.plexi_min_d_mm, d.plexi_max_d_mm) == pytest.approx((131.0, 146.0))
    assert d.plexi_min_d_mm < d.plexi_recommended_d_mm < d.plexi_max_d_mm


@pytest.mark.parametrize("overrides, fragment", [
    ({"flange_width": 6.0}, "Flange too narrow"),
    ({"collar_depth": 3.0}, "Collar too shallow"),
    ({"plexi_glue_overlap": 12.0}, "No room for the plexi"),
    ({"collar_clearance": 0.4}, "Collar does not enter the smallest vase"),
])
def test_infeasible_settings_are_refused(overrides, fragment):
    with pytest.raises(SpecificationError, match=fragment):
        p.derive_dimensions(**overrides)


def test_unknown_parameter_is_refused():
    with pytest.raises(SpecificationError, match="Unknown parameter"):
        p.derive_dimensions(lid_colour=1.0)
