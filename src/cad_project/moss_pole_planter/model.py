"""Build123d geometry for "Doniczka z tyczką mchową — system skręcany". Never exports or renders.

Parts (Z up): cover (closed floor, 45° seat) and insert hanging in it — both
in assembly coordinates; pole segment (×N), reservoir (funnel floor with drip
holes) in print orientation; lid (printed upside down). The insert's central
column is the pole socket and reaches into the water in the cover. Every
joint uses one thread: external on a spigot at the bottom of a part, internal
(the external profile offset by the clearance) at the top of the part below /
in the insert socket — see specs/moss-pole-planter/spec.md.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from bd_warehouse.thread import Thread
from build123d import (
    Align,
    Box,
    Cylinder,
    Edge,
    Face,
    Part,
    Plane,
    Polygon,
    Pos,
    Rot,
    Solid,
    Vector,
    VectorLike,
    Wire,
    extrude,
)

from cad_project.geom_utils import (
    as_part,
    check_single_valid_solid,
    revolve_profile,
    safe_fuse,
)
from cad_project.moss_pole_planter import parameters as p
from cad_project.moss_pole_planter.parameters import Dimensions, ThreadDims

_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)
_THREAD_INTERFERENCE_MM = 0.2  # bd_warehouse rectangle below the root (into the core) for a clean fuse
#: spigot surface / cutter core sit this much past the thread roots so the booleans
#: leave no coincident sliver faces (occt-pitfalls); well inside the clearance tolerance
_SPIGOT_OVERLAP_MM = 0.02


@dataclass(frozen=True)
class PartFeatures:
    name: str
    male_thread: bool
    female_thread: bool
    female_origin_z_mm: float | None   # local Z where the internal helix starts (angle 0)
    window_count: int = 0
    drip_hole_count: int = 0
    vent_hole_count: int = 0
    floor_slot_count: int = 0
    wick_slot_count: int = 0
    bottom_slot_count: int = 0
    fill_tube: bool = False
    sieve_hole_count: int = 0


@dataclass(frozen=True)
class BuiltPart:
    part: Part
    features: PartFeatures


@dataclass(frozen=True)
class Placement:
    name: str
    z_mm: float
    angle_deg: float


@dataclass(frozen=True)
class PlanterResult:
    dimensions: Dimensions
    cover: BuiltPart
    insert: BuiltPart
    stem: BuiltPart                     # underground stem (REQ-022)
    sieve: BuiltPart                    # drop-in sieve at the soil surface (REQ-021)
    segment: BuiltPart
    reservoir: BuiltPart
    lid: BuiltPart
    placements: tuple[Placement, ...]   # assembly stack, bottom to top

    def assembled(self) -> list[tuple[str, Part]]:
        parts = {"cover": self.cover, "insert": self.insert, "stem": self.stem,
                 "sieve": self.sieve, "reservoir": self.reservoir, "lid": self.lid}
        out = []
        for pl in self.placements:
            src = self.segment if pl.name.startswith("segment") else parts[pl.name]
            out.append((pl.name, as_part(Pos(0, 0, pl.z_mm) * Rot(0, 0, pl.angle_deg) * src.part)))
        return out


# --- thread helpers ---------------------------------------------------------

def male_thread(t: ThreadDims, z0: float = 0.0) -> Part:
    th = Thread(apex_radius=t.male_apex_r_mm, apex_width=t.apex_width_mm,
                root_radius=t.male_root_r_mm, root_width=t.root_width_mm, pitch=t.pitch_mm,
                length=t.engagement_mm, end_finishes=("fade", "fade"))
    return as_part(Pos(0, 0, z0) * th)


def female_cutter(t: ThreadDims, z_start: float, length: float) -> tuple[Part, float]:
    """Tool that cuts the internal thread over [z_start, z_start + length].

    Returns the tool and the Z of its helix origin (angle 0), a whole number
    of pitches below ``z_start``.
    """
    origin = z_start - t.pitch_mm
    total = length + 2 * t.pitch_mm
    th = Thread(apex_radius=t.female_root_r_mm, apex_width=t.apex_width_mm,
                root_radius=t.female_bore_r_mm,  # root_width applies here: exact offset profile
                root_width=t.root_width_mm, interference=_THREAD_INTERFERENCE_MM, pitch=t.pitch_mm, length=total,
                end_finishes=("raw", "raw"))
    core = Cylinder(t.female_bore_r_mm + _SPIGOT_OVERLAP_MM, total, align=_BOTTOM)  # no coincident faces
    return as_part(Pos(0, 0, origin) * (as_part(th) + core)), origin


# --- parts ------------------------------------------------------------------

def tube_profile(d: Dimensions, length: float) -> list[tuple[float, float]]:
    """(r, z) outline of a pole tube: threaded spigot below, socket on top."""
    t = d.thread
    E, sh = t.engagement_mm, d.shoulder_mm
    R, Ri, bore = d.pole_r_mm, d.pole_inner_r_mm, d.spigot_bore_r_mm
    rf, lead = t.female_bore_r_mm, p.LEAD_IN_MM
    f0 = length - t.female_length_mm
    rs = t.male_root_r_mm + _SPIGOT_OVERLAP_MM
    return [(bore, 0), (rs, 0), (rs, E), (R, E + sh), (R, length),
            (rf + lead, length), (rf, length - lead), (rf, f0), (Ri, f0 - (Ri - rf)),
            (Ri, E + sh), (bore, E)]


def _tube(d: Dimensions, length: float) -> tuple[Part, float]:
    t = d.thread
    body = revolve_profile(tube_profile(d, length))
    z_start = length - t.female_length_mm
    cutter, origin = female_cutter(t, z_start, t.female_length_mm)
    body = as_part(body - cutter)
    body = safe_fuse([body, male_thread(t)])
    return body, origin


def _leaf_cutter(d: Dimensions) -> Part:
    """Radial prism of the leaf outline (REQ-023). On Plane.YZ the local x is the
    world Y = the tangential direction seen from outside the pole."""
    n = p.LEAF_SIDE_POINTS
    pts = [Vector(u, v, 0) for u, v in p.leaf_outline(d.window_length_mm, d.window_width_mm,
                                                       d.window_tilt_deg, n)]
    # smooth outline (few faces => fast booleans): spline sides meeting at the tip, arc base
    right, left, base = pts[: n + 1], pts[n: 2 * n + 1], pts[2 * n:] + [pts[0]]
    wire = Wire([Edge.make_spline(list[VectorLike](right)), Edge.make_spline(list[VectorLike](left)),
                 Edge.make_three_point_arc(base[0], base[len(base) // 2], base[-1])])
    depth = d.wall_mm + 4.0
    face = Plane.YZ.offset(d.pole_r_mm - depth + 1.0) * Face(wire)
    return as_part(extrude(face, amount=depth, dir=(1, 0, 0)))


def segment_window_positions(d: Dimensions) -> list[tuple[float, float]]:
    """(angle°, segment-local z) of every leaf window centre, rows staggered by half a pitch."""
    z0, _ = d.window_z_range_mm
    return [(360.0 * (k + (0.5 if row % 2 else 0.0)) / d.windows_per_row,
             z0 + row * d.window_row_pitch_mm)
            for row in range(d.window_rows) for k in range(d.windows_per_row)]


def _window_cutters(d: Dimensions) -> list[Part]:
    proto = _leaf_cutter(d)
    return [as_part(Pos(0, 0, z) * Rot(0, 0, a) * proto) for a, z in segment_window_positions(d)]


def build_segment(d: Dimensions) -> BuiltPart:
    body, origin = _tube(d, d.segment_length_mm)
    cutters = _window_cutters(d)
    body = as_part(body.cut(*cutters))
    check_single_valid_solid(body, "segment")
    return BuiltPart(body, PartFeatures("segment", True, True, origin, window_count=len(cutters)))


def stem_outer_profile(d: Dimensions) -> list[tuple[float, float]]:
    """(r, z) outer outline of the stem, stem-local (closed to the axis)."""
    t, st = d.thread, d.stem
    rs = t.male_root_r_mm + _SPIGOT_OVERLAP_MM
    E, R = t.engagement_mm, d.pole_r_mm
    return [(0, 0), (rs, 0), (rs, E), (R, E + d.shoulder_mm), (st.outer_r_mm, st.narrow_end_z_mm),
            (st.outer_r_mm, st.widen_start_z_mm), (R, st.widen_end_z_mm), (R, st.length_mm),
            (0, st.length_mm)]


def stem_inner_profile(d: Dimensions) -> list[tuple[float, float]]:
    t, st = d.thread, d.stem
    rf, lead, bore = t.female_bore_r_mm, p.LEAD_IN_MM, d.spigot_bore_r_mm
    ri, L = st.inner_r_mm, st.length_mm
    return [(0, -1), (bore, -1), (bore, st.inner_narrow_start_z_mm),
            (ri, st.inner_narrow_start_z_mm + (bore - ri)), (ri, st.inner_cone_bottom_z_mm),
            (rf, st.seat_top_z_mm), (rf, L - lead), (rf + lead, L), (rf + lead, L + 1), (0, L + 1)]


def build_stem(d: Dimensions) -> BuiltPart:
    """Underground stem (REQ-022, REQ-024): threaded into the insert socket, narrow
    and solid-walled in the soil (no openings), widening to the pole under the
    soil surface, socket on top."""
    t, st = d.thread, d.stem
    body = as_part(revolve_profile(stem_outer_profile(d)) - revolve_profile(stem_inner_profile(d)))
    cutter, origin = female_cutter(t, st.thread_start_z_mm, t.female_length_mm)
    body = as_part(body - (cutter & (Pos(0, 0, st.thread_start_z_mm)
                                     * Cylinder(d.pole_r_mm + 1, st.length_mm, align=_BOTTOM))))
    body = safe_fuse([body, male_thread(t)])
    check_single_valid_solid(body, "stem")
    return BuiltPart(body, PartFeatures("stem", True, True, origin, window_count=0))


def build_sieve(d: Dimensions) -> BuiltPart:
    """Flat drop-in sieve (REQ-021), printed flat; local Z = 0 at its underside."""
    st = d.stem
    body = Cylinder(st.sieve_r_mm, st.sieve_thickness_mm, align=_BOTTOM)
    holes = [Pos(x, y, -1) * Cylinder(st.sieve_hole_d_mm / 2, st.sieve_thickness_mm + 2, align=_BOTTOM)
             for x, y in st.sieve_holes]
    body = as_part(body.cut(*holes))
    check_single_valid_solid(body, "sieve")
    return BuiltPart(body, PartFeatures("sieve", False, False, None,
                                        sieve_hole_count=len(st.sieve_holes)))


def drip_positions(d: Dimensions) -> list[tuple[float, float]]:
    pts = [(0.0, 0.0)]
    n = d.drip_hole_count - 1
    for k in range(n):
        a = 2 * math.pi * k / max(n, 1)
        pts.append((p.DRIP_RING_RADIUS_MM * math.cos(a), p.DRIP_RING_RADIUS_MM * math.sin(a)))
    return pts[: d.drip_hole_count]


def reservoir_funnel_profile(d: Dimensions) -> list[tuple[float, float]]:
    """(r, z) of the apex-down funnel floor of the reservoir (0.5 mm into the wall for the fuse)."""
    fa, Ri, w = d.funnel_apex_z_mm, d.pole_inner_r_mm, d.wall_mm
    e = 0.5
    return [(0, fa), (Ri + e, fa + Ri + e), (Ri + e, fa + Ri + e + w * math.sqrt(2)),
            (0, fa + w * math.sqrt(2))]


def build_reservoir(d: Dimensions) -> BuiltPart:
    body, origin = _tube(d, d.reservoir_length_mm)
    fa = d.funnel_apex_z_mm
    body = safe_fuse([body, revolve_profile(reservoir_funnel_profile(d))])
    for x, y in drip_positions(d):
        body = as_part(body - Pos(x, y, fa - 5) * Cylinder(d.drip_hole_d_mm / 2, 40, align=_BOTTOM))
    check_single_valid_solid(body, "reservoir")
    return BuiltPart(body, PartFeatures("reservoir", True, True, origin,
                                        drip_hole_count=len(drip_positions(d))))


def lid_vent_position(d: Dimensions) -> tuple[float, float]:
    return (d.spigot_bore_r_mm / 2, 0.0)


def lid_height(d: Dimensions) -> float:
    return d.thread.engagement_mm + d.shoulder_mm + d.lid_thickness_mm


def lid_profile(d: Dimensions) -> list[tuple[float, float]]:
    t = d.thread
    E, sh, R, bore = t.engagement_mm, d.shoulder_mm, d.pole_r_mm, d.spigot_bore_r_mm
    top = lid_height(d)
    rs = t.male_root_r_mm + _SPIGOT_OVERLAP_MM
    return [(bore, 0), (rs, 0), (rs, E), (R, E + sh), (R, top), (0, top), (0, E + sh), (bore, E)]


def build_lid(d: Dimensions) -> BuiltPart:
    """Lid in use orientation (spigot down, Z=0 at the spigot end)."""
    t = d.thread
    top = lid_height(d)
    body = safe_fuse([revolve_profile(lid_profile(d)), male_thread(t)])
    vx, vy = lid_vent_position(d)
    body = as_part(body - Pos(vx, vy, -1) * Cylinder(d.vent_hole_d_mm / 2, top + 2, align=_BOTTOM))
    check_single_valid_solid(body, "lid")
    return BuiltPart(body, PartFeatures("lid", True, False, None, vent_hole_count=1))


def lid_print_oriented(lid: Part) -> Part:
    top = lid.bounding_box().max.Z
    return as_part(Pos(0, 0, top) * Rot(180, 0, 0) * lid)


# --- cover + hanging insert (assembly coordinates) ----------------------------

_TWIST_SECTIONS = 24        # loft sections over the cover height
_TWIST_POINTS = 240         # samples per section (periodic spline)


def twist_rib_offset(d: Dimensions, theta: float, z: float) -> float:
    """Radial height of the twist relief above the base cone at (θ, z): 0 in
    the valleys (base cone = plain cover wall), ``twist_rib_height`` on the crests."""
    c = d.cover
    phi = math.radians(c.twist_angle_deg) * z / c.height_mm
    return c.twist_rib_height_mm * (1 + math.cos(c.twist_rib_count * (theta - phi))) / 2


def _twist_skin(d: Dimensions) -> Part:
    c = d.cover
    wires = []
    for i in range(_TWIST_SECTIONS + 1):
        z = c.height_mm * i / _TWIST_SECTIONS
        base = c.bottom_r_mm + c.lean * z
        pts: list[VectorLike] = []
        for k in range(_TWIST_POINTS):
            th = 2 * math.pi * k / _TWIST_POINTS
            r = base + twist_rib_offset(d, th, z)
            pts.append(Vector(r * math.cos(th), r * math.sin(th), z))
        wires.append(Wire(Edge.make_spline(pts, periodic=True)))
    return as_part(Solid.make_loft(wires, ruled=False))


def build_cover(d: Dimensions) -> BuiltPart:
    """Outer twist cover (REQ-019/020): lofted skin with spiral ribs minus the
    unchanged interior — closed floor (REQ-011) and 45° seat at the rim."""
    body = as_part(_twist_skin(d) - plain_cover_interior(d))
    check_single_valid_solid(body, "cover")
    return BuiltPart(body, PartFeatures("cover", False, False, None))


def plain_cover_interior(d: Dimensions) -> Part:
    """The cover's interior as a solid (identical for every cover look)."""
    return revolve_profile(cover_interior_profile(d))


def cover_interior_profile(d: Dimensions) -> list[tuple[float, float]]:
    c = d.cover
    H, fc = c.height_mm, c.floor_mm
    # inner 45° seat line r = seat_r − (H − z) meets the inner wall at z_c
    z_c = (c.bottom_r_mm - c.wall_mm - c.seat_r_mm + H) / (1 - c.lean)
    return [(0, fc), (c.cover_inner_r(fc), fc), (c.cover_inner_r(z_c), z_c),
            (c.seat_r_mm, H), (c.seat_r_mm, H + 1), (0, H + 1)]


def _below_cone_profile(d: Dimensions, z0: float) -> list[tuple[float, float]]:
    c = d.cover
    m = math.tan(math.radians(c.soil_slope_deg))
    r_c = c.column_r_mm
    r_big, z_bot = c.seat_r_mm + 5.0, c.column_bottom_z_mm - 5.0
    return [(0, z_bot), (r_big, z_bot), (r_big, z0 + m * (r_big - r_c)), (0, z0 - m * r_c)]


def below_funnel_underside_profile(d: Dimensions) -> list[tuple[float, float]]:
    """Region below the smooth funnel underside (cone through the water level
    at the column, as planter v5.1.0 — printed on slicer supports, REQ-017)."""
    return _below_cone_profile(d, d.cover.cup_z_mm)


def below_soil_cone_profile(d: Dimensions) -> list[tuple[float, float]]:
    """Region below the smooth soil-side funnel cone (REQ-016)."""
    return _below_cone_profile(d, d.cover.socket_top_z_mm)


def below_funnel_underside(d: Dimensions) -> Part:
    return revolve_profile(below_funnel_underside_profile(d))


def below_soil_cone(d: Dimensions) -> Part:
    return revolve_profile(below_soil_cone_profile(d))


def bottom_slot_offsets(d: Dimensions) -> list[float]:
    """Y offsets of the parallel slots in the column bottom plate (inside the bore)."""
    c = d.cover
    limit = d.pole_inner_r_mm - 1.5 * c.bottom_slot_width_mm
    n = int(limit // c.bottom_slot_pitch_mm)
    return [k * c.bottom_slot_pitch_mm for k in range(-n, n + 1)]


def floor_slot_angles(d: Dimensions) -> list[float]:
    """Funnel slots: evenly spread from 0° (deg)."""
    n = d.cover.floor_slot_count
    return [360.0 * j / n for j in range(n)]


def wick_slot_z(d: Dimensions) -> float:
    c = d.cover
    return c.column_bottom_z_mm + c.bottom_thickness_mm + 1.0 + c.wick_slot_height_mm / 2


def insert_envelope_profile(d: Dimensions) -> list[tuple[float, float]]:
    c = d.cover
    z_cb, z_top = c.column_bottom_z_mm, c.height_mm + c.rim_height_mm
    return [(0, z_cb), (c.insert_outer_r(z_cb), z_cb),
            (c.insert_outer_r(c.seat_start_z_mm), c.seat_start_z_mm),
            (c.seat_r_mm, c.height_mm), (c.seat_r_mm, z_top), (0, z_top)]


def insert_sleeve_profile(d: Dimensions) -> list[tuple[float, float]]:
    c = d.cover
    z_cb, z_top = c.column_bottom_z_mm, c.height_mm + c.rim_height_mm
    return [(0, z_cb - 1), (c.insert_inner_r(z_cb - 1), z_cb - 1),
            (c.insert_inner_r(z_top + 1), z_top + 1), (0, z_top + 1)]


def insert_bore_profile(d: Dimensions) -> list[tuple[float, float]]:
    """Column bore: slotted bottom plate, bore = pole inner radius, 45° ramp, thread zone."""
    c, t = d.cover, d.thread
    top = c.socket_top_z_mm
    Ri, rf, lead = d.pole_inner_r_mm, t.female_bore_r_mm, p.LEAD_IN_MM
    f0 = top - t.female_length_mm
    z_plate = c.column_bottom_z_mm + c.bottom_thickness_mm
    return [(0, z_plate), (Ri, z_plate), (Ri, f0 - (Ri - rf)), (rf, f0),
            (rf, top - lead), (rf + lead, top), (rf + lead, top + 1), (0, top + 1)]


def build_insert(d: Dimensions) -> BuiltPart:
    """Insert hanging on the cover seat: smooth funnel, central column = pole socket."""
    c, t = d.cover, d.thread
    H, rim = c.height_mm, c.rim_height_mm
    r_c, z_cb, top = c.column_r_mm, c.column_bottom_z_mm, c.socket_top_z_mm
    z_top = H + rim
    envelope = revolve_profile(insert_envelope_profile(d))
    shell = as_part(envelope - below_funnel_underside(d))
    sleeve = revolve_profile(insert_sleeve_profile(d))
    cavity = as_part(sleeve - below_soil_cone(d))
    body = as_part(shell - cavity)
    body = as_part(body - Pos(0, 0, top) * Cylinder(r_c, z_top, align=_BOTTOM))
    body = safe_fuse([body, Pos(0, 0, z_cb) * Cylinder(r_c, top - z_cb, align=_BOTTOM)])
    # column bore: slotted bottom plate, bore = pole inner radius, 45° ramp, thread zone
    Ri = d.pole_inner_r_mm
    f0 = top - t.female_length_mm
    z_plate = z_cb + c.bottom_thickness_mm
    bore = revolve_profile(insert_bore_profile(d))
    body = as_part(body - bore)
    cutter, origin = female_cutter(t, f0, t.female_length_mm)
    body = as_part(body - (cutter & (Pos(0, 0, z_plate + 0.5) * Cylinder(r_c - 0.5, top, align=_BOTTOM))))
    cutters: list[Part] = []
    # parallel slots in the bottom plate (rests on the bed when printing)
    disc = Pos(0, 0, z_cb - 1) * Cylinder(Ri, c.bottom_thickness_mm + 1.5, align=_BOTTOM)
    for y in bottom_slot_offsets(d):
        cutters.append(as_part(Pos(0, y, z_cb - 1) * Box(2 * r_c, c.bottom_slot_width_mm,
                                                          c.bottom_thickness_mm + 1.5,
                                                          align=_BOTTOM) & disc))
    # rhombic slots in the column wall, in the water zone
    hw, hh = c.wick_slot_width_mm / 2, c.wick_slot_height_mm / 2
    rhombus = as_part(extrude(Plane.YZ * Polygon((0, -hh), (hw, 0), (0, hh), (-hw, 0), align=None),
                              amount=r_c + 1, dir=(1, 0, 0)))
    zs = wick_slot_z(d)
    cutters += [as_part(Pos(0, 0, zs) * Rot(0, 0, (k + 0.5) * 360.0 / c.wick_slot_count) * rhombus)
                for k in range(c.wick_slot_count)]
    # vertical radial slots through the funnel (drain to the cover)
    r1 = r_c + c.floor_slot_inner_offset_mm
    L = c.floor_slot_length_mm
    m = math.tan(math.radians(c.soil_slope_deg))
    z0 = c.cup_z_mm - 5.0
    prism = Pos(r1 + L / 2, 0, z0) * Box(L, c.floor_slot_width_mm,
                                         top + m * (r1 + L - r_c) + 2 - z0, align=_BOTTOM)
    cutters += [as_part(Rot(0, 0, a) * prism) for a in floor_slot_angles(d)]
    # finger notches in the collar (arcs of horizontal radial cylinders: face up)
    half_w, depth = c.grip_notch_width_mm / 2, c.grip_notch_depth_mm
    notch_r = (half_w ** 2 + depth ** 2) / (2 * depth)
    r_mid = (c.insert_inner_r(z_top) + c.seat_r_mm) / 2
    notch = Pos(r_mid, 0, z_top - depth + notch_r) * (
        Rot(0, 90, 0) * Cylinder(notch_r, c.seat_r_mm - c.insert_inner_r(z_top) + 4))
    cutters += [as_part(Rot(0, 0, a) * notch) for a in (90.0, 270.0)]
    body = as_part(body.cut(*cutters))
    check_single_valid_solid(body, "insert")
    return BuiltPart(body, PartFeatures(
        "insert", False, True, origin, floor_slot_count=len(floor_slot_angles(d)),
        wick_slot_count=c.wick_slot_count, bottom_slot_count=len(bottom_slot_offsets(d)),
        fill_tube=False))


def insert_print_oriented(insert: Part) -> Part:
    """Insert standing on its column bottom plate."""
    return as_part(Pos(0, 0, -insert.bounding_box().min.Z) * insert)


# --- assembly ---------------------------------------------------------------

def _stack(d: Dimensions, insert: BuiltPart, stem: BuiltPart, segment: BuiltPart,
           reservoir: BuiltPart) -> tuple[Placement, ...]:
    t = d.thread
    P = t.pitch_mm
    out = [Placement("cover", 0.0, 0.0), Placement("insert", 0.0, 0.0)]
    rim = d.cover.socket_top_z_mm
    below_origin = insert.features.female_origin_z_mm or 0.0
    below_angle = 0.0
    names = ["stem"] + [f"segment-{i + 1}" for i in range(d.segment_count)] + ["reservoir", "lid"]
    lengths = {"stem": d.stem.length_mm, "reservoir": d.reservoir_length_mm}
    origins = {"stem": stem.features.female_origin_z_mm,
               "reservoir": reservoir.features.female_origin_z_mm}
    for name in names:
        z = rim - t.insertion_mm
        # male helix starts at local z = 0; match the internal helix below
        angle = (below_angle + 360.0 * (z - below_origin) / P) % 360.0
        out.append(Placement(name, z, angle))
        if name == "stem":   # the sieve drops in and rests on the stem seat cone
            out.append(Placement("sieve", z + d.stem.sieve_z_mm, 0.0))
        if name == "lid":
            break
        length = lengths.get(name, d.segment_length_mm)
        origin = origins.get(name, segment.features.female_origin_z_mm) or 0.0
        rim = z + length
        below_origin, below_angle = z + origin, angle
    return tuple(out)


def build_model() -> PlanterResult:
    d = p.derive_dimensions()
    insert = build_insert(d)
    stem = build_stem(d)
    segment = build_segment(d)
    reservoir = build_reservoir(d)
    return PlanterResult(
        dimensions=d, cover=build_cover(d), insert=insert, stem=stem, sieve=build_sieve(d),
        segment=segment, reservoir=reservoir, lid=build_lid(d),
        placements=_stack(d, insert, stem, segment, reservoir),
    )


__all__ = ["PlanterResult", "build_model", "drip_positions", "insert_print_oriented",
           "lid_print_oriented"]
