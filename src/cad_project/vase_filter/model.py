"""Build123d geometry for "Mini filtr powietrzny do wazonu". Never exports or renders.

Part coordinates: plan view with the vase axis at the origin and the filter
on +X (so the back arc is concentric with the glass); Z = 0 under the floor.
In the vase the parts stand on the substrate (Z + ``substrate_depth``).

* **body** (one piece, printed upright): lens-profile shell with a floor,
  slotted front, the airlift riser bridged to the inner front wall and an
  air channel in that bridge — from the hose barb on the chimney top down to
  a port into the riser at the floor (REQ-007: no hose to thread, no joint
  in the air path). Above the lid the riser forms a chimney with the outlet
  window pointing along the glass (REQ-008); the bore ends in a 45° cone.
* **lid** (printed flat): slotted plate lying flush in a seat of the rim,
  notched around the chimney, with a grip bar.
* **template** (printed flat): sponge outline = cavity + ``sponge_oversize``.
"""

from __future__ import annotations

from dataclasses import dataclass

from build123d import (
    Align,
    BuildSketch,
    Circle,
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
)

from cad_project.geom_utils import as_part, check_single_valid_solid, revolve_profile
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
    template = _offset_sketch(cs.sketch, d.sponge_oversize_mm)
    return Profiles(outer, inner, seat, riser, cs.sketch, ls.sketch, template)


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
    """Hose barb on the chimney top, axis on the air channel: collar, ridges (45° flare under, taper over), tip."""
    a = d.airlift
    rr, rs, L = a.barb_ridge_r_mm, a.barb_shaft_r_mm, a.barb_length_mm
    c = p._BARB_COLLAR_MM
    step = rr - rs
    ridge_h = (L - c - 1.0) / a.barb_ridges
    pts: list[tuple[float, float]] = [(0.0, -_OVERRUN_MM), (rr, -_OVERRUN_MM), (rr, c), (rs, c)]
    for k in range(a.barb_ridges):
        z = c + k * ridge_h
        pts += [(rs, z), (rr, z + step), (rs, z + ridge_h)]
    pts += [(rs, L - 0.4), (rs - 0.4, L), (0.0, L)]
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
    # air channel: barb tip → floor; port into the bore at the floor
    z_ch = b.floor_mm + 1.0
    channel = Pos(a.channel_x_mm, 0, z_ch) * Cylinder(a.channel_r_mm, Ht + a.barb_length_mm - z_ch + _OVERRUN_MM,
                                                      align=_BOTTOM)
    port = _radial_prism(_pointed_slot(a.port_width_mm, z_ch, z_ch + a.port_height_mm), a.channel_x_mm,
                         a.riser_x_mm - a.channel_x_mm)
    body = as_part(body - channel - port)
    # intakes (sponge → riser) at the floor
    angles = _intake_angles(d.intake_count)
    window = _radial_prism(_pointed_slot(d.intake_width_mm, b.floor_mm, b.floor_mm + d.intake_height_mm,
                                         top_only=True), 0.0, a.outer_r_mm + _OVERRUN_MM)
    for ang in angles:
        body = as_part(body - Pos(a.riser_x_mm, 0, 0) * Rot(0, 0, ang) * window)
    # outlet window in the chimney, along the glass
    outlet = _radial_prism(_pointed_slot(d.outlet_width_mm, *b.outlet_z_mm), 0.0, a.outer_r_mm + _OVERRUN_MM)
    body = as_part(body - Pos(a.riser_x_mm, 0, 0) * Rot(0, 0, b.outlet_dir_deg) * outlet)
    # front slots
    r0 = pr.front_r_mm - pr.wall_mm - _OVERRUN_MM
    slot = _radial_prism(_pointed_slot(s.width_mm, *s.z_mm), r0, pr.wall_mm + 2 * _OVERRUN_MM)
    for ang in s.angles_deg:
        body = as_part(body - Pos(pr.front_centre_x_mm, 0, 0) * Rot(0, 0, ang) * slot)
    return body, angles


def build_lid(pf: Profiles, d: Dimensions) -> tuple[Part, int]:
    b, s = d.body, d.slots
    z0 = b.body_mm - b.lid_mm
    lid = _prism(pf.lid, z0, b.lid_mm)
    # slots parallel to X, spaced along Y, inside the lid minus a solid margin
    bb = pf.lid.bounding_box()
    field = _offset_sketch(pf.lid, -s.lid_margin_mm)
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


__all__ = ["FilterResult", "Profiles", "build_body", "build_lid", "build_model", "build_template",
           "print_orientation", "profiles", "sponge_envelope", "vase_glass"]
