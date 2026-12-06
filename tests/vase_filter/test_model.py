"""vase-shrimp-filter-001 v1.0.0: one-piece body ready after print, lid, sponge template (REQ-001..REQ-009)."""

from __future__ import annotations

import pytest

from cad_project.parameters import SpecificationError
from cad_project.vase_filter import parameters as p
from cad_project.vase_filter.model import print_orientation


def test_all_checks_pass(checks):
    failed = {k: c.message for k, c in checks.items() if c.status != "passed"}
    assert not failed


def test_three_parts(built):
    """REQ-007: body (air channel + barb inside), lid, template — nothing to glue or assemble in the air path."""
    assert [n for n, _ in built.assembly()] == ["body", "lid"]
    for part in (built.body, built.lid, built.template):
        assert part.is_valid
        assert len(part.solids()) == 1


def test_profile_hugs_the_glass(built):
    """REQ-002 / REQ-008: back arc concentric with the glass at back_gap, 60 × 30 lens."""
    d = built.dimensions
    assert d.profile.back_r_mm == pytest.approx(d.vase_inner_r_mm - p.value("back_gap"))
    bb = built.profiles.outer.bounding_box()
    assert pytest.approx(d.profile.back_r_mm, abs=1e-6) == bb.max.X
    assert pytest.approx(p.value("body_depth"), abs=1e-6) == bb.size.X
    assert p.value("body_width") >= bb.size.Y


def test_small_and_on_the_substrate(built):
    """REQ-008: 70 mm tall body (barb above), standing on the substrate."""
    d = built.dimensions
    assert d.body.total_mm == pytest.approx(p.value("total_height"))
    bb = built.in_vase(built.body).bounding_box()
    assert pytest.approx(p.value("substrate_depth"), abs=1e-6) == bb.min.Z
    assert pytest.approx(p.value("substrate_depth") + p.value("total_height") + p.value("barb_length"),
                                     abs=1e-3) == bb.max.Z


def test_barb_grips_the_hose(built):
    """REQ-007: ridges bigger than the hose bore, shaft smaller; channel smaller than the shaft."""
    a = built.dimensions.airlift
    hose_r = p.value("airline_inner_diameter") / 2
    assert a.channel_r_mm < a.barb_shaft_r_mm < hose_r < a.barb_ridge_r_mm
    assert 0 < a.barb_interference_mm <= 0.6


def test_outlet_above_the_lid(built):
    """REQ-004 / REQ-008: outlet in the chimney above the lid, below the bore cone."""
    b, a = built.dimensions.body, built.dimensions.airlift
    lo, hi = b.outlet_z_mm
    assert b.body_mm < lo < hi < b.total_mm - b.top_mm
    assert a.cone_z_mm > lo


def test_parts_fit_the_bed(built):
    """REQ-009: every part fits the P1S bed in print orientation."""
    for name, part in print_orientation(built).items():
        bb = part.bounding_box()
        assert pytest.approx(0.0, abs=1e-6) == bb.min.Z, name
        assert max(bb.size.X, bb.size.Y, bb.size.Z) <= p.value("max_part_size"), name


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"back_gap": 0.3}, "touches the glass"),
        ({"corner_radius": 1.5}, "Corner radius"),
        ({"body_depth": 12}, "Riser does not fit"),
        ({"riser_bore": 6}, "Riser too narrow"),
        ({"lid_seat": 2.5}, "Lid seat"),
        ({"total_height": 30}, "Body too low"),
        ({"outlet_height": 12}, "Outlet does not fit"),
        ({"barb_ridge_diameter": 3.9}, "Barb does not seal"),
        ({"barb_ridge_diameter": 5.4}, "Barb too tight"),
        ({"barb_length": 3}, "Barb too short"),
        ({"water_level": 120}, "not submerged"),
        ({"slot_pitch": 2.0}, "Slots too dense"),
        ({"slot_field_half_angle_deg": 89}, "reaches the corners"),
        ({"lid_slot_pitch": 2.0}, "Lid slots too dense"),
        ({"intake_count": 4}, "Intakes"),
        ({"max_footprint_share": 0.05}, "too bulky"),
    ],
)
def test_refusals(overrides, message):
    with pytest.raises(SpecificationError, match=message):
        p.derive_dimensions(**overrides)


def test_unknown_parameter_is_refused():
    with pytest.raises(SpecificationError, match="Unknown"):
        p.derive_dimensions(no_such_parameter=1)
