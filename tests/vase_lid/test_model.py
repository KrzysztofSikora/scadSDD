"""vase-lid-001: geometry, fit to the vase, plexi pocket and refusal rules (REQ-001..REQ-004)."""

from __future__ import annotations

import pytest

from cad_project.parameters import SpecificationError
from cad_project.vase_lid import parameters as p


def test_all_checks_pass(checks):
    failed = {k: c.message for k, c in checks.items() if c.status != "passed"}
    assert not failed


def test_user_dimensions(built):
    """REQ-002 / REQ-003: Ø161 lid, 15 mm ring, 10 mm collar into a 4 mm glass wall."""
    d = built.dimensions
    assert d.R_mm == pytest.approx(80.5)
    assert d.vase_inner_r_mm == pytest.approx(76.5)
    assert 2 * d.opening_r_mm == pytest.approx(131.0)
    assert d.collar_depth_mm == pytest.approx(10.0)
    bb = built.lid.bounding_box()
    assert pytest.approx(d.plate_mm + 10.0, abs=1e-6) == bb.size.Z


def test_ribs_evenly_spaced(built):
    n = int(p.value("rib_count"))
    assert built.rib_angles_deg == tuple(360.0 * k / n for k in range(n))


def test_rib_strain_formula():
    r = p.derive_dimensions().rib
    assert r.strain == pytest.approx(1.5 * r.thickness_mm * r.deflection_max_mm / r.lever_mm ** 2)
    assert r.deflection_min_mm > 0
    assert r.strain <= p.value("max_rib_strain")


def test_plexi_range_for_hand_cutting():
    """REQ-004: a glued disc of 137..146 mm fits; the recommended size lies inside."""
    d = p.derive_dimensions()
    assert (d.plexi_min_d_mm, d.plexi_max_d_mm) == pytest.approx((137.0, 146.0))
    assert d.plexi_min_d_mm < d.plexi_recommended_d_mm < d.plexi_max_d_mm


@pytest.mark.parametrize("overrides, fragment", [
    ({"flange_width": 6.0}, "Flange too narrow"),
    ({"collar_depth": 3.0}, "Collar too shallow"),
    ({"plexi_glue_overlap": 10.0}, "No room for the plexi"),
    ({"rib_thickness": 2.5}, "Ribs do not fit"),
    ({"rib_interference": 0.3}, "Ribs lose grip"),
    ({"rib_thickness": 1.6}, "Rib strain"),
    ({"collar_depth": 4.5}, "Rib bump does not fit"),
])
def test_infeasible_settings_are_refused(overrides, fragment):
    with pytest.raises(SpecificationError, match=fragment):
        p.derive_dimensions(**overrides)


def test_unknown_parameter_is_refused():
    with pytest.raises(SpecificationError, match="Unknown parameter"):
        p.derive_dimensions(lid_colour=1.0)
