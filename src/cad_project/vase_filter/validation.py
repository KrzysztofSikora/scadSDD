"""Validation of the vase filter against specs/vase-filter — measured on the solids.

``actual`` values come from the Build123d solids (bounding boxes, faces,
probe solids intersected with the parts, distances, printability scan); the
riser flow area and the barb interference are computed from the dimensions
the solids are built from (both stated in the check).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any

from build123d import Align, Box, Cylinder, Part, Pos, Rot, extrude

from cad_project.geom_utils import as_part
from cad_project.measurements import measure
from cad_project.printability import analyse
from cad_project.vase_filter import parameters as p
from cad_project.vase_filter.model import FilterResult, build_model, print_orientation, vase_glass

REPORT_PATH = p.REPO_ROOT / "output" / "vase-filter" / "reports" / "validation-report.json"
_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)
_OVERLAP_LIMIT_MM3 = 1e-3
_PROBE_MM = 0.05
#: lid lift for the latch test: above the nose wedge play (lid_clearance·√2 = 0.42 mm)
_LATCH_LIFT_MM = 0.6


@dataclass(frozen=True)
class Check:
    id: str
    description: str
    expected: Any
    actual: Any
    tolerance: float | None
    status: str
    message: str = ""


def _vol(shape: Any) -> float:
    return float(sum(s.volume for s in shape.solids())) if shape is not None and hasattr(shape, "solids") else 0.0


def _check(cid: str, desc: str, ok: bool, expected: Any, actual: Any, tol: float | None = None,
           msg: str = "") -> Check:
    return Check(cid, desc, expected, actual, tol, "passed" if ok else "failed", "" if ok else msg)


def _vcyl(x: float, r: float, z0: float, z1: float) -> Part:
    return as_part(Pos(x, 0, z0) * Cylinder(r, z1 - z0, align=_BOTTOM))


def _hline(x: float, z: float, angle_deg: float, length: float, r: float = 0.2) -> Part:
    """Thin horizontal probe from (x, 0, z) in the plan direction ``angle_deg`` (from +X)."""
    return as_part(Pos(x, 0, z) * Rot(0, 0, angle_deg) * Rot(0, 90, 0) * Cylinder(r, length, align=_BOTTOM))


def _radial(r0: float, angle_deg: float, z: float, length: float, r: float) -> Part:
    """Cylinder of radius ``r`` along the radial direction ``angle_deg`` from radius ``r0`` outwards, at height z."""
    a = math.radians(angle_deg)
    return as_part(Pos(r0 * math.cos(a), r0 * math.sin(a), z) * Rot(0, 0, angle_deg) * Rot(0, 90, 0)
                   * Cylinder(r, length, align=_BOTTOM))


def _ring(x: float, r_out: float, r_in: float, z0: float, z1: float) -> Part:
    return as_part(_vcyl(x, r_out, z0, z1) - _vcyl(x, r_in, z0 - 1, z1 + 1))


def run_checks(r: FilterResult) -> list[Check]:
    d = r.dimensions
    pr, a, b, s = d.profile, d.airlift, d.body, d.slots
    body, lid = r.body, r.lid
    checks: list[Check] = []

    valid = {name: {"solids": len(pt.solids()), "valid": pt.is_valid}
             for name, pt in (("body", body), ("lid", lid), ("template", r.template))}
    checks.append(_check("parts_valid", "Każda część to jedna poprawna bryła (REQ-001).",
                         all(v == {"solids": 1, "valid": True} for v in valid.values()),
                         {"solids": 1, "valid": True}, valid, msg="invalid part"))

    # size (REQ-008, REQ-014): width × depth of the body (lens, without the suction ears); height without the
    # barb = spout mouth
    bb_all = body.bounding_box()
    bb = (body & extrude(r.profiles.outer, 500)).bounding_box()
    top_wo_barb = d.spout.mouth_z_mm
    size = {"width_mm": round(bb.size.Y, 2), "width_with_ears_mm": round(bb_all.size.Y, 2),
            "depth_mm": round(bb.size.X, 2),
            "height_mm": round(_top_without_barb(r), 3), "height_with_barb_mm": round(bb_all.size.Z, 3),
            "chimney_top_mm": b.total_mm}
    ok_size = (abs(bb.size.X - p.value("body_depth")) <= p.tolerance("body_depth")
               and p.value("body_width") >= bb.size.Y
               and abs(size["height_mm"] - top_wo_barb) <= p.tolerance("total_height"))
    checks.append(_check("size", "Mały filtr ok. 6 × 3 × 7 cm: głębokość = body_depth, szerokość ≤ body_width "
                         "(narożniki zaokrąglone), komin na total_height, wylot dyszy (bez króćca) na total_height "
                         "+ spout_mouth_rise (REQ-008, REQ-014).", ok_size,
                         {"width_mm_max": p.value("body_width"), "depth_mm": p.value("body_depth"),
                          "height_mm": top_wo_barb}, size, p.tolerance("total_height"), "size off"))

    # fits the vase (REQ-002/008): on the substrate, back arc at back_gap, no overlap with the smallest glass
    parts = [pt for _, pt in r.assembly()]
    glass_small = vase_glass(d, d.vase_inner_r_mm - d.vase_radial_tol_mm)
    ov = sum(_vol(pt & glass_small) for pt in parts)
    gap = min(pt.distance_to(vase_glass(d, with_bottom=False)) for pt in parts)
    bottom = min(pt.bounding_box().min.Z for pt in parts)
    tol_g = p.tolerance("back_gap")
    checks.append(_check("fits_vase", "Plecy współśrodkowe ze szkłem w odstępie back_gap; brak kolizji z najmniejszym "
                         "szkłem; filtr stoi na podłożu (spód na substrate_depth) (REQ-002, REQ-008).",
                         ov < _OVERLAP_LIMIT_MM3 and abs(gap - p.value("back_gap")) <= tol_g
                         and abs(bottom - d.substrate_mm) < 1e-6,
                         {"back_gap_mm": p.value("back_gap"), "overlap_mm3": 0, "bottom_z_mm": d.substrate_mm},
                         {"back_gap_mm": round(gap, 3), "overlap_mm3": round(ov, 6), "bottom_z_mm": round(bottom, 6)},
                         tol_g, "filter does not fit the vase"))

    top = max(pt.bounding_box().max.Z for pt in parts)
    checks.append(_check("submerged", "Cały filtr z króćcem pod wodą: szczyt ≤ water_level − min_water_cover "
                         "(REQ-004).", top <= d.water_level_mm - d.min_cover_mm + 1e-6,
                         {"max_top_z_mm": d.water_level_mm - d.min_cover_mm}, {"top_z_mm": round(top, 3)},
                         msg="filter sticks out of the water"))

    area = r.profiles.outer.area
    share = area / (math.pi * d.vase_inner_r_mm ** 2)
    checks.append(_check("footprint_share", "Udział profilu w przekroju wnętrza wazonu ≤ max_footprint_share "
                         "(REQ-006).", share <= p.value("max_footprint_share"), p.value("max_footprint_share"),
                         {"share": round(share, 4), "profile_area_mm2": round(area, 1)}, msg="too bulky"))

    # riser (REQ-001): bore free from the floor to the cone, wall around it
    free = _vol(body & _vcyl(a.riser_x_mm, a.bore_r_mm - _PROBE_MM, b.floor_mm, a.cone_z_mm))
    wall = _vol(body & _ring(a.riser_x_mm, a.bore_r_mm + 0.3, a.bore_r_mm + _PROBE_MM,
                             b.floor_mm + d.intake_height_mm + 1, b.outlet_z_mm[0] - 1))
    checks.append(_check("riser_bore_free", "Rura airliftu drożna od dna do stożka (sonda Ø bore − 0,1), ścianka "
                         "rury pełna między wlotami a wylotem (REQ-001).", free < _OVERLAP_LIMIT_MM3
                         and wall > _OVERLAP_LIMIT_MM3,
                         {"bore_d_mm": 2 * a.bore_r_mm, "flow_area_mm2_min": p.value("min_riser_flow_area")},
                         {"inside_probe_mm3": round(free, 6), "wall_probe_mm3": round(wall, 3),
                          "flow_area_mm2": round(a.flow_area_mm2, 1)}, msg="riser blocked"))

    # air channel (REQ-007): open from the barb tip to the port, port into the bore, channel sealed otherwise
    z_ch = b.floor_mm + 1.0
    z_tip = b.total_mm + a.barb_length_mm
    z_c = a.barb_neck_z_mm - (a.channel_r_mm - a.barb_channel_r_mm)     # air channel → narrowed barb channel
    ch_free = (_vol(body & _vcyl(a.channel_x_mm, a.channel_r_mm - _PROBE_MM, z_ch, z_c))
               + _vol(body & _vcyl(a.channel_x_mm, a.barb_channel_r_mm - _PROBE_MM, z_c, z_tip + 1)))
    port_free = _vol(body & _hline(a.channel_x_mm, z_ch + a.port_height_mm / 2, 0.0, a.riser_x_mm - a.channel_x_mm))
    sealed = _vol(_ring(a.channel_x_mm, a.channel_r_mm + 0.6, a.channel_r_mm + _PROBE_MM,
                        z_ch + a.port_height_mm + 1, b.total_mm) - body)
    checks.append(_check("air_channel_open", "Kanał powietrza drożny od końca króćca do dna, otwór do rury przy "
                         "dnie drożny, ścianka kanału szczelna na całej długości — powietrze tylko do rury przy dnie "
                         "(REQ-007).", ch_free < _OVERLAP_LIMIT_MM3 and port_free < _OVERLAP_LIMIT_MM3
                         and sealed < _OVERLAP_LIMIT_MM3,
                         {"channel_d_mm": 2 * a.channel_r_mm, "air_injection_z_mm": z_ch},
                         {"channel_probe_mm3": round(ch_free, 6), "port_probe_mm3": round(port_free, 6),
                          "channel_wall_missing_mm3": round(sealed, 6)}, msg="air channel blocked or leaking"))

    # barb (REQ-007): measured ridge and shaft diameters vs the 4/6 hose
    zc = b.total_mm
    zf = zc + a.barb_foot_h_mm                     # the hose starts on top of the conical foot (REQ-022)
    ridge_hit = _vol(body & _ring(a.channel_x_mm, a.barb_ridge_r_mm + _PROBE_MM, a.barb_ridge_r_mm - _PROBE_MM,
                                  zf + 0.2, zf + a.barb_ridges * a.barb_ridge_h_mm))
    ridge_out = _vol(body & _ring(a.channel_x_mm, a.barb_ridge_r_mm + 1.0, a.barb_ridge_r_mm + _PROBE_MM,
                                  zf + 0.2, zc + a.barb_length_mm + 1))
    # barb strength (REQ-022): shaft wall full between the narrowed channel and the shaft, foot full at its root
    wall_ring = _ring(a.channel_x_mm, a.barb_shaft_r_mm - _PROBE_MM, a.barb_channel_r_mm + _PROBE_MM, zf,
                      zf + a.barb_ridges * a.barb_ridge_h_mm)
    wall_missing = _vol(wall_ring - body)
    foot_ring = _ring(a.channel_x_mm, a.barb_foot_r_mm - 0.1, a.barb_channel_r_mm + _PROBE_MM, zc, zc + 0.1)
    foot_missing = _vol(foot_ring - body)
    hose = p.value("airline_inner_diameter")
    # hose room (REQ-014): the stretched 4/6 hose rising from the barb must not touch the spout / funnel
    hose_r = p.value("airline_outer_diameter") / 2 + a.barb_interference_mm
    hose_hit = _vol(body & _ring(a.channel_x_mm, hose_r, a.barb_ridge_r_mm + _PROBE_MM, zf + 0.01,
                                 d.spout.mouth_z_mm + 5.0))
    checks.append(_check("barb_fits_airline", "Króciec na wężyk 4/6: zadziory Ø ridge > Ø wewn. wężyka (wcisk), "
                         "nic poza Ø ridge nad stopą; naciągnięty wężyk (Ø zewn. + wcisk) nie dotyka wylotu; "
                         "ścianka trzonu ≥ air_channel_wall i stopa stożkowa pełne (REQ-007, REQ-019, REQ-022).",
                         ridge_hit > _OVERLAP_LIMIT_MM3 and ridge_out < _OVERLAP_LIMIT_MM3
                         and a.barb_interference_mm > 0 and hose_hit < _OVERLAP_LIMIT_MM3
                         and wall_missing < _OVERLAP_LIMIT_MM3 and foot_missing < _OVERLAP_LIMIT_MM3
                         and a.barb_shaft_r_mm - a.barb_channel_r_mm >= a.channel_wall_mm,
                         {"hose_inner_d_mm": hose, "ridge_d_mm": 2 * a.barb_ridge_r_mm, "hose_room_mm3": 0,
                          "shaft_wall_mm_min": a.channel_wall_mm, "wall_missing_mm3": 0, "foot_missing_mm3": 0},
                         {"ridge_probe_mm3": round(ridge_hit, 4), "beyond_ridge_mm3": round(ridge_out, 6),
                          "hose_room_hit_mm3": round(hose_hit, 6), "hose_probe_d_mm": round(2 * hose_r, 2),
                          "interference_per_side_mm": round(a.barb_interference_mm, 3),
                          "length_mm": a.barb_length_mm, "ridges": a.barb_ridges,
                          "shaft_d_mm": 2 * a.barb_shaft_r_mm, "barb_channel_d_mm": 2 * a.barb_channel_r_mm,
                          "shaft_wall_mm": round(a.barb_shaft_r_mm - a.barb_channel_r_mm, 2),
                          "wall_missing_mm3": round(wall_missing, 6), "foot_missing_mm3": round(foot_missing, 6),
                          "foot_d_mm": 2 * a.barb_foot_r_mm, "foot_h_mm": a.barb_foot_h_mm}, msg="barb wrong"))

    # outlet (REQ-001/008/019): spout bore open from the riser to the tail base, chamber of the outlet bar open, every
    # hole open into the chamber, roof material between the holes, closed in the opposite direction
    sp = d.spout
    from build123d import BuildSketch, Polygon

    from cad_project.geom_utils import convex_hull_solid
    from cad_project.vase_filter.model import (
        _ellipse_pts,
        _prism,
        _rect_pts,
        _spout_plane,
        _spout_section,
    )
    pl = _spout_plane(d)
    sa, ca = math.sin(math.radians(sp.angle_deg)), math.cos(math.radians(sp.angle_deg))
    r_pr = sp.bore_r_mm - 0.3
    along = _vol(body & (pl * Cylinder(r_pr, (sp.tail_base_z_mm - sp.z0_mm - r_pr * ca) / sa, align=_BOTTOM)))
    ph, p_bar = math.radians(b.outlet_dir_deg), math.radians(sp.bar_dir_deg)
    bx, by = sp.bar_centre_xy_mm
    zp = sp.tail_base_z_mm + 0.2
    cx, cy, al, ac = _spout_section(d, sp.bore_r_mm - 0.3, zp)
    chamber = convex_hull_solid(_ellipse_pts(cx, cy, al, ac, ph, zp)
                                + _rect_pts(bx, by, sp.bar_length_mm - 0.6, sp.bar_width_mm - 0.6, p_bar,
                                            sp.roof_z_mm - 0.2))
    chamber_free = _vol(body & chamber)

    def _box(u: float, length: float, width: float, z0: float, h: float) -> Part:
        with BuildSketch() as s:
            Polygon(*[(x, y) for x, y, _ in _rect_pts(bx + u * math.cos(p_bar), by + u * math.sin(p_bar), length, width,
                                                         p_bar, 0.0)], align=None)
        return _prism(s.sketch, z0, h)

    holes_free = sum(_vol(body & _box(u, sp.hole_width_mm - 0.3, min(sp.hole_length_mm, sp.bar_width_mm) - 0.6,
                                      sp.roof_z_mm + 0.3, sp.mouth_z_mm - sp.roof_z_mm + 0.2))
                     for u in sp.hole_offsets_mm)
    hp = sp.hole_offsets_mm[1] - sp.hole_offsets_mm[0] if len(sp.hole_offsets_mm) > 1 else 0.0
    bridges = [(u0 + u1) / 2 for u0, u1 in zip(sp.hole_offsets_mm, sp.hole_offsets_mm[1:], strict=False)]
    bridge_mat = [_vol(body & _box(u, 0.3, 0.3, sp.mouth_z_mm - 0.4, 0.3)) for u in bridges]
    back = _vol(body & _hline(a.riser_x_mm, sp.z0_mm, b.outlet_dir_deg + 180.0, a.outer_r_mm + 1.0))
    checks.append(_check("outlet_open", "Wylot otwarty: dziobek od rury do podstawy przejścia (skośnie w górę, "
                         "spout_angle_deg, w kierunku outlet_direction_deg), komora belki drożna, każda dziurka w "
                         "grzbiecie otwarta do komory, dach między dziurkami pełny, przekrój dziurek ≥ "
                         "min_outlet_open_share × dziobek; w przeciwną stronę ścianka pełna (REQ-001, REQ-008, "
                         "REQ-011, REQ-019).",
                         along < _OVERLAP_LIMIT_MM3 and back > _OVERLAP_LIMIT_MM3 and chamber_free < _OVERLAP_LIMIT_MM3
                         and holes_free < _OVERLAP_LIMIT_MM3 and all(v > _OVERLAP_LIMIT_MM3 / 10 for v in bridge_mat)
                         and sp.holes_area_mm2 >= p.value("min_outlet_open_share") * sp.area_mm2,
                         {"direction_deg": b.outlet_dir_deg, "angle_deg": sp.angle_deg, "probe_along_mm3": 0,
                          "chamber_probe_mm3": 0, "holes_probe_mm3": 0, "bridge_material": "> 0 each",
                          "holes_area_mm2_min": round(p.value("min_outlet_open_share") * sp.area_mm2, 1)},
                         {"probe_along_mm3": round(along, 6), "probe_opposite_mm3": round(back, 4),
                          "chamber_probe_mm3": round(chamber_free, 6), "holes_probe_mm3": round(holes_free, 6),
                          "bridge_material_mm3": [round(v, 4) for v in bridge_mat], "holes": len(sp.hole_offsets_mm),
                          "hole_mm": [sp.hole_width_mm, sp.hole_length_mm], "hole_pitch_mm": round(hp, 2),
                          "holes_area_mm2": round(sp.holes_area_mm2, 1), "spout_area_mm2": round(sp.area_mm2, 1),
                          "flow_share": round(sp.flow_share, 3), "bar_mm": [sp.bar_length_mm, sp.bar_width_mm],
                          "bar_direction_deg": sp.bar_dir_deg, "tail_base_z_mm": sp.tail_base_z_mm,
                          "top_z_mm": sp.mouth_z_mm, "top_above_chimney_mm": round(sp.mouth_z_mm - b.total_mm, 2),
                          "transition_wall_from_vertical_deg": round(sp.tail_flare_deg, 1),
                          "reach_mm": round(sp.reach_mm, 1)},
                         msg="outlet wrong"))

    # water path (REQ-004): into the cavity only through slots/lid; into the riser only at the floor
    t = pr.wall_mm
    shell = extrude(r.profiles.outer, b.body_mm - b.lid_mm) - extrude(r.profiles.inner, b.body_mm - b.lid_mm)
    missing_low = _vol((Pos(0, 0, 0) * (shell & _vcyl(0, 200, 0, s.z_mm[0] - 0.1))) - body)
    missing_slots = _vol((shell & _vcyl(0, 200, s.z_mm[0], s.z_mm[1])) - body)
    intake = _vol(_ring(a.riser_x_mm, a.outer_r_mm - 0.2, a.bore_r_mm + 0.2, b.floor_mm,
                        b.floor_mm + d.intake_height_mm - 0.5) - body)
    riser_closed = _vol(_ring(a.riser_x_mm, a.bore_r_mm + a.channel_wall_mm - 0.1, a.bore_r_mm + 0.2,
                              b.floor_mm + d.intake_height_mm + 0.5, b.body_mm) - body)
    checks.append(_check("water_through_sponge", "Woda wpływa do gąbki tylko szczelinami czoła i kratką pokrywki; "
                         "ścianka pełna pod szczelinami; do rury tylko wlotami przy dnie, ścianka rury pełna do "
                         "pokrywki (REQ-004).", missing_low < _OVERLAP_LIMIT_MM3 and missing_slots > _OVERLAP_LIMIT_MM3
                         and intake > _OVERLAP_LIMIT_MM3 and riser_closed < _OVERLAP_LIMIT_MM3,
                         {"riser_wall_missing_mm3": 0},
                         {"slot_open_mm3": round(missing_slots, 1), "wall_missing_below_slots_mm3": round(missing_low, 6),
                          "intake_open_mm3": round(intake, 2), "riser_wall_missing_mm3": round(riser_closed, 6),
                          "front_slots": s.per_body, "lid_slots": r.lid_slot_count, "wall_mm": t},
                         msg="water bypasses the sponge"))

    # lid (REQ-007): sits on the seat flush with the rim, clears the walls and the chimney
    lov = _vol(lid & body)
    ldist = lid.distance_to(body)
    flush = abs((lid.bounding_box().max.Z - d.grip_height_mm) - b.body_mm)
    gap_l = _lid_side_gap(r)
    strip = _lid_strip_at_spout(r)
    checks.append(_check("lid_fits", "Pokrywka leży na półce (styk), bez kolizji, równo z krawędzią; luz boczny "
                         "= lid_clearance; pas przy wycięciu pod dziobkiem ≥ pełny brzeg (REQ-007, REQ-011).", lov < _OVERLAP_LIMIT_MM3 and ldist < 1e-6 and flush < 1e-6
                         and abs(gap_l - b.lid_clearance_mm) <= p.tolerance("lid_clearance")
                         and strip >= d.slots.lid_margin_mm,
                         {"overlap_mm3": 0, "side_gap_mm": b.lid_clearance_mm,
                          "strip_at_spout_mm": f">= {d.slots.lid_margin_mm}"},
                         {"overlap_mm3": round(lov, 6), "distance_mm": round(ldist, 6), "flush_mm": round(flush, 6),
                          "side_gap_mm": round(gap_l, 3), "strip_at_spout_mm": round(strip, 2)},
                         p.tolerance("lid_clearance"), "lid does not fit"))

    # latch (REQ-010, REQ-013): lifting the lid hits the nose (−Y end) and the lips — only over the spring tabs;
    # the tab cuts are open (the tabs are free cantilevers)
    la = d.latch
    from cad_project.vase_filter.model import lips, tab_cut
    lifted = Pos(0, 0, _LATCH_LIFT_MM) * r.lid
    nose_zone = Pos(0, la.lid_end_y_mm + 6.0, 0) * Box(400, 200, 400, align=(Align.CENTER, Align.MAX, Align.MIN))
    lip_zone = lips(d)
    hit_nose = _vol(r.body & lifted & nose_zone)
    hit_lips = _vol(lifted & lip_zone)
    hit_other = _vol(((r.body & lifted) - nose_zone) - lip_zone)
    z_lid = b.body_mm - b.lid_mm
    cut_probe = Pos(0, 0, z_lid - 0.5) * extrude(tab_cut(d, inset=_PROBE_MM), b.lid_mm + 1.0)
    cut_material = _vol(r.lid & cut_probe)
    # the lip must lie over the tab only: lifted tab ∩ lip > 0 and the lip is inside the tab's angular span
    ok_span = la.free_end_deg < la.lip_end_deg < la.fixed_end_deg
    # REQ-015: material carrying the lips on the first layer above the rim (slice 0.1 mm, back zone)
    from cad_project.vase_filter.model import _sector
    a_z = la.rim_half_angle_deg + 0.5
    back_zone = Pos(0, 0, b.body_mm + 0.05) * extrude(
        _sector(d.profile.back_r_mm - d.profile.wall_mm, d.profile.back_r_mm + 1.0, -a_z, a_z), 0.1)
    layer_mm2 = _vol(r.body & back_zone) / 0.1
    r_seat = d.profile.back_r_mm - d.profile.wall_mm + b.lid_seat_mm
    lips_only_mm2 = 2 * la.lip_length_mm * (d.profile.back_r_mm - r_seat + 0.2)     # lip alone at the rim (v1.4.0)
    ok_latch = (hit_nose > _OVERLAP_LIMIT_MM3 and hit_lips > _OVERLAP_LIMIT_MM3 and hit_other < _OVERLAP_LIMIT_MM3
                and cut_material < _OVERLAP_LIMIT_MM3 and ok_span and la.strain <= p.value("max_snap_strain")
                and lov < _OVERLAP_LIMIT_MM3 and layer_mm2 > 2 * lips_only_mm2)
    checks.append(_check("lid_latched", "Pokrywka zamknięta: uniesiona o 0,6 mm (luz klina 0,3·√2 = 0,42) zahacza "
                         "o nosek (koniec −Y) i o obie listwy — tylko nad wolnymi końcami sprężynek; nacięcia "
                         "sprężynek otwarte, odkształcenie sprężynki ≤ max_snap_strain; listwy wyrastają z grzbietu pleców — "
                         "przekrój na pierwszej warstwie nad krawędzią > 2 × same listwy (REQ-010, REQ-013, REQ-015).",
                         ok_latch, {"nose_hit_mm3": "> 0", "lip_hit_mm3": "> 0", "other_hit_mm3": 0,
                                    "tab_cut_material_mm3": 0, "strain_max": p.value("max_snap_strain"),
                                    "layer_section_mm2": f"> {round(2 * lips_only_mm2, 1)}"},
                         {"nose_hit_mm3": round(hit_nose, 4), "lip_hit_mm3": round(hit_lips, 4),
                          "other_hit_mm3": round(hit_other, 6), "tab_cut_material_mm3": round(cut_material, 6),
                          "layer_section_mm2": round(layer_mm2, 1), "strain": round(la.strain, 4), "tabs_deg": [round(la.free_end_deg, 2),
                                                                      round(la.fixed_end_deg, 2)],
                          "lip_deg": [round(la.free_end_deg, 2), round(la.lip_end_deg, 2)],
                          "hook_overlap_mm": la.hook_overlap_mm, "nose_overlap_mm": la.nose_overlap_mm},
                         msg="lid is not latched"))

    # glass mount (REQ-016): keyhole ears — head hole and neck slot open, head retained at the slot, ear fits the
    # neck, the cup on the glass clear of the body and the lid (both sides)
    su = d.suction
    t_pl = su.ear_thickness_mm
    r_pl0 = su.ear_r_mm - t_pl / 2 - 1.0
    z_slot = (su.z_slot_mm[0] + su.z_slot_mm[1]) / 2
    z_head = (su.z_head_mm[0] + su.z_head_mm[1]) / 2
    neck_r = p.value("suction_neck_diameter") / 2
    head_r = p.value("suction_head_diameter") / 2
    mount: dict[str, Any] = {}
    ok_mount = abs(t_pl - (p.value("suction_neck_length") - p.value("suction_clearance"))) < 1e-9
    for side in (1, -1):
        ang = side * su.angle_deg
        neck_hit = _vol(body & _radial(r_pl0, ang, z_slot, t_pl + 2.0, neck_r))
        head_pass = _vol(body & _radial(r_pl0, ang, z_head, t_pl + 2.0, head_r))
        head_hold = _vol(body & _radial(r_pl0, ang, z_slot, t_pl + 2.0, head_r))
        cup = _radial(su.glass_r_mm - su.cup_height_mm, ang, su.z_slot_mm[1], su.cup_height_mm - _PROBE_MM,
                      su.cup_r_mm)
        cup_hit = _vol(body & cup) + _vol(lid & cup)
        mount["+Y" if side > 0 else "-Y"] = {"neck_slot_mm3": round(neck_hit, 6), "head_hole_mm3": round(head_pass, 6),
                                              "head_retained_mm3": round(head_hold, 3), "cup_hit_mm3": round(cup_hit, 6)}
        ok_mount &= (neck_hit < _OVERLAP_LIMIT_MM3 and head_pass < _OVERLAP_LIMIT_MM3
                     and head_hold > _OVERLAP_LIMIT_MM3 and cup_hit < _OVERLAP_LIMIT_MM3)
    mount.update({"cup_angle_deg": round(su.angle_deg, 2), "ear_thickness_mm": round(t_pl, 3),
                  "neck_rest_z_mm": su.z_slot_mm[1], "slot_travel_mm": round(su.z_slot_mm[1] - su.z_slot_mm[0], 2)})
    checks.append(_check("suction_mount", "Mocowanie do szyby: dwa uszy z dziurką od klucza — łebek przechodzi "
                         "dolną dziurką, szyjka szczeliną, łebek nie przejdzie przez szczelinę; ucho = szyjka − luz; "
                         "przyssawka na szybie nie dotyka korpusu ani pokrywki (REQ-016).", ok_mount,
                         {"neck_slot_mm3": 0, "head_hole_mm3": 0, "head_retained_mm3": "> 0", "cup_hit_mm3": 0},
                         mount, msg="suction mount wrong"))

    # template (REQ-009): outline = cavity + oversize
    exp_area = _offset_area(r)
    t_area = r.template.volume / d.template_mm
    checks.append(_check("template_matches_cavity", "Szablon gąbki = wnętrze + sponge_oversize na stronę "
                         "(pole), wysokość gąbki = wnętrze (REQ-009).", abs(t_area - exp_area) / exp_area < 0.01
                         and t_area > r.profiles.cavity.area,
                         {"template_area_mm2": round(exp_area, 1)},
                         {"template_area_mm2": round(t_area, 1), "cavity_area_mm2": round(r.profiles.cavity.area, 1),
                          "sponge_height_mm": round(b.cavity_height_mm, 1)}, msg="template wrong"))

    prn: dict[str, Any] = {}
    ok_print = True
    for name, part in print_orientation(r).items():
        rep = analyse(part)
        problems = rep.problems(max_overhang_deg=d.max_overhang_deg, bed_size_mm=d.max_part_size_mm,
                                min_bed_contact_mm2=d.min_bed_contact_mm2)
        pb = part.bounding_box()
        prn[name] = {"max_overhang_deg": round(rep.max_overhang_deg, 2),
                     "horizontal_ceilings": list(rep.horizontal_ceilings),
                     "bed_contact_mm2": round(rep.bed_contact_area_mm2, 1),
                     "size_mm": [round(pb.size.X, 1), round(pb.size.Y, 1), round(pb.size.Z, 1)], "problems": problems}
        ok_print &= not problems
    checks.append(_check("printable_without_supports", "PETG bez podpór na P1S: korpus pionowo na dnie, pokrywka i "
                         "szablon płasko; nawisy ≤ limit, brak poziomych sufitów, styk ze stołem ≥ min (REQ-003, "
                         "REQ-009).", ok_print, [], prn, msg="not printable"))
    return checks


def _top_without_barb(r: FilterResult) -> float:
    """Highest Z of the body outside the barb (probe: body minus a cylinder around the barb axis)."""
    a = r.dimensions.airlift
    rest = r.body - _vcyl(a.channel_x_mm, a.barb_ridge_r_mm + 0.01, r.dimensions.body.total_mm + 1e-3, 500)
    return float(rest.bounding_box().max.Z)


def _lid_strip_at_spout(r: FilterResult) -> float:
    """Narrowest lid strip between the notch under the spout and the lid edge (REQ-011)."""
    from cad_project.vase_filter.model import _offset, _spout_footprint
    c = r.dimensions.body.lid_clearance_mm
    return float(_spout_footprint(r.dimensions, c).distance_to(_offset(r.profiles.seat, -c).outer_wire()))


def _lid_side_gap(r: FilterResult) -> float:
    """Horizontal gap lid ↔ body walls/chimney, measured in a slice through the lid (below the rim top)."""
    b = r.dimensions.body
    z0 = b.body_mm - b.lid_mm + 0.5
    band = _vcyl(0, 200, z0, b.body_mm - 0.5)
    return float((r.lid & band).distance_to(r.body & band))


def _offset_area(r: FilterResult) -> float:
    from cad_project.vase_filter.model import _offset_sketch
    return float(sum(f.area for f in _offset_sketch(r.profiles.cavity, r.dimensions.sponge_oversize_mm).faces()))


def build_report(r: FilterResult, exports: dict[str, Any] | None = None,
                 previews: dict[str, Any] | None = None) -> dict[str, Any]:
    checks = run_checks(r)
    d = r.dimensions
    parts: dict[str, Any] = {}
    for name, part in (("body", r.body), ("lid", r.lid), ("template", r.template)):
        m = measure(part)
        parts[name] = {"volume_mm3": round(m.volume_mm3, 3), "surface_area_mm2": round(m.surface_area_mm2, 3),
                       "bounding_box_mm": {"x": round(m.bounding_box_mm.x_mm, 4), "y": round(m.bounding_box_mm.y_mm, 4),
                                           "z": round(m.bounding_box_mm.z_mm, 4)}, "print_count": 1}
    tb = r.template.bounding_box()
    return {
        "status": "passed" if all(c.status == "passed" for c in checks) else "failed",
        "model_id": p.MODEL_ID,
        "spec_version": p.SPEC_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "derived": {
            "placement_z_mm": d.substrate_mm, "outlet_spout_z_mm": list(d.body.outlet_z_mm),
            "outlet_direction_deg": d.body.outlet_dir_deg, "air_injection_z_mm": d.body.floor_mm + 1.0,
            "riser_flow_area_mm2": round(d.airlift.flow_area_mm2, 1),
            "sponge": {"height_mm": round(d.body.cavity_height_mm, 1),
                       "template_bbox_mm": [round(tb.size.X, 1), round(tb.size.Y, 1)],
                       "volume_ml": round(r.profiles.cavity.area * d.body.cavity_height_mm / 1000, 1)},
        },
        "parts": parts,
        "checks": [asdict(c) for c in checks],
        "exports": exports or {},
        "previews": previews or {},
    }


def error_report(exc: Exception, stage: str) -> dict[str, Any]:
    return {"status": "failed", "model_id": p.MODEL_ID, "spec_version": p.SPEC_VERSION,
            "generated_at": datetime.now(UTC).isoformat(),
            "error": {"stage": stage, "type": type(exc).__name__, "message": str(exc)}, "checks": []}


__all__ = ["REPORT_PATH", "build_model", "build_report", "error_report", "run_checks"]
