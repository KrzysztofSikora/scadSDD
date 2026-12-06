"""Build123d geometry for "Pokrywa akwariowa do wazonu — modułowa, oprawa GU10". Never exports or renders.

Two printed parts, built in the use position (Z = 0 at the glass rim, the
hood in its locked angle):

* **base** — ring on the rim with the light opening, collar with spring
  tongues into the vase (plexi glued from below), ``lug_count`` 45°
  bayonet lugs on its outer wall, tube notch at the opening edge;
* **hood** — cylinder with a chamfered roof, seat ledge on the base top,
  skirt over the glass with L-shaped bayonet grooves (entry from the rim,
  run with 45° faces), two rows of pointed vent slots, a teardrop tube hole,
  bosses for the GU10 holder and a cable-gland hole in the roof.

Both are printed upside down (:func:`print_orientation`). Purchased parts
(bulb, holder, plexi) are modelled only as envelopes for checks.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Cylinder,
    Part,
    Plane,
    Polygon,
    Pos,
    Rot,
    extrude,
    revolve,
)

from cad_project.aquarium_lid import parameters as p
from cad_project.aquarium_lid.parameters import Dimensions
from cad_project.geom_utils import as_part, check_single_valid_solid, revolve_profile, safe_fuse

_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)
_EMBED_MM = 0.3            # boolean overlap of added features (not a dimension)
_OVERRUN_MM = 1.0
_SKIRT_LEAD_MM = 0.8       # lead-in chamfer of the skirt rim (geometry convention)


@dataclass(frozen=True)
class AquariumLidResult:
    dimensions: Dimensions
    base: Part                      # use position
    hood: Part                      # use position, locked
    rib_angles_deg: tuple[float, ...]
    vent_angles_deg: tuple[float, ...]


# --- helpers -----------------------------------------------------------------------------
def _sector(points: list[tuple[float, float]], arc_deg: float, centre_deg: float = 0.0) -> Part:
    """``points`` (r, z) revolved over ``arc_deg`` centred on ``centre_deg``."""
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            Polygon(*points, align=None)
        revolve(axis=Axis.Z, revolution_arc=arc_deg)
    if bp.part is None:
        raise ValueError("sector revolve produced no solid")
    part = as_part(bp.part)
    bb = part.bounding_box()
    sign = -1.0 if bb.max.Y <= 1e-6 else 1.0
    return as_part(Rot(0, 0, centre_deg - sign * arc_deg / 2) * part)


def _radial_prism(outline_yz: list[tuple[float, float]], r0: float, r1: float, angle_deg: float) -> Part:
    """Prism of an outline in the (tangent, Z) plane, extruded radially r0 → r1 at ``angle_deg``."""
    with BuildPart() as bp:
        with BuildSketch(Plane.YZ.offset(r0)):
            Polygon(*outline_yz, align=None)
        extrude(amount=r1 - r0)
    if bp.part is None:
        raise ValueError("radial prism produced no solid")
    return as_part(Rot(0, 0, angle_deg) * bp.part)


def _cut(part: Part, cutters: list[Part]) -> Part:
    for c in cutters:
        part = as_part(part - c)
    return part


# --- base --------------------------------------------------------------------------------
def base_profile(d: Dimensions) -> list[tuple[float, float]]:
    b = d.base
    ce, tc = b.top_chamfer_mm, b.tip_chamfer_mm
    return [(b.opening_r_mm, 0.0), (b.collar_inner_r_mm, 0.0), (b.collar_inner_r_mm, -b.collar_depth_mm),
            (b.collar_outer_r_mm - tc, -b.collar_depth_mm), (b.collar_outer_r_mm, -b.collar_depth_mm + tc),
            (b.collar_outer_r_mm, 0.0), (b.R_mm, 0.0), (b.R_mm, b.thickness_mm - ce), (b.R_mm - ce, b.thickness_mm),
            (b.opening_r_mm + ce, b.thickness_mm), (b.opening_r_mm, b.thickness_mm - ce)]


def bump_profile(d: Dimensions) -> list[tuple[float, float]]:
    """Rib bump (r, z): 45° lead-in from the collar tip, contact flat, 45° towards the ring."""
    b, r = d.base, d.base.rib
    rc, z0 = b.collar_outer_r_mm, -b.collar_depth_mm
    r_e = rc - max(b.tip_chamfer_mm, _EMBED_MM) - 0.05
    z_b = z0 + r.bump_height_mm
    z_c = z_b + r.contact_flat_mm
    return [(r_e, z0), (rc, z0), (r.bump_r_mm, z_b), (r.bump_r_mm, z_c), (r_e, z_c + (r.bump_r_mm - r_e))]


def lug_profile(d: Dimensions) -> list[tuple[float, float]]:
    """Bayonet lug (r, z) on the base outer wall: 45° below and above, flat between."""
    k, R = d.bayonet, d.base.R_mm
    z0 = k.bottom_z_mm
    return [(R - _EMBED_MM, z0 - _EMBED_MM), (R + k.radial_mm, z0 + k.radial_mm),
            (R + k.radial_mm, z0 + k.radial_mm + k.flat_mm), (R - _EMBED_MM, k.top_z_mm + _EMBED_MM)]


def _rib_cutters(d: Dimensions, angle: float) -> list[Part]:
    b, r = d.base, d.base.rib
    r0, r1 = b.collar_inner_r_mm - _OVERRUN_MM, r.bump_r_mm + _OVERRUN_MM
    z0 = -b.collar_depth_mm - _OVERRUN_MM
    h = b.collar_depth_mm + _OVERRUN_MM
    cut = [as_part(Rot(0, 0, angle) * (Pos((r0 + r1) / 2, side * (r.width_mm + r.slot_mm) / 2, z0)
                                       * Box(r1 - r0, r.slot_mm, h, align=_BOTTOM))) for side in (-1, 1)]
    arc = math.degrees((r.width_mm + r.slot_mm) / b.collar_outer_r_mm)
    rt = b.collar_outer_r_mm - r.thickness_mm
    cut.append(_sector([(r0, z0), (rt, z0), (rt, 0.0), (r0, 0.0)], arc, angle))
    return cut


def build_base(d: Dimensions) -> tuple[Part, tuple[float, ...]]:
    b, r, k, t = d.base, d.base.rib, d.bayonet, d.tube
    rib_angles = tuple(360.0 * i / r.count for i in range(r.count))
    bump_arc = math.degrees((r.width_mm + r.slot_mm) / b.collar_outer_r_mm)
    adds = [revolve_profile(base_profile(d))]
    adds += [_sector(bump_profile(d), bump_arc, a) for a in rib_angles]
    adds += [_sector(lug_profile(d), k.arc_deg, a) for a in k.angles_deg]
    base = safe_fuse(adds)
    cutters = [c for a in rib_angles for c in _rib_cutters(d, a)]
    a = math.radians(t.angle_deg)
    cutters.append(as_part(Pos(t.base_pos_mm * math.cos(a), t.base_pos_mm * math.sin(a), -_OVERRUN_MM)
                           * Cylinder(t.hole_r_mm, b.thickness_mm + 2 * _OVERRUN_MM, align=_BOTTOM)))
    return _cut(base, cutters), rib_angles


# --- hood --------------------------------------------------------------------------------
def hood_profile(d: Dimensions) -> list[tuple[float, float]]:
    h = d.hood
    ri, ro, ch = h.skirt_inner_r_mm, h.outer_r_mm, h.top_chamfer_mm
    return [(ri + _SKIRT_LEAD_MM, h.bottom_z_mm), (ro, h.bottom_z_mm), (ro, h.top_z_mm - ch), (ro - ch, h.top_z_mm),
            (0.0, h.top_z_mm), (0.0, h.interior_top_z_mm), (ri, h.interior_top_z_mm),
            (ri, h.seat_z_mm + (ri - h.seat_inner_r_mm)), (h.seat_inner_r_mm, h.seat_z_mm), (ri, h.seat_z_mm),
            (ri, h.bottom_z_mm + _SKIRT_LEAD_MM)]


def groove_run_profile(d: Dimensions) -> list[tuple[float, float]]:
    """Run of the L-groove (r, z): the lug profile grown by the clearance (45° faces offset by c)."""
    k, R = d.bayonet, d.base.R_mm
    r_in = d.hood.skirt_inner_r_mm - _OVERRUN_MM
    s = k.clearance_mm * math.sqrt(2)

    def low(r: float) -> float:
        return (r - R) + k.bottom_z_mm - s

    def high(r: float) -> float:
        return -(r - R) + k.top_z_mm + s

    g = k.groove_r_mm
    return [(r_in, low(r_in)), (g, low(g)), (g, high(g)), (r_in, high(r_in))]


def groove_entry_profile(d: Dimensions) -> list[tuple[float, float]]:
    k = d.bayonet
    r_in = d.hood.skirt_inner_r_mm - _OVERRUN_MM
    z_top = k.top_z_mm + k.clearance_mm * math.sqrt(2)
    z_bot = d.hood.bottom_z_mm - _OVERRUN_MM
    return [(r_in, z_bot), (k.groove_r_mm, z_bot), (k.groove_r_mm, z_top), (r_in, z_top)]


def _vent_outline(d: Dimensions, zc: float) -> list[tuple[float, float]]:
    """Vertical slot with 45° pointed ends (no flat ceiling when printed upside down)."""
    w, L = d.hood.vent_width_mm, d.hood.vent_length_mm
    return [(-w / 2, zc - L / 2 + w / 2), (0.0, zc - L / 2), (w / 2, zc - L / 2 + w / 2),
            (w / 2, zc + L / 2 - w / 2), (0.0, zc + L / 2), (-w / 2, zc + L / 2 - w / 2)]


def _teardrop(r: float, zc: float) -> list[tuple[float, float]]:
    """Circle (48 segments) + 45° point towards −Z (= up when the hood is printed upside down)."""
    pts = []
    for i in range(49):
        a = math.radians(-45 + 270 * i / 48)            # from −45° over the top to 225°
        pts.append((r * math.cos(a), zc + r * math.sin(a)))
    pts.append((0.0, zc - r * math.sqrt(2)))
    return pts


def build_hood(d: Dimensions) -> tuple[Part, tuple[float, ...]]:
    h, k, t = d.hood, d.bayonet, d.tube
    c_deg = math.degrees(k.clearance_mm / d.base.R_mm)
    adds = [revolve_profile(hood_profile(d))]
    boss_h = h.interior_top_z_mm - h.holder_top_z_mm
    for x in (-h.holder_hole_spacing_mm / 2, h.holder_hole_spacing_mm / 2):
        adds.append(as_part(Pos(x, 0, h.holder_top_z_mm) * Cylinder(h.boss_r_mm, boss_h + _EMBED_MM, align=_BOTTOM)))
    hood = safe_fuse(adds)
    cutters: list[Part] = []
    for x in (-h.holder_hole_spacing_mm / 2, h.holder_hole_spacing_mm / 2):
        cutters.append(as_part(Pos(x, 0, h.holder_top_z_mm - _OVERRUN_MM)
                               * Cylinder(h.holder_screw_hole_mm / 2, boss_h + _OVERRUN_MM, align=_BOTTOM)))
    cutters.append(as_part(Pos(-h.gland_pos_mm, 0, h.interior_top_z_mm - _OVERRUN_MM)
                           * Cylinder(h.gland_r_mm, h.top_mm + 2 * _OVERRUN_MM, align=_BOTTOM)))
    for phi in k.angles_deg:
        run_arc = k.arc_deg + k.turn_deg + 2 * c_deg
        cutters.append(_sector(groove_run_profile(d), run_arc, phi + k.turn_deg / 2))
        cutters.append(_sector(groove_entry_profile(d), k.arc_deg + 2 * c_deg, phi + k.turn_deg))
    vent_angles = tuple(360.0 * i / h.vent_count for i in range(h.vent_count))
    r0, r1 = h.skirt_inner_r_mm - _OVERRUN_MM, h.outer_r_mm + _OVERRUN_MM
    for a in vent_angles:
        for zc in (h.vent_low_z_mm, h.vent_high_z_mm):
            cutters.append(_radial_prism(_vent_outline(d, zc), r0, r1, a))
    cutters.append(_radial_prism(_teardrop(t.hole_r_mm, t.hood_z_mm), h.seat_inner_r_mm - _OVERRUN_MM, r1,
                                 t.angle_deg))
    return _cut(hood, cutters), vent_angles


def build_model() -> AquariumLidResult:
    d = p.derive_dimensions()
    base, ribs = build_base(d)
    hood, vents = build_hood(d)
    check_single_valid_solid(base, "base")
    check_single_valid_solid(hood, "hood")
    return AquariumLidResult(d, base, hood, ribs, vents)


# --- placement and purchased-part envelopes (checks, renders) --------------------------
def print_orientation(part: Part) -> Part:
    """Upside down, resting on Z = 0 (both parts print this way)."""
    flipped = Rot(180, 0, 0) * part
    return as_part(Pos(0, 0, -flipped.bounding_box().min.Z) * flipped)


def hood_at(hood: Part, turn_deg: float = 0.0, lift_mm: float = 0.0) -> Part:
    """The hood rotated about the axis (negative = towards the entry) and lifted."""
    return as_part(Pos(0, 0, lift_mm) * (Rot(0, 0, turn_deg) * hood))


def vase_ring(d: Dimensions, inner_r: float | None = None, height: float = 30.0) -> Part:
    """Glass rim (tube) below Z = 0."""
    b = d.base
    ri = b.vase_inner_r_mm if inner_r is None else inner_r
    return as_part(Pos(0, 0, -height) * (Cylinder(b.R_mm, height, align=_BOTTOM) - Cylinder(ri, height, align=_BOTTOM)))


def bulb_envelope(d: Dimensions) -> Part:
    h = d.hood
    return as_part(Pos(0, 0, h.bulb_face_z_mm) * Cylinder(h.bulb_r_mm, h.bulb_top_z_mm - h.bulb_face_z_mm,
                                                          align=_BOTTOM))


def holder_envelope(d: Dimensions) -> Part:
    h = d.hood
    return as_part(Pos(0, 0, h.holder_bottom_z_mm) * Cylinder(h.holder_r_mm, h.holder_top_z_mm - h.holder_bottom_z_mm,
                                                              align=_BOTTOM))


def plexi_disc(d: Dimensions, diameter: float | None = None, z_shift: float = 0.0) -> Part:
    b = d.base
    dia = b.plexi_recommended_d_mm if diameter is None else diameter
    return as_part(Pos(0, 0, -b.plexi_thickness_mm + z_shift) * Cylinder(dia / 2, b.plexi_thickness_mm, align=_BOTTOM))


__all__ = ["AquariumLidResult", "base_profile", "build_base", "build_hood", "build_model", "bulb_envelope",
           "bump_profile", "groove_entry_profile", "groove_run_profile", "holder_envelope", "hood_at", "hood_profile",
           "lug_profile", "plexi_disc", "print_orientation", "vase_ring"]
