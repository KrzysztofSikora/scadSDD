"""Build123d geometry for "Mini filtr powietrzny do wazonu". Never exports or renders.

Part coordinates: plan view with the vase axis at the origin and the filter
on +X (so the back arc is concentric with the glass); Z = 0 under the floor.
In the vase the parts stand on the substrate (Z + ``substrate_depth``).

* **body** (one piece, printed upright): lens-profile shell with a floor,
  a front grid of horizontal slots sloped 45° through the wall with vertical
  connectors (REQ-012), the airlift riser bridged to the inner front wall and an
  air channel in that bridge — from the hose barb on the chimney top down to
  a port into the riser at the floor (REQ-007: no hose to thread, no joint
  in the air path). Above the lid the riser forms a chimney with a steep outlet
  spout pointing up along the glass (REQ-008, REQ-011, REQ-019): it ends in a
  vertical transition above the chimney into an outlet bar along the glass with
  a 45° roof and a row of small holes through its ridge (REQ-019); the bore ends in a 45° cone.
* **lid** (printed flat): slotted plate lying flush in a seat of the rim,
  notched around the chimney and under the spout, with a grip bar. Latch (REQ-010,
  REQ-013): the −Y end (45° chamfer) goes under a fixed nose of the body, then
  the lid is pressed down until two spring tabs cut into its back edge (they bend
  in the lid plane, along the printed layers) click under solid 45° lips on the
  back wall.
* **template** (printed flat): sponge outline = cavity + ``sponge_oversize``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from build123d import (
    Align,
    Axis,
    Box,
    BuildSketch,
    Circle,
    Compound,
    Cylinder,
    Face,
    Kind,
    Locations,
    Mode,
    Part,
    Plane,
    Polygon,
    Pos,
    Rectangle,
    Rot,
    Sketch,
    extrude,
    fillet,
    insert,
    revolve,
)

from cad_project.geom_utils import (
    as_part,
    check_single_valid_solid,
    convex_hull_solid,
    revolve_profile,
)
from cad_project.vase_filter import parameters as p
from cad_project.vase_filter.parameters import Dimensions

_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)
_OVERRUN_MM = 1.0


@dataclass(frozen=True)
class Profiles:
    outer: Face                   # O — outer lens
    inner: Face                   # I — O offset −wall
    seat: Face                    # O offset −(wall − lid_seat): lid seat outline in the rim
    riser: Sketch                 # riser + bridge to the front (inside O) = chimney outline
    cavity: Sketch                # I minus riser (sponge space)
    lid: Sketch                   # lid outline (seat − clearance, notched around the riser)
    template: Sketch              # sponge outline (cavity + oversize)


@dataclass(frozen=True)
class FilterResult:
    dimensions: Dimensions
    body: Part                    # part coordinates
    lid: Part                     # part coordinates (in place, flush with the rim)
    template: Part                # flat, Z = 0 … thickness
    profiles: Profiles
    slot_angles_deg: tuple[float, ...]
    intake_angles_deg: tuple[float, ...]
    lid_slot_count: int

    def in_vase(self, part: Part) -> Part:
        return as_part(Pos(0, 0, self.dimensions.substrate_mm) * part)

    def assembly(self) -> list[tuple[str, Part]]:
        return [("body", self.in_vase(self.body)), ("lid", self.in_vase(self.lid))]


def _offset(face: Face, d: float) -> Face:
    return Face(face.outer_wire().offset_2d(d, kind=Kind.ARC))


def _offset_sketch(sk: Sketch, d: float) -> Sketch:
    with BuildSketch() as s:
        for f in sk.faces():
            insert(_offset(f, d))
    return s.sketch


def profiles(d: Dimensions) -> Profiles:
    pr, a, b = d.profile, d.airlift, d.body
    with BuildSketch() as s:
        Circle(pr.back_r_mm)
        with Locations((pr.front_centre_x_mm, 0)):
            Circle(pr.front_r_mm, mode=Mode.INTERSECT)
        fillet(s.vertices(), pr.corner_r_mm)
    outer = s.sketch.faces()[0]
    inner = _offset(outer, -pr.wall_mm)
    seat = _offset(outer, -(pr.wall_mm - b.lid_seat_mm))
    x0 = pr.front_x_mm - _OVERRUN_MM
    with BuildSketch() as rs:
        with Locations((a.riser_x_mm, 0)):
            Circle(a.outer_r_mm)
        with Locations(((x0 + a.riser_x_mm) / 2, 0)):
            Rectangle(a.riser_x_mm - x0, 2 * a.outer_r_mm)
        insert(outer, mode=Mode.INTERSECT)
    riser = rs.sketch
    with BuildSketch() as cs:
        insert(inner)
        insert(riser, mode=Mode.SUBTRACT)
    riser_clear = _offset_sketch(riser, b.lid_clearance_mm)
    with BuildSketch() as ls:
        insert(_offset(seat, -b.lid_clearance_mm))
        insert(riser_clear, mode=Mode.SUBTRACT)
        insert(_spout_footprint(d, b.lid_clearance_mm), mode=Mode.SUBTRACT)
    template = _offset_sketch(cs.sketch, d.sponge_oversize_mm)
    return Profiles(outer, inner, seat, riser, cs.sketch, ls.sketch, template)


def _hull(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Convex hull (monotone chain), counter-clockwise."""
    pts = sorted(set(pts))

    def half(seq: list[tuple[float, float]]) -> list[tuple[float, float]]:
        out: list[tuple[float, float]] = []
        for q in seq:
            while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (q[1] - out[-2][1])
                                     - (out[-1][1] - out[-2][1]) * (q[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(q)
        return out

    lower, upper = half(pts), half(pts[::-1])
    return lower[:-1] + upper[:-1]


def _ellipse_pts(cx: float, cy: float, a_along: float, b_across: float, ph: float, z: float,
                 n: int = 48) -> list[tuple[float, float, float]]:
    """Ellipse in a horizontal plane: semi-axis ``a_along`` in plan direction ``ph`` (rad), ``b_across`` across."""
    c, s = math.cos(ph), math.sin(ph)
    return [(cx + a_along * math.cos(q) * c - b_across * math.sin(q) * s,
             cy + a_along * math.cos(q) * s + b_across * math.sin(q) * c, z)
            for q in (2 * math.pi * k / n for k in range(n))]


def _rect_pts(cx: float, cy: float, length: float, width: float, ph: float, z: float) -> list[tuple[float, float, float]]:
    c, s = math.cos(ph), math.sin(ph)
    return [(cx + u * length / 2 * c - v * width / 2 * s, cy + u * length / 2 * s + v * width / 2 * c, z)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def _spout_section(d: Dimensions, r: float, z: float) -> tuple[float, float, float, float]:
    """Horizontal section of the tilted spout cylinder (radius ``r``) at height z: (cx, cy, along, across)."""
    a, sp = d.airlift, d.spout
    sa, ca = math.sin(math.radians(sp.angle_deg)), math.cos(math.radians(sp.angle_deg))
    h = (z - sp.z0_mm) / sa * ca
    ph = math.radians(d.body.outlet_dir_deg)
    return a.riser_x_mm + h * math.cos(ph), h * math.sin(ph), r / sa, r


def _spout_footprint(d: Dimensions, extra: float) -> Sketch:
    """Plan footprint (shadow) of the outlet — tilted spout up to the tail base + outlet bar — grown by ``extra``.

    Spout: hull of the shadows of its cross-sections (a circle of radius r at axial t projects to an ellipse
    r·sin α along × r across, grown to (r·sin α + extra, r + extra), which contains its offset by ``extra``)
    up to the section whose lowest point is at the tail base. Bar: convex hull of the base ellipse and the
    bar outline (grown by the wall and ``extra``). The lid must drop past all of it.
    """
    a, sp = d.airlift, d.spout
    sa, ca = math.sin(math.radians(sp.angle_deg)), math.cos(math.radians(sp.angle_deg))
    r = sp.outer_r_mm
    t_end = (sp.tail_base_z_mm - sp.z0_mm + r * ca) / sa
    ph = math.radians(d.body.outlet_dir_deg)
    cp, sn = math.cos(ph), math.sin(ph)
    pts: list[tuple[float, float]] = []
    for k in range(41):
        tt = t_end * k / 40
        for j in range(72):
            q = 2 * math.pi * j / 72
            h, u = tt * ca + (r * sa + extra) * math.cos(q), (r + extra) * math.sin(q)
            pts.append((a.riser_x_mm + h * cp - u * sn, h * sn + u * cp))
    cx, cy, al, ac = _spout_section(d, r, sp.tail_base_z_mm)
    pts += [(x, y) for x, y, _ in _ellipse_pts(cx, cy, al + extra, ac + extra, ph, 0.0)]
    wt = sp.outer_r_mm - sp.bore_r_mm
    bx, by = sp.bar_centre_xy_mm
    pts += [(x, y) for x, y, _ in _rect_pts(bx, by, sp.bar_length_mm + 2 * (wt + extra),
                                              sp.bar_width_mm + 2 * (wt + extra), math.radians(sp.bar_dir_deg), 0.0)]
    with BuildSketch() as s:
        Polygon(*_hull(pts), align=None)
    return s.sketch


def _sector(r0: float, r1: float, a0_deg: float, a1_deg: float) -> Sketch:
    """Annular sector around the vase axis (plan)."""
    big = 2 * r1 + 10
    am = (a0_deg + a1_deg) / 2
    wedge = [(0.0, 0.0)] + [(big * math.cos(math.radians(x)), big * math.sin(math.radians(x)))
                            for x in (a0_deg, am, a1_deg)]
    with BuildSketch() as s:
        Circle(r1)
        Circle(r0, mode=Mode.SUBTRACT)
        Polygon(*wedge, align=None, mode=Mode.INTERSECT)
    return s.sketch


def tab_cut(d: Dimensions, inset: float = 0.0) -> Sketch:
    """Cut that frees the two spring tabs (REQ-013): arc slot inside each tab + radial cut at its free end.

    ``inset`` > 0 shrinks the cut (validation probe of the open slot).
    """
    la = d.latch
    r_t = la.tab_r_out_mm
    r0, r1 = r_t - la.tab_width_mm - la.tab_slot_mm, r_t - la.tab_width_mm
    dts = math.degrees(la.tab_slot_mm / r_t)
    di = math.degrees(inset / r0)
    with BuildSketch() as s:
        for sign in (1, -1):
            for sk in (_sector(r0 + inset, r1 - inset, la.free_end_deg - dts + di, la.fixed_end_deg - di),
                       _sector(r0 + inset, r_t + 2.0, la.free_end_deg - dts + di, la.free_end_deg - di)):
                insert(sk if sign > 0 else sk.mirror(Plane.XZ))
    return s.sketch


def _tab_keepout(d: Dimensions, margin: float) -> Sketch:
    """No lid slots within ``margin`` of the tab cuts."""
    la = d.latch
    r0 = la.tab_r_out_mm - la.tab_width_mm - la.tab_slot_mm - margin
    dm, dts = math.degrees(margin / r0), math.degrees(la.tab_slot_mm / la.tab_r_out_mm)
    sk = _sector(r0, la.tab_r_out_mm + 5.0, la.free_end_deg - dts - dm, la.fixed_end_deg + dm)
    with BuildSketch() as s:
        insert(sk)
        insert(sk.mirror(Plane.XZ))
    return s.sketch


def lips(d: Dimensions) -> Part:
    """Solid 45°/45° lips on the back wall over the free ends of the tabs (REQ-013), revolved around the vase axis."""
    pr, b, la = d.profile, d.body, d.latch
    r_out = pr.back_r_mm
    r_seat = r_out - pr.wall_mm + b.lid_seat_mm
    r_tip = la.tab_r_out_mm - la.hook_overlap_mm
    zt = la.hook_tip_z_mm
    z_low = zt - (r_seat - r_tip)
    with BuildSketch(Plane.XZ) as s:
        Polygon((r_tip, zt), (r_seat, z_low), (r_out, z_low), (r_out, la.lip_top_z_mm), align=None)
    arc = la.lip_end_deg - la.free_end_deg
    one = as_part(revolve(s.sketch, Axis.Z, arc))
    bb = one.bounding_box()
    if bb.min.Y < -1e-6:                              # revolve went clockwise: flip into +Y
        one = as_part(one.mirror(Plane.XZ))
    plus = Rot(0, 0, la.free_end_deg) * one
    # REQ-015: the lips grow out of a continuous raised back rim (seat face … outer wall, outside the lid)
    a = la.rim_half_angle_deg
    rim = _prism(_sector(r_seat, r_out, -a, a), b.body_mm - _OVERRUN_MM, la.lip_top_z_mm - b.body_mm + _OVERRUN_MM)
    return as_part(plus + plus.mirror(Plane.XZ) + rim)


def suction_ears(pf: Profiles, d: Dimensions) -> Part:
    """Two keyhole ears beside the back corners for purchased suction cups (REQ-016), from the bed up.

    The ear plate lies in the neck of the cup (tangential to the glass); the head passes the square lower
    hole, the neck slides up the slot. Pointed 45° tops — printable upright without supports.
    """
    su, b = d.suction, d.body
    th = math.radians(su.angle_deg)
    c, s = math.cos(th), math.sin(th)
    pl = Plane(origin=(su.ear_r_mm * c, su.ear_r_mm * s, 0.0), x_dir=(s, -c, 0.0), z_dir=(-c, -s, 0.0))
    wh, wn = su.head_hole_mm / 2, su.neck_slot_mm / 2
    (zh0, zh1), (zs0, zs1) = su.z_head_mm, su.z_slot_mm
    with BuildSketch(pl) as sk:
        with Locations(((su.ear_s_mm[0] + su.ear_s_mm[1]) / 2, su.ear_top_mm / 2)):
            Rectangle(su.ear_s_mm[1] - su.ear_s_mm[0], su.ear_top_mm)
        Polygon((-wh, zh0), (wh, zh0), (wh, zh1), (wn, zs0), (wn, zs1), (0.0, zs1 + wn), (-wn, zs1), (-wn, zs0),
                (-wh, zh1), align=None, mode=Mode.SUBTRACT)
    ear = as_part(extrude(sk.sketch, su.ear_thickness_mm / 2, both=True))
    ear = as_part(ear - _prism(pf.cavity, b.floor_mm, b.body_mm))
    return as_part(ear + ear.mirror(Plane.XZ))


def _prism(sk: Face | Sketch, z0: float, h: float) -> Part:
    return as_part(Pos(0, 0, z0) * extrude(sk, h))


def _pointed_slot(width: float, z0: float, z1: float, top_only: bool = False) -> list[tuple[float, float]]:
    """(u, z) outline of a vertical slot with 45° pointed ends (only the top pointed if ``top_only``)."""
    w = width / 2
    bottom = [(-w, z0), (w, z0)] if top_only else [(-w, z0 + w), (0.0, z0), (w, z0 + w)]
    return bottom + [(w, z1 - w), (0.0, z1), (-w, z1 - w)]


def _radial_prism(outline: list[tuple[float, float]], r0: float, length: float) -> Part:
    """``outline`` (u = tangential, z) extruded along +X from x = r0 by ``length``."""
    with BuildSketch(Plane.YZ.offset(r0)) as sk:
        Polygon(*outline, align=None)
    return as_part(extrude(sk.sketch, length))


def _intake_angles(n: int) -> tuple[float, ...]:
    return {1: (0.0,), 2: (90.0, -90.0), 3: (0.0, 90.0, -90.0)}[n]


def _barb(d: Dimensions) -> Part:
    """Hose barb on the chimney top, axis on the air channel (REQ-022): conical foot (no notch at the root), ridges
    (45° flare under, lead-in taper over), conical nose (REQ-023). The hose end rests on the foot."""
    a = d.airlift
    rr, rs, L = a.barb_ridge_r_mm, a.barb_shaft_r_mm, a.barb_length_mm
    c = a.barb_foot_h_mm
    step = rr - rs
    ridge_h = a.barb_ridge_h_mm                  # 45° flare + lead-in taper at barb_lead_in_deg (REQ-023)
    pts: list[tuple[float, float]] = [(0.0, -_OVERRUN_MM), (a.barb_foot_r_mm, -_OVERRUN_MM), (a.barb_foot_r_mm, 0.0),
                                      (rr, c), (rs, c)]
    for k in range(a.barb_ridges):
        z = c + k * ridge_h
        pts += [(rs, z), (rr, z + step), (rs, z + ridge_h)]
    pts += [(a.barb_tip_r_mm, L), (0.0, L)]           # nose: cone from the shaft to the tip (REQ-023)
    clean = [pt for i, pt in enumerate(pts) if i == 0 or pt != pts[i - 1]]
    return as_part(Pos(a.channel_x_mm, 0, d.body.total_mm) * revolve_profile(clean))


def build_body(pf: Profiles, d: Dimensions) -> tuple[Part, tuple[float, ...]]:
    pr, a, b, s = d.profile, d.airlift, d.body, d.slots
    H, Ht = b.body_mm, b.total_mm
    body = as_part(_prism(pf.outer, 0, H) - _prism(pf.cavity, b.floor_mm, H))
    body = as_part(body - _prism(pf.seat, H - b.lid_mm, b.lid_mm + _OVERRUN_MM))
    body = as_part(body + _prism(pf.riser, b.floor_mm, Ht - b.floor_mm))         # riser + chimney
    body = as_part(body + _barb(d))
    # bore: cylinder + 45° cone
    bore = revolve_profile([(0.0, b.floor_mm), (a.bore_r_mm, b.floor_mm), (a.bore_r_mm, a.cone_z_mm),
                            (0.0, a.cone_z_mm + a.bore_r_mm)])
    body = as_part(body - Pos(a.riser_x_mm, 0, 0) * bore)
    # air channel: barb tip → floor; port into the bore at the floor. Narrowed in the barb and its foot (REQ-022):
    # 45° cone up from air_channel_diameter to barb_channel_diameter (cavity ceiling at 45°, no ledge)
    z_ch = b.floor_mm + 1.0
    z_n = a.barb_neck_z_mm
    z_c = z_n - (a.channel_r_mm - a.barb_channel_r_mm)
    channel = revolve_profile([(0.0, z_ch), (a.channel_r_mm, z_ch), (a.channel_r_mm, z_c), (a.barb_channel_r_mm, z_n),
                               (a.barb_channel_r_mm, Ht + a.barb_length_mm + _OVERRUN_MM),
                               (0.0, Ht + a.barb_length_mm + _OVERRUN_MM)])
    channel = Pos(a.channel_x_mm, 0, 0) * channel
    port = _radial_prism(_pointed_slot(a.port_width_mm, z_ch, z_ch + a.port_height_mm), a.channel_x_mm,
                         a.riser_x_mm - a.channel_x_mm)
    body = as_part(body - channel - port)
    # intakes (sponge → riser) at the floor
    angles = _intake_angles(d.intake_count)
    window = _radial_prism(_pointed_slot(d.intake_width_mm, b.floor_mm, b.floor_mm + d.intake_height_mm,
                                         top_only=True), 0.0, a.outer_r_mm + _OVERRUN_MM)
    for ang in angles:
        body = as_part(body - Pos(a.riser_x_mm, 0, 0) * Rot(0, 0, ang) * window)
    # outlet (REQ-011, REQ-019): steep spout along the glass, then an outlet bar with a row of holes in its ridge
    outer, bore_sp = _spout(d)
    body = as_part(body + (outer - Pos(a.riser_x_mm, 0, 0) * bore))   # the spout must not plug the riser
    body = as_part(body - bore_sp - _outlet_holes(d))
    # front slots
    # front slots (REQ-012): horizontal, rising 45° outwards through the wall; columns leave vertical connectors
    r_in, r_out, k = pr.front_r_mm - pr.wall_mm, pr.front_r_mm, s.rise_mm / pr.wall_mm
    ov = _OVERRUN_MM
    cutters = []
    for zs in s.rows_z_mm:
        with BuildSketch(Plane.XZ) as ss:
            Polygon((r_in - ov, zs - k * ov), (r_out + ov, zs + s.rise_mm + k * ov),
                    (r_out + ov, zs + s.rise_mm + k * ov + s.width_mm), (r_in - ov, zs - k * ov + s.width_mm),
                    align=None)
        row = extrude(ss.sketch, s.length_mm / 2, both=True)
        cutters += [Pos(pr.front_centre_x_mm, 0, 0) * Rot(0, 0, ang) * row for ang in s.angles_deg]
    body = as_part(body - Compound(cutters))
    body = as_part(body + _nose(pf, d) + lips(d))
    body = as_part(body + suction_ears(pf, d))         # REQ-016
    return body, angles


def _spout_plane(d: Dimensions) -> Plane:
    a, sp, b = d.airlift, d.spout, d.body
    al, ph = math.radians(sp.angle_deg), math.radians(b.outlet_dir_deg)
    zdir = (math.cos(al) * math.cos(ph), math.cos(al) * math.sin(ph), math.sin(al))
    # local x = horizontal, across the outlet direction → local y points up
    return Plane(origin=(a.riser_x_mm, 0.0, sp.z0_mm), x_dir=(-math.sin(ph), math.cos(ph), 0.0), z_dir=zdir)


def _spout(d: Dimensions) -> tuple[Part, Part]:
    """(outer, bore) of the outlet (REQ-019): tilted spout from the riser axis up to the tail base, then a vertical
    transition (convex hull) into an outlet bar with a 45° gable roof. The holes are cut separately
    (:func:`_outlet_holes`). Transition walls stay within the overhang limit (derive_dimensions); roof 45°.
    """
    sp = d.spout
    pl = _spout_plane(d)
    z_a, z_m, z_r = sp.tail_base_z_mm, sp.mouth_z_mm, sp.roof_z_mm
    ph, pb = math.radians(d.body.outlet_dir_deg), math.radians(sp.bar_dir_deg)
    wt = sp.outer_r_mm - sp.bore_r_mm
    length = 3 * (z_m - sp.z0_mm) + 20.0
    below_a = Pos(0, 0, z_a) * Box(400, 400, 200, align=(Align.CENTER, Align.CENTER, Align.MAX))
    spout_o = as_part((pl * Cylinder(sp.outer_r_mm, length, align=_BOTTOM)) & below_a)
    spout_i = as_part((pl * Cylinder(sp.bore_r_mm, length, align=_BOTTOM)) & below_a)
    zb = z_a - 0.3                                       # hulls start a little lower: they overlap the spout
    tuck = 0.02                       # outer hull base strictly inside the cylinder: no tangent faces
    spill = 0.15                      # bore hull base wider than the bore: covers its cut at z_a (no ceiling ring)
    bx, by = sp.bar_centre_xy_mm
    L, w = sp.bar_length_mm, sp.bar_width_mm
    top_half = wt * (math.sqrt(2) - 1)
    cx, cy, al, ac = _spout_section(d, sp.outer_r_mm - tuck, zb)
    bar_o = convex_hull_solid(_ellipse_pts(cx, cy, al, ac, ph, zb)
                              + _rect_pts(bx, by, L + 2 * wt, w + 2 * wt, pb, z_r)
                              + _rect_pts(bx, by, L + 2 * wt, 2 * top_half, pb, z_m))
    base_i = []                       # bore sections at zb and at the cut z_a: the hull covers the cut on every side
    for z in (zb, z_a):
        cx, cy, al, ac = _spout_section(d, sp.bore_r_mm + spill, z)
        base_i += _ellipse_pts(cx, cy, al, ac, ph, z)
    ridge = [(bx + u * L / 2 * math.cos(pb), by + u * L / 2 * math.sin(pb), z_r + w / 2) for u in (-1, 1)]
    bar_i = convex_hull_solid(base_i + _rect_pts(bx, by, L, w, pb, z_r) + ridge)
    return as_part(spout_o + bar_o), as_part(spout_i + bar_i)


def _outlet_holes(d: Dimensions) -> Part:
    """Row of holes cut vertically through the ridge of the outlet bar (REQ-019): vertical walls, open top."""
    sp = d.spout
    pb = math.radians(sp.bar_dir_deg)
    bx, by = sp.bar_centre_xy_mm
    with BuildSketch() as sk:
        for u in sp.hole_offsets_mm:
            Polygon(*[(x, y) for x, y, _ in _rect_pts(bx + u * math.cos(pb), by + u * math.sin(pb),
                                                         sp.hole_width_mm, sp.hole_length_mm, pb, 0.0)], align=None)
    return _prism(sk.sketch, sp.roof_z_mm + 0.01, sp.mouth_z_mm - sp.roof_z_mm + 1.0)


def _wedge(k: float, z0: float, z1: float) -> Part:
    """Half-space y − z ≤ k between z0 and z1 (45° face looking down and towards +Y)."""
    return _radial_prism([(-200.0, z0), (k + z0, z0), (k + z1, z1), (-200.0, z1)], 0.0, 200.0)


def _nose(pf: Profiles, d: Dimensions) -> Part:
    """Fixed nose at the −Y end (REQ-010): 45° wedge over the chamfered lid end, ``nose_height`` above the rim."""
    b, la = d.body, d.latch
    z0 = b.body_mm - 2 * b.lid_mm
    return as_part(_prism(pf.outer, z0, b.body_mm + la.nose_height_mm - z0)
                   & _wedge(la.nose_k_mm, z0, b.body_mm + la.nose_height_mm))


def build_lid(pf: Profiles, d: Dimensions) -> tuple[Part, int]:
    b, s = d.body, d.slots
    z0 = b.body_mm - b.lid_mm
    lid = _prism(pf.lid, z0, b.lid_mm)
    # slots parallel to X, spaced along Y, inside the lid minus a solid margin
    bb = pf.lid.bounding_box()
    c, m = b.lid_clearance_mm, s.lid_margin_mm
    with BuildSketch() as fs:                         # slot field: lid outline shrunk by the solid margin
        insert(_offset(pf.seat, -c - m))
        insert(_offset_sketch(pf.riser, c + m), mode=Mode.SUBTRACT)
        insert(_spout_footprint(d, c + m), mode=Mode.SUBTRACT)
        insert(_tab_keepout(d, m), mode=Mode.SUBTRACT)
    field = fs.sketch
    n = int((bb.size.Y - 2 * s.lid_margin_mm) // s.lid_pitch_mm) + 1
    y0 = -(n - 1) * s.lid_pitch_mm / 2
    with BuildSketch() as ss:
        for k in range(n):
            with Locations(((bb.min.X + bb.max.X) / 2, y0 + k * s.lid_pitch_mm)):
                Rectangle(bb.size.X + 2, s.lid_width_mm)
        insert(field, mode=Mode.INTERSECT)
    # grip bar midway between the riser and the back wall; no slots under it (it must not bridge)
    gx = (d.airlift.riser_x_mm + d.airlift.outer_r_mm + d.profile.back_r_mm - d.profile.wall_mm) / 2
    with BuildSketch() as gs, Locations((gx, 0)):
        Rectangle(2.0, d.grip_length_mm)
    with BuildSketch() as keep, Locations((gx, 0)):
        Rectangle(2.0 + 2 * s.lid_width_mm, d.grip_length_mm + 2 * s.lid_width_mm)
    with BuildSketch() as slots_sk:
        insert(ss.sketch)
        insert(keep.sketch, mode=Mode.SUBTRACT)
    count = len(slots_sk.sketch.faces())
    lid = as_part(lid - _prism(slots_sk.sketch, z0 - _OVERRUN_MM, b.lid_mm + 2 * _OVERRUN_MM))
    lid = as_part(lid + _prism(gs.sketch, b.body_mm, d.grip_height_mm))
    # spring tabs (REQ-013): freed by an arc slot and a radial cut at the free end
    lid = as_part(lid - _prism(tab_cut(d), z0 - _OVERRUN_MM, b.lid_mm + 2 * _OVERRUN_MM))
    # −Y end chamfered 45° under the nose, perpendicular gap = lid_clearance (REQ-010)
    lid = as_part(lid - _wedge(d.latch.nose_k_mm + b.lid_clearance_mm * math.sqrt(2), z0 - _OVERRUN_MM,
                                b.body_mm + _OVERRUN_MM))
    return lid, count


def build_template(pf: Profiles, d: Dimensions) -> Part:
    return _prism(pf.template, 0, d.template_mm)


def build_model() -> FilterResult:
    d = p.derive_dimensions()
    pf = profiles(d)
    body, intakes = build_body(pf, d)
    lid, n_lid = build_lid(pf, d)
    template = build_template(pf, d)
    for name, part in (("body", body), ("lid", lid), ("template", template)):
        check_single_valid_solid(part, name)
    return FilterResult(d, body, lid, template, pf, d.slots.angles_deg, intakes, n_lid)


def print_orientation(r: FilterResult) -> dict[str, Part]:
    """Parts as printed, centred on the origin: body upright on its floor, lid and template flat."""
    out: dict[str, Part] = {}
    for name, part in (("body", r.body), ("lid", r.lid), ("template", r.template)):
        bb = part.bounding_box()
        out[name] = as_part(Pos(-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z) * part)
    return out


def vase_glass(d: Dimensions, inner_r: float | None = None, height: float = 300.0,
               with_bottom: bool = True) -> Part:
    """Glass tube (+ bottom plate) in vase coordinates; ``inner_r`` moves only the inner face."""
    ri = d.vase_inner_r_mm if inner_r is None else inner_r
    wall = p.value("vase_wall_thickness")
    ro = d.vase_inner_r_mm + wall
    tube = Cylinder(ro, height, align=_BOTTOM) - Cylinder(ri, height, align=_BOTTOM)
    if not with_bottom:
        return as_part(tube)
    return as_part(tube + Pos(0, 0, -wall) * Cylinder(ro, wall, align=_BOTTOM))


def sponge_envelope(r: FilterResult) -> Part:
    """The sponge (cavity) in part coordinates: floor top → lid underside."""
    b = r.dimensions.body
    return _prism(r.profiles.cavity, b.floor_mm, b.cavity_height_mm)


__all__ = ["FilterResult", "Profiles", "build_body", "lips", "suction_ears", "tab_cut", "build_lid", "build_model", "build_template",
           "print_orientation", "profiles", "sponge_envelope", "vase_glass"]
