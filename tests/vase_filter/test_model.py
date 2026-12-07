"""vase-shrimp-filter-001 v1.0.0: one-piece body ready after print, lid, sponge template (REQ-001..REQ-009)."""

from __future__ import annotations

import math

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
    """REQ-008 / REQ-014: 70 mm tall body (chimney top), nozzle mouth spout_mouth_rise above it, on the substrate."""
    d = built.dimensions
    assert d.body.total_mm == pytest.approx(p.value("total_height"))
    bb = built.in_vase(built.body).bounding_box()
    assert pytest.approx(p.value("substrate_depth"), abs=1e-6) == bb.min.Z
    top = max(p.value("total_height") + p.value("barb_length"), p.value("total_height") + p.value("spout_mouth_rise"))
    assert pytest.approx(p.value("substrate_depth") + top, abs=1e-3) == bb.max.Z


def test_barb_grips_the_hose(built):
    """REQ-007: ridges bigger than the hose bore, shaft smaller; channel smaller than the shaft."""
    a = built.dimensions.airlift
    hose_r = p.value("airline_inner_diameter") / 2
    assert a.channel_r_mm < a.barb_shaft_r_mm < hose_r < a.barb_ridge_r_mm
    assert 0 < a.barb_interference_mm <= 0.6


def test_spout_rises_along_the_glass(built):
    """REQ-011 / REQ-019: steep spout above the lid, outlet bar top spout_mouth_rise above the chimney, row of holes."""
    b, sp = built.dimensions.body, built.dimensions.spout
    assert sp.angle_deg >= 90.0 - p.value("max_overhang_angle_deg")
    assert sp.mouth_z_mm == pytest.approx(b.total_mm + p.value("spout_mouth_rise"))
    # the bore's lowest line leaves the chimney above the lid (water exits only above the lid)
    sa, ca = math.sin(math.radians(sp.angle_deg)), math.cos(math.radians(sp.angle_deg))
    ro = built.dimensions.airlift.outer_r_mm
    t_out = (ro - sp.bore_r_mm * sa) / ca
    assert sp.z0_mm + t_out * sa - sp.bore_r_mm * ca > b.body_mm
    assert sp.flow_share > 0.7
    # outlet bar: transition starts above the chimney, walls within the overhang limit, holes with ≥ 1 mm bridges
    assert b.total_mm <= sp.tail_base_z_mm < sp.roof_z_mm < sp.mouth_z_mm
    assert sp.tail_flare_deg <= p.value("max_overhang_angle_deg")
    assert sp.bar_length_mm == p.value("outlet_bar_length") and sp.bar_dir_deg == p.value("outlet_bar_direction_deg")
    offs = sp.hole_offsets_mm
    assert len(offs) >= 2 and all(b1 - a1 - sp.hole_width_mm >= 1.0 - 1e-9 for a1, b1 in zip(offs, offs[1:], strict=False))
    assert max(abs(u) for u in offs) + sp.hole_width_mm / 2 <= sp.bar_length_mm / 2
    assert sp.holes_area_mm2 >= p.value("min_outlet_open_share") * sp.area_mm2


def test_outlet_bar_straight_and_centred(built):
    """REQ-020: outlet bar parallel to the back (90°) and symmetric about the filter axis (y = 0), measured on the body."""
    from build123d import Box, Pos

    sp = built.dimensions.spout
    assert sp.bar_dir_deg == pytest.approx(90.0)
    assert sp.bar_centre_xy_mm[1] == pytest.approx(p.value("outlet_bar_offset")) == pytest.approx(0.0)
    top = built.body & (Pos(sp.bar_centre_xy_mm[0], 0, sp.roof_z_mm + 1.0) * Box(40, 60, 2.0))
    bb = top.bounding_box()
    assert abs(bb.min.Y + bb.max.Y) < 0.01
    assert abs(bb.size.Y - (sp.bar_length_mm + 2 * (sp.outer_r_mm - sp.bore_r_mm))) < 0.01



def test_barb_reinforced(built):
    """REQ-022: shaft wall ≥ 3 perimeters, conical foot at the root, measured section on the body ≥ 2× v1.9.0."""
    from build123d import Box, Pos

    a, b = built.dimensions.airlift, built.dimensions.body
    assert a.barb_shaft_r_mm - a.barb_channel_r_mm >= p.value("air_channel_wall")
    assert a.barb_foot_r_mm > a.barb_ridge_r_mm
    # weakest section: shaft just above the foot; v1.9.0 had Ø3.8 / Ø2.5 there (6.4 mm²), 9 mm lever
    z = b.total_mm + a.barb_foot_h_mm + 0.05
    sec = built.body & (Pos(a.channel_x_mm, 0, z) * Box(8, 8, 0.1))
    area = sec.volume / 0.1
    assert area >= 0.99 * math.pi * (a.barb_shaft_r_mm ** 2 - a.barb_channel_r_mm ** 2)   # ridge flare starts here
    old = math.pi * (1.9 ** 2 - 1.25 ** 2)
    assert area >= 1.5 * old
    root = built.body & (Pos(a.channel_x_mm, 0, b.total_mm + 0.05) * Box(8, 8, 0.1))
    assert root.volume / 0.1 >= 4 * old



def test_barb_lead_in(built):
    """REQ-023: gentle lead-in over every ridge and a slim nose — measured radii on the built barb."""
    from build123d import Box, Pos

    a, b = built.dimensions.airlift, built.dimensions.body

    def r_at(z: float) -> float:
        sec = built.body & (Pos(a.channel_x_mm, 0, z) * Box(8, 8, 0.02))
        return sec.bounding_box().max.Y

    top = b.total_mm + a.barb_length_mm
    assert r_at(top - 0.02) == pytest.approx(a.barb_tip_r_mm, abs=0.03)
    assert 2 * a.barb_tip_r_mm < p.value("airline_inner_diameter") - 0.5        # the hose starts freely
    z_peak = b.total_mm + a.barb_foot_h_mm + a.barb_ridges * a.barb_ridge_h_mm - a.barb_ridge_h_mm \
        + (a.barb_ridge_r_mm - a.barb_shaft_r_mm)
    z_end = z_peak + (a.barb_ridge_r_mm - a.barb_shaft_r_mm) / math.tan(math.radians(p.value("barb_lead_in_deg")))
    slope = math.degrees(math.atan((r_at(z_peak + 0.3) - r_at(z_end - 0.3)) / (z_end - z_peak - 0.6)))
    assert slope == pytest.approx(p.value("barb_lead_in_deg"), abs=0.5)


def test_outlet_symmetric(built):
    """REQ-021: spout tilted in the filter's symmetry plane, so everything above the chimney is mirror-symmetric."""
    from build123d import Align, Box, Pos

    b, sp = built.dimensions.body, built.dimensions.spout
    assert sp.tail_base_xy_mm[1] == pytest.approx(0.0, abs=1e-9)
    z0, h = b.total_mm + 0.5, sp.mouth_z_mm - b.total_mm
    halves = [built.body & (Pos(0, 0, z0) * Box(400, 200, h, align=(Align.CENTER, al, Align.MIN)))
              for al in (Align.MIN, Align.MAX)]
    v_pos, v_neg = (x.volume for x in halves)
    assert v_pos > 10.0 and abs(v_pos - v_neg) / v_pos < 1e-3


def test_front_grid_has_connectors(built):
    """REQ-012: horizontal slots in rows with vertical connectors; slot ceiling within the overhang limit."""
    s = built.dimensions.slots
    assert s.angle_deg >= 90.0 - p.value("max_overhang_angle_deg")
    assert s.length_mm > s.width_mm and s.rib_mm >= 1.0
    assert s.per_body == len(s.rows_z_mm) * len(s.angles_deg)
    assert (s.pitch_mm - s.width_mm) > 1.0                        # continuous horizontal bands


def test_parts_fit_the_bed(built):
    """REQ-009: every part fits the P1S bed in print orientation."""
    for name, part in print_orientation(built).items():
        bb = part.bounding_box()
        assert pytest.approx(0.0, abs=1e-6) == bb.min.Z, name
        assert max(bb.size.X, bb.size.Y, bb.size.Z) <= p.value("max_part_size"), name


def test_lid_latch(built):
    """REQ-010 / REQ-013: nose over the −Y lid end, two spring tabs in the lid under solid lips; strain within limit."""
    la = built.dimensions.latch
    assert la.lid_end_y_mm == pytest.approx(built.lid.bounding_box().min.Y, abs=1e-6)
    assert la.strain <= p.value("max_snap_strain")
    assert 0 < la.free_end_deg < la.lip_end_deg < la.fixed_end_deg
    assert la.hook_overlap_mm < min(la.tab_width_mm, la.tab_slot_mm)       # the tab can deflect past the lip
    assert la.rim_half_angle_deg >= la.fixed_end_deg                       # REQ-015: rim under both lips


def test_suction_ears(built):
    """REQ-016: ears beside the back corners, plate fits the cup neck, cup clear of the body, above the substrate."""
    su = built.dimensions.suction
    assert su.ear_thickness_mm == pytest.approx(p.value("suction_neck_length") - p.value("suction_clearance"))
    assert su.z_slot_mm[1] - su.cup_r_mm >= 0
    assert su.z_head_mm[0] >= 0 and su.ear_top_mm < built.dimensions.body.body_mm
    bb = built.body.bounding_box()
    assert pytest.approx(-bb.min.Y, abs=1e-3) == bb.max.Y                 # symmetric pair


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"back_gap": 0.3}, "touches the glass"),
        ({"corner_radius": 1.5}, "Corner radius"),
        ({"body_depth": 12}, "Riser does not fit"),
        ({"riser_bore": 6}, "Riser too narrow"),
        ({"lid_seat": 2.5}, "Lid seat"),
        ({"total_height": 30}, "Body too low"),
        ({"spout_angle_deg": 30}, "Spout ceiling too flat"),
        ({"spout_bore": 8.5}, "Spout wider than the riser"),
        ({"spout_wall": 2.5}, "Spout wider than the chimney"),
        ({"chimney_height": 4}, "Chimney too low for the spout"),
        ({"barb_ridge_diameter": 3.9}, "Barb does not seal"),
        ({"barb_ridge_diameter": 5.4}, "Barb too tight"),
        ({"barb_length": 3}, "Barb too short"),
        ({"barb_channel_diameter": 2.0}, "Barb wall too thin"),
        ({"barb_foot_diameter": 7.0}, "overhangs the chimney"),
        ({"barb_foot_height": 0.5}, "Barb foot must be a cone"),
        ({"barb_lead_in_deg": 5}, "Barb too short for its ridges"),
        ({"barb_tip_diameter": 2.6}, "Barb tip"),
        ({"barb_tip_diameter": 4.2}, "Barb tip"),
        ({"water_level": 120}, "not submerged"),
        ({"slot_pitch": 2.0}, "Slots too dense"),
        ({"slot_field_half_angle_deg": 89}, "reaches the corners"),
        ({"slot_angle_deg": 30}, "Slot ceiling too flat"),
        ({"slot_rib": 0.5}, "Slot connectors"),
        ({"lid_slot_pitch": 2.0}, "Lid slots too dense"),
        ({"intake_count": 4}, "Intakes"),
        ({"latch_nose_overlap": 2.2}, "Nose overlap too deep"),
        ({"latch_hook_overlap": 2.0}, "overstrained"),
        ({"latch_tab_length": 9}, "overstrained"),
        ({"latch_lip_length": 12}, "Latch lip too long"),
        ({"latch_tab_slot": 0.5}, "smaller than the tab width"),
        ({"latch_angle_deg": 22}, "does not fit the back arc"),
        ({"outlet_tail_height": 16}, "starts inside the chimney"),
        ({"outlet_tail_height": 4}, "too short under the roof"),
        ({"outlet_bar_width": 8}, "Outlet bar not flat"),
        ({"outlet_bar_length": 30}, "flares too fast"),
        ({"outlet_hole_pitch": 2.0}, "Outlet holes too dense"),
        ({"outlet_hole_length": 4.5}, "cut through the bar sides"),
        ({"outlet_bar_length": 2}, "too short for one hole"),
        ({"outlet_hole_width": 0.6}, "choke the spout"),
        ({"suction_neck_length": 1.2}, "Suction ear too thin"),
        ({"suction_neck_z": 12}, "reaches the substrate"),
        ({"suction_neck_z": 56}, "reaches the lid seat"),
        ({"suction_head_diameter": 3.5}, "neck < head"),
        ({"max_footprint_share": 0.05}, "too bulky"),
    ],
)
def test_refusals(overrides, message):
    with pytest.raises(SpecificationError, match=message):
        p.derive_dimensions(**overrides)


def test_unknown_parameter_is_refused():
    with pytest.raises(SpecificationError, match="Unknown"):
        p.derive_dimensions(no_such_parameter=1)
