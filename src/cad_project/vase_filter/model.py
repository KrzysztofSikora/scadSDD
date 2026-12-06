"""Build123d geometry for "Mini filtr powietrzny do wazonu — kolumna przyścienna". Never exports or renders.

Vase coordinates (in use): Z = 0 on the inner glass bottom, origin on the
vase axis, the column on +X. Three part types stacked along Z:

* **foot** — closed bottom, full walls (sits in the substrate), riser intakes
  at the floor;
* **module** (× ``module_count``) — slotted front grille, riser through;
* **head** — outlet window at the water level, cap with the airline hole.

Every part is a lens-profile shell (back arc concentric with the glass,
convex front) with the airlift riser bridged to the inner front wall. Parts
join with a self-centring seat: a flat inner ledge + a 45° bevel over the
rest of the wall (the upper part's skirt sits in the lower part's funnel);
the riser stops ``riser_joint_gap`` short so only the shell carries the
load. The sponge (purchased, cut to the cavity) is not part of the model.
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
    loft,
)

from cad_project.geom_utils import as_part, check_single_valid_solid
from cad_project.vase_filter import parameters as p
from cad_project.vase_filter.parameters import Dimensions

_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)
_OVERRUN_MM = 1.0
_BRIDGE_OVERLAP_MM = 1.0      # riser bridge reaches into the front wall (boolean overlap, not a dimension)


@dataclass(frozen=True)
class Profiles:
    outer: Face                   # O — outer lens
    inner: Face                   # I — O offset −wall
    seat: Face                    # J — O offset −(wall − seat_flat): edge of the flat ledge
    cavity: Sketch                # I minus the riser and its bridge (sponge space)
    riser: Sketch                 # riser + bridge to the front wall (inside O)
    bore: Sketch


@dataclass(frozen=True)
class FilterResult:
    dimensions: Dimensions
    foot: Part                    # vase coordinates (in use)
    module: Part                  # vase coordinates, seat plane at Z = 0 (place at each seat)
    head: Part                    # vase coordinates, seat plane at Z = 0
    profiles: Profiles
    slot_angles_deg: tuple[float, ...]
    intake_angles_deg: tuple[float, ...]

    def module_at(self, k: int) -> Part:
        return as_part(Pos(0, 0, self.dimensions.stack.seat_z_mm[k]) * self.module)

    def head_in_place(self) -> Part:
        return as_part(Pos(0, 0, self.dimensions.stack.seat_z_mm[-1]) * self.head)

    def assembly(self) -> list[tuple[str, Part]]:
        n = self.dimensions.stack.module_count
        return ([("foot", self.foot)] + [(f"module_{k + 1}", self.module_at(k)) for k in range(n)]
                + [("head", self.head_in_place())])


def _offset(face: Face, d: float) -> Face:
    return Face(face.outer_wire().offset_2d(d, kind=Kind.ARC))


def profiles(d: Dimensions) -> Profiles:
    pr, r = d.profile, d.riser
    with BuildSketch() as s:
        Circle(pr.back_r_mm)
        with Locations((pr.front_centre_x_mm, 0)):
            Circle(pr.front_r_mm, mode=Mode.INTERSECT)
        fillet(s.vertices(), pr.corner_r_mm)
    outer = s.sketch.faces()[0]
    inner = _offset(outer, -pr.wall_mm)
    seat = _offset(outer, -pr.bevel_mm)
    x0 = pr.front_x_mm + pr.wall_mm - _BRIDGE_OVERLAP_MM
    with BuildSketch() as rs:
        with Locations((r.centre_x_mm, 0)):
            Circle(r.outer_r_mm)
        with Locations(((x0 + r.centre_x_mm) / 2, 0)):
            Rectangle(r.centre_x_mm - x0, 2 * r.outer_r_mm)
        insert(outer, mode=Mode.INTERSECT)
    riser = rs.sketch
    with BuildSketch() as cs:
        insert(inner)
        insert(riser, mode=Mode.SUBTRACT)
    with BuildSketch() as bs, Locations((r.centre_x_mm, 0)):
        Circle(r.bore_r_mm)
    return Profiles(outer, inner, seat, cs.sketch, riser, bs.sketch)


def _prism(sk: Face | Sketch, z0: float, h: float) -> Part:
    return as_part(Pos(0, 0, z0) * extrude(sk, h))


def _seat_funnel(pf: Profiles, d: Dimensions, z0: float) -> Part:
    """Solid from the ledge edge J at ``z0`` to the outer lens O at ``z0 + bevel`` (45°)."""
    return as_part(Pos(0, 0, z0) * loft([pf.seat, Pos(0, 0, d.profile.bevel_mm) * pf.outer], ruled=True))


def _shell(pf: Profiles, h: float) -> Part:
    return as_part(_prism(pf.outer, 0, h) - _prism(pf.cavity, -_OVERRUN_MM, h + 2 * _OVERRUN_MM)
                   - _prism(pf.bore, -_OVERRUN_MM, h + 2 * _OVERRUN_MM))


def _cut_top_seat(part: Part, pf: Profiles, d: Dimensions, h: float) -> Part:
    b = d.profile.bevel_mm
    part = as_part(part - _seat_funnel(pf, d, h - b) - _prism(pf.outer, h, _OVERRUN_MM))
    # the riser stops riser_joint_gap below the ledge — only the shell carries the next part
    return as_part(part - _prism(pf.inner, h - b - d.riser.joint_gap_mm, b + d.riser.joint_gap_mm + _OVERRUN_MM))


def _add_skirt(part: Part, pf: Profiles, d: Dimensions) -> Part:
    b = d.profile.bevel_mm
    skirt = (_seat_funnel(pf, d, -b) - _prism(pf.cavity, -b - _OVERRUN_MM, b + 2 * _OVERRUN_MM)
             - _prism(pf.bore, -b - _OVERRUN_MM, b + 2 * _OVERRUN_MM))
    return as_part(part + skirt)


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


def _slot_cutters(d: Dimensions) -> list[Part]:
    pr, s = d.profile, d.slots
    r0 = pr.front_r_mm - pr.wall_mm - _OVERRUN_MM
    base = _radial_prism(_pointed_slot(s.width_mm, s.margin_mm, d.stack.module_mm - s.margin_mm), r0,
                         pr.wall_mm + 2 * _OVERRUN_MM)
    return [as_part(Pos(pr.front_centre_x_mm, 0, 0) * Rot(0, 0, a) * base) for a in s.angles_deg]


def _intake_angles(n: int) -> tuple[float, ...]:
    return {1: (0.0,), 2: (90.0, -90.0), 3: (0.0, 90.0, -90.0)}[n]


def build_foot(pf: Profiles, d: Dimensions) -> tuple[Part, tuple[float, ...]]:
    st, r = d.stack, d.riser
    foot = as_part(_shell(pf, st.foot_mm) + _prism(pf.outer, 0, st.floor_mm))
    foot = _cut_top_seat(foot, pf, d, st.foot_mm)
    angles = _intake_angles(d.intake_count)
    window = _radial_prism(_pointed_slot(d.intake_width_mm, st.floor_mm, st.floor_mm + d.intake_height_mm,
                                         top_only=True), 0.0, r.outer_r_mm + _OVERRUN_MM)
    for a in angles:
        foot = as_part(foot - Pos(r.centre_x_mm, 0, 0) * Rot(0, 0, a) * window)
    return foot, angles


def build_module(pf: Profiles, d: Dimensions) -> Part:
    h = d.stack.module_mm
    module = _add_skirt(_cut_top_seat(_shell(pf, h), pf, d, h), pf, d)
    for c in _slot_cutters(d):
        module = as_part(module - c)
    return module


def build_head(pf: Profiles, d: Dimensions) -> Part:
    st, r, pr = d.stack, d.riser, d.profile
    h, ch = st.head_mm, st.top_chamfer_mm
    head = as_part(_shell(pf, h) + _prism(pf.outer, h - st.cap_mm, st.cap_mm))
    head = _add_skirt(head, pf, d)
    top_edge = (_prism(pf.outer, -pr.bevel_mm - _OVERRUN_MM, h - ch + pr.bevel_mm + _OVERRUN_MM)
                + Pos(0, 0, h - ch) * loft([pf.outer, Pos(0, 0, ch) * _offset(pf.outer, -ch)], ruled=True))
    head = as_part(head & top_edge)
    head = as_part(head - Pos(r.centre_x_mm, 0, h - st.cap_mm - _OVERRUN_MM)
                   * Cylinder(r.airline_hole_d_mm / 2, st.cap_mm + 2 * _OVERRUN_MM, align=_BOTTOM))
    z0, z1 = (z - st.seat_z_mm[-1] for z in st.outlet_z_mm)
    x0 = pr.front_x_mm - _OVERRUN_MM
    head = as_part(head - _radial_prism(_pointed_slot(d.outlet_width_mm, z0, z1), x0, r.centre_x_mm - x0))
    return head


def build_model() -> FilterResult:
    d = p.derive_dimensions()
    pf = profiles(d)
    foot, intakes = build_foot(pf, d)
    module = build_module(pf, d)
    head = build_head(pf, d)
    for name, part in (("foot", foot), ("module", module), ("head", head)):
        check_single_valid_solid(part, name)
    return FilterResult(d, foot, module, head, pf, d.slots.angles_deg, intakes)


def print_orientation(r: FilterResult) -> dict[str, Part]:
    """Parts as printed, centred on the origin: foot and module upright, head cap on the bed."""
    out: dict[str, Part] = {}
    for name, part in (("foot", r.foot), ("module", r.module), ("head", as_part(Rot(180, 0, 0) * r.head))):
        bb = part.bounding_box()
        out[name] = as_part(Pos(-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z) * part)
    return out


def vase_glass(d: Dimensions, inner_r: float | None = None, height: float | None = None,
               with_bottom: bool = True) -> Part:
    """Glass tube + bottom plate in vase coordinates (``inner_r`` moves only the inner face)."""
    ri = d.vase_inner_r_mm if inner_r is None else inner_r
    h = d.vase_height_mm if height is None else height
    wall = p.value("vase_wall_thickness")
    ro = d.vase_inner_r_mm + wall
    tube = Cylinder(ro, h, align=_BOTTOM) - Cylinder(ri, h, align=_BOTTOM)
    bottom = Pos(0, 0, -wall) * Cylinder(ro, wall, align=_BOTTOM)
    return as_part(tube + bottom) if with_bottom else as_part(tube)


def sponge_envelope(r: FilterResult) -> Part:
    """The sponge space (cavity) from the foot floor to the head seat — what the user cuts."""
    st = r.dimensions.stack
    return _prism(r.profiles.cavity, st.floor_mm, st.seat_z_mm[-1] - st.floor_mm)


__all__ = ["FilterResult", "Profiles", "build_foot", "build_head", "build_model", "build_module", "print_orientation",
           "profiles", "sponge_envelope", "vase_glass"]
