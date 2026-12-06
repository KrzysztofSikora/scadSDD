"""Build123d geometry for "Pokrywka do szklanego wazonu z plexi". Never exports or renders.

Print orientation (the visible top on the bed at Z = 0, the collar pointing
up = into the vase): a revolved ring + collar with chamfers, ``rib_count``
spring tongues cut into the collar (two slots open at the collar tip and a
recess behind each tongue down to the plate) with an outward bump at the
tip (45° lead-in, contact flat, 45° underside). The plexi disc is glued in
from the collar side onto the ring (REQ-004) — it is not part of the model.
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
    Part,
    Plane,
    Polygon,
    Pos,
    Rot,
    revolve,
)

from cad_project.geom_utils import as_part, check_single_valid_solid, revolve_profile, safe_fuse
from cad_project.vase_lid import parameters as p
from cad_project.vase_lid.parameters import Dimensions

_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)
_EMBED_MM = 0.3      # bump root sunk into the tongue (boolean overlap, not a dimension)
_CUT_OVERRUN_MM = 1.0


@dataclass(frozen=True)
class LidResult:
    dimensions: Dimensions
    lid: Part                      # print orientation
    rib_angles_deg: tuple[float, ...]


def body_profile(d: Dimensions) -> list[tuple[float, float]]:
    """(r, z) of the ring + collar (print orientation)."""
    ce, tc = d.top_chamfer_mm, d.tip_chamfer_mm
    R, T, H = d.R_mm, d.plate_mm, d.height_mm
    ro, rc, ri = d.opening_r_mm, d.collar_outer_r_mm, d.collar_inner_r_mm
    return [(ro + ce, 0.0), (R - ce, 0.0), (R, ce), (R, T), (rc, T), (rc, H - tc), (rc - tc, H),
            (ri, H), (ri, T), (ro, T), (ro, ce)]


def bump_profile(d: Dimensions) -> list[tuple[float, float]]:
    """(r, z) of the rib bump: 45° lead-in from the collar tip (it fills the tip
    chamfer over the tongue), contact flat, 45° underside towards the plate."""
    r = d.rib
    rc, H, tc = d.collar_outer_r_mm, d.height_mm, d.tip_chamfer_mm
    z_b = H - r.bump_height_mm
    z_c = z_b - r.contact_flat_mm
    r_e = rc - max(tc, _EMBED_MM) - 0.05      # root inside the tongue (> its inner face)
    return [(r_e, H), (rc, H), (r.bump_r_mm, z_b), (r.bump_r_mm, z_c), (r_e, z_c - (r.bump_r_mm - r_e))]


def _sector(points: list[tuple[float, float]], arc_deg: float) -> Part:
    """``points`` (r, z) revolved over ``arc_deg``, centred on +X."""
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            Polygon(*points, align=None)
        revolve(axis=Axis.Z, revolution_arc=arc_deg)
    if bp.part is None:
        raise ValueError("sector revolve produced no solid")
    part = as_part(bp.part)
    bb = part.bounding_box()
    # Plane.XZ revolves towards −Y or +Y depending on the normal: centre it on +X either way
    sign = -1.0 if bb.max.Y <= 1e-6 else 1.0
    return as_part(Rot(0, 0, -sign * arc_deg / 2) * part)


def _rib_cutters(d: Dimensions) -> list[Part]:
    """Slots (parallel, open at the tip) and the recess behind the tongue — rib on +X."""
    r = d.rib
    T, H = d.plate_mm, d.height_mm
    r0, r1 = d.collar_inner_r_mm - _CUT_OVERRUN_MM, r.bump_r_mm + _CUT_OVERRUN_MM
    h = H - T + _CUT_OVERRUN_MM
    cut = []
    for side in (-1, 1):
        y = side * (r.width_mm + r.slot_mm) / 2
        cut.append(as_part(Pos((r0 + r1) / 2, y, T) * Box(r1 - r0, r.slot_mm, h, align=_BOTTOM)))
    arc = math.degrees((r.width_mm + r.slot_mm) / d.collar_outer_r_mm)
    recess = [(r0, T), (d.collar_outer_r_mm - r.thickness_mm, T), (d.collar_outer_r_mm - r.thickness_mm, H + 1),
              (r0, H + 1)]
    cut.append(_sector(recess, arc))
    return cut


def build_lid(d: Dimensions) -> tuple[Part, tuple[float, ...]]:
    r = d.rib
    angles = tuple(360.0 * k / r.count for k in range(r.count))
    bump_arc = math.degrees((r.width_mm + r.slot_mm) / d.collar_outer_r_mm)   # trimmed by the slots
    bump = _sector(bump_profile(d), bump_arc)
    body = revolve_profile(body_profile(d))
    lid = safe_fuse([body] + [as_part(Rot(0, 0, a) * bump) for a in angles])
    cutters = [as_part(Rot(0, 0, a) * c) for a in angles for c in _rib_cutters(d)]
    for c in cutters:
        lid = as_part(lid - c)
    return lid, angles


def build_model() -> LidResult:
    d = p.derive_dimensions()
    lid, angles = build_lid(d)
    check_single_valid_solid(lid, "lid")
    return LidResult(d, lid, angles)


def vase_ring(d: Dimensions, inner_r: float | None = None, height: float = 30.0) -> Part:
    """The vase rim (glass tube) in the lid's print coordinates: rim at Z = plate, glass towards +Z."""
    from build123d import Cylinder
    ri = d.vase_inner_r_mm if inner_r is None else inner_r
    return as_part(Pos(0, 0, d.plate_mm) * (Cylinder(d.R_mm, height, align=_BOTTOM)
                                            - Cylinder(ri, height, align=_BOTTOM)))


__all__ = ["LidResult", "body_profile", "build_lid", "build_model", "bump_profile", "vase_ring"]
