"""Build123d geometry for "Doniczka z tyczką mchową — system skręcany". Never exports or renders.

Parts (each modelled with Z up; all but the lid already in print orientation):
pot (with a threaded socket in the floor), saucer, pole segment (×N),
reservoir (funnel floor with drip holes), lid (printed upside down).
Every joint uses one thread: external on a spigot at the bottom of a part,
internal (cut with the external profile offset by the clearance) at the top
of the part below / in the pot socket — see specs/moss-pole-planter/spec.md.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from bd_warehouse.thread import Thread
from build123d import (
    Align,
    Box,
    Cylinder,
    Part,
    Plane,
    Polygon,
    Pos,
    Rot,
    extrude,
)

from cad_project.geom_utils import as_part, check_single_valid_solid, revolve_profile, safe_fuse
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
    drain_hole_count: int = 0
    vent_hole_count: int = 0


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
    pot: BuiltPart
    saucer: BuiltPart
    segment: BuiltPart
    reservoir: BuiltPart
    lid: BuiltPart
    placements: tuple[Placement, ...]   # assembly stack, bottom to top

    def assembled(self) -> list[tuple[str, Part]]:
        parts = {"pot": self.pot, "saucer": self.saucer, "reservoir": self.reservoir,
                 "lid": self.lid}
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

def _tube_profile(d: Dimensions, length: float) -> list[tuple[float, float]]:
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
    body = revolve_profile(_tube_profile(d, length))
    z_start = length - t.female_length_mm
    cutter, origin = female_cutter(t, z_start, t.female_length_mm)
    body = as_part(body - cutter)
    body = safe_fuse([body, male_thread(t)])
    return body, origin


def _window_cutters(d: Dimensions) -> list[Part]:
    s = d.window_size_mm
    rhombus = Polygon((0, -s / 2), (s / 2, 0), (0, s / 2), (-s / 2, 0), align=None)
    depth = d.wall_mm + 4.0
    proto = as_part(extrude(Plane.YZ.offset(d.pole_r_mm - depth + 1.0) * rhombus, amount=depth,
                            dir=(1, 0, 0)))
    z0, _ = d.window_z_range_mm
    out = []
    for row in range(d.window_rows):
        z = z0 + row * d.window_row_pitch_mm
        offset = 0.5 if row % 2 else 0.0
        for k in range(d.windows_per_row):
            ang = 360.0 * (k + offset) / d.windows_per_row
            out.append(as_part(Pos(0, 0, z) * Rot(0, 0, ang) * proto))
    return out


def build_segment(d: Dimensions) -> BuiltPart:
    body, origin = _tube(d, d.segment_length_mm)
    cutters = _window_cutters(d)
    body = as_part(body.cut(*cutters))
    check_single_valid_solid(body, "segment")
    return BuiltPart(body, PartFeatures("segment", True, True, origin, window_count=len(cutters)))


def drip_positions(d: Dimensions) -> list[tuple[float, float]]:
    pts = [(0.0, 0.0)]
    n = d.drip_hole_count - 1
    for k in range(n):
        a = 2 * math.pi * k / max(n, 1)
        pts.append((p.DRIP_RING_RADIUS_MM * math.cos(a), p.DRIP_RING_RADIUS_MM * math.sin(a)))
    return pts[: d.drip_hole_count]


def build_reservoir(d: Dimensions) -> BuiltPart:
    body, origin = _tube(d, d.reservoir_length_mm)
    fa, Ri, w = d.funnel_apex_z_mm, d.pole_inner_r_mm, d.wall_mm
    e = 0.5  # into the wall for a clean fuse
    funnel = revolve_profile([(0, fa), (Ri + e, fa + Ri + e), (Ri + e, fa + Ri + e + w * math.sqrt(2)),
                              (0, fa + w * math.sqrt(2))])
    body = safe_fuse([body, funnel])
    for x, y in drip_positions(d):
        body = as_part(body - Pos(x, y, fa - 5) * Cylinder(d.drip_hole_d_mm / 2, 40, align=_BOTTOM))
    check_single_valid_solid(body, "reservoir")
    return BuiltPart(body, PartFeatures("reservoir", True, True, origin,
                                        drip_hole_count=len(drip_positions(d))))


def lid_vent_position(d: Dimensions) -> tuple[float, float]:
    return (d.spigot_bore_r_mm / 2, 0.0)


def build_lid(d: Dimensions) -> BuiltPart:
    """Lid in use orientation (spigot down, Z=0 at the spigot end)."""
    t = d.thread
    E, sh, R, bore = t.engagement_mm, d.shoulder_mm, d.pole_r_mm, d.spigot_bore_r_mm
    top = E + sh + d.lid_thickness_mm
    rs = t.male_root_r_mm + _SPIGOT_OVERLAP_MM
    body = revolve_profile([(bore, 0), (rs, 0), (rs, E), (R, E + sh),
                            (R, top), (0, top), (0, E + sh), (bore, E)])
    body = safe_fuse([body, male_thread(t)])
    vx, vy = lid_vent_position(d)
    body = as_part(body - Pos(vx, vy, -1) * Cylinder(d.vent_hole_d_mm / 2, top + 2, align=_BOTTOM))
    check_single_valid_solid(body, "lid")
    return BuiltPart(body, PartFeatures("lid", True, False, None, vent_hole_count=1))


def lid_print_oriented(lid: Part) -> Part:
    top = lid.bounding_box().max.Z
    return as_part(Pos(0, 0, top) * Rot(180, 0, 0) * lid)


def drain_positions(d: Dimensions) -> list[tuple[float, float]]:
    """Centre hole (inside the socket) + ``drain_hole_count`` on the drain circle."""
    n, r = d.drain_hole_count, d.drain_hole_r_mm
    return [(0.0, 0.0)] + [(r * math.cos(2 * math.pi * (k + 0.5) / n),
                            r * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]


def build_pot(d: Dimensions) -> BuiltPart:
    t = d.thread
    Rb, Rt, H, w, f = d.pot_bottom_r_mm, d.pot_top_r_mm, d.pot_height_mm, d.pot_wall_mm, d.pot_floor_mm
    lean = (Rt - Rb) / H
    shell = revolve_profile([(0, 0), (Rb, 0), (Rt, H), (Rt - w, H), (Rb - w + lean * f, f), (0, f)])
    so, sh_h = d.socket_outer_r_mm, d.socket_height_mm
    rf, lead = t.female_bore_r_mm, p.LEAD_IN_MM
    top = f + sh_h
    boss = revolve_profile([(rf, f - 0.5), (so, f - 0.5), (so, top), (rf + lead, top),
                            (rf, top - lead)])
    body = safe_fuse([shell, boss])
    z_start = top - t.female_length_mm
    cutter, origin = female_cutter(t, z_start, t.female_length_mm)
    # the cutter's core must not cut the floor below the socket
    body = as_part(body - (cutter & (Pos(0, 0, f) * Cylinder(so + 1, top, align=_BOTTOM))))
    holes = [as_part(Pos(x, y, -1) * Cylinder(d.drain_hole_d_mm / 2, f + 2, align=_BOTTOM))
             for x, y in drain_positions(d)]
    body = as_part(body.cut(*holes))
    check_single_valid_solid(body, "pot")
    return BuiltPart(body, PartFeatures("pot", False, True, origin, drain_hole_count=len(holes)))


def build_saucer(d: Dimensions) -> BuiltPart:
    Rs, hr, w = d.saucer_r_mm, d.saucer_rim_height_mm, d.saucer_wall_mm
    body = revolve_profile([(0, 0), (Rs, 0), (Rs, hr), (Rs - w, hr), (Rs - w, w), (0, w)])
    rib_len = d.pot_bottom_r_mm - 20.0
    ribs = [as_part(Rot(0, 0, 360.0 * k / d.saucer_rib_count)
                    * Pos(20.0 + rib_len / 2, 0, w - 0.1)
                    * Box(rib_len, p.RIB_WIDTH_MM, d.saucer_rib_height_mm + 0.1,
                          align=(Align.CENTER, Align.CENTER, Align.MIN)))
            for k in range(d.saucer_rib_count)]
    body = safe_fuse([body, *ribs])
    check_single_valid_solid(body, "saucer")
    return BuiltPart(body, PartFeatures("saucer", False, False, None))


# --- assembly ---------------------------------------------------------------

def _stack(d: Dimensions, pot: BuiltPart, segment: BuiltPart, reservoir: BuiltPart) -> tuple[Placement, ...]:
    t = d.thread
    P = t.pitch_mm
    pot_z = d.saucer_wall_mm + d.saucer_rib_height_mm
    out = [Placement("saucer", 0.0, 0.0), Placement("pot", pot_z, 0.0)]
    rim = pot_z + d.pot_floor_mm + d.socket_height_mm
    below_origin = pot_z + (pot.features.female_origin_z_mm or 0.0)
    below_angle = 0.0
    names = [f"segment-{i + 1}" for i in range(d.segment_count)] + ["reservoir", "lid"]
    lengths = {"reservoir": d.reservoir_length_mm}
    origins = {"reservoir": reservoir.features.female_origin_z_mm}
    for name in names:
        z = rim - t.insertion_mm
        # male helix starts at local z = 0; match the internal helix below
        angle = (below_angle + 360.0 * (z - below_origin) / P) % 360.0
        out.append(Placement(name, z, angle))
        if name == "lid":
            break
        length = lengths.get(name, d.segment_length_mm)
        origin = origins.get(name, segment.features.female_origin_z_mm) or 0.0
        rim = z + length
        below_origin, below_angle = z + origin, angle
    return tuple(out)


def build_model() -> PlanterResult:
    d = p.derive_dimensions()
    pot = build_pot(d)
    segment = build_segment(d)
    reservoir = build_reservoir(d)
    return PlanterResult(
        dimensions=d, pot=pot, saucer=build_saucer(d), segment=segment, reservoir=reservoir,
        lid=build_lid(d), placements=_stack(d, pot, segment, reservoir),
    )


__all__ = ["PlanterResult", "build_model", "drain_positions", "drip_positions", "lid_print_oriented"]
