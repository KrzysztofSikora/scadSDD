"""Build123d geometry for "Rozeta dzielona do rur — parametryczna (MakerWorld)". Never exports or renders.

One half (Z up, back face on the bed at Z = 0, split plane Y = 0, the half
on +Y): the outline body (revolved for the round outline, ruled loft of
hexagons for the hexagonal one) cut by the pipe hole with chamfers, a
cantilever snap hook on the +X split face (protrudes to −Y, flexes in the
print plane) and the snap window on the −X split face (open at the back,
45° roof). The other half is the same part turned 180° about Z.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from build123d import Align, Box, Part, Plane, Polygon, Rot, Solid, Wire, extrude

from cad_project.geom_utils import as_part, check_single_valid_solid, revolve_profile, safe_fuse
from cad_project.pipe_rosette import parameters as p
from cad_project.pipe_rosette.parameters import Dimensions

_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


@dataclass(frozen=True)
class RosetteResult:
    dimensions: Dimensions
    half: Part              # print orientation = assembly position of half A
    other_half: Part        # half B: the same part turned 180° about Z


def hexagon_points(apothem: float, z: float) -> list[tuple[float, float, float]]:
    rc = 2 * apothem / math.sqrt(3)
    return [(rc * math.cos(math.radians(60 * k)), rc * math.sin(math.radians(60 * k)), z) for k in range(6)]


def body_profile(d: Dimensions) -> list[tuple[float, float]]:
    """(r, z) of the round body, closed to the axis (no hole)."""
    return [(0.0, 0.0)] + list(d.sections) + [(0.0, d.thickness_mm)]


def hole_profile(d: Dimensions) -> list[tuple[float, float]]:
    """(r, z) of the pipe-hole cutter with the 45° chamfers (front edge_chamfer, back bottom_chamfer)."""
    r, T, ch, bc = d.hole_r_mm, d.thickness_mm, d.edge_chamfer_mm, d.bottom_chamfer_mm
    return [(0.0, -1.0), (r + bc + 1, -1.0), (r, bc), (r, T - ch), (r + ch + 1, T + 1), (0.0, T + 1)]


def _body(d: Dimensions) -> Part:
    if d.outline == "round":
        body = revolve_profile(body_profile(d))
    else:
        wires = [Wire.make_polygon(hexagon_points(s, z), close=True) for s, z in d.sections]
        body = as_part(Solid.make_loft(wires, ruled=True))
    return as_part(body - revolve_profile(hole_profile(d)))


def hook_outline(d: Dimensions) -> list[tuple[float, float]]:
    """XY outline of the hook on the +X split face (protrudes to −Y, barb outwards, +X)."""
    s = d.snap
    xa, xb = s.x_mm - s.beam_t_mm / 2, s.x_mm + s.beam_t_mm / 2
    L = s.beam_len_mm
    return [(xa, 0.5), (xa, -L), (xb, -L), (xb + s.barb_depth_mm, -L + s.barb_len_mm),
            (xb, -L + s.barb_len_mm), (xb, 0.5)]


def window_sections(d: Dimensions) -> list[tuple[float, float, list[tuple[float, float]]]]:
    """Snap window on the −X split face as (y0, y1, XZ pentagon): channel then chamber.

    The other half's hook enters along +Y with its barb towards −X; the
    channel leaves room for the beam to deflect towards the axis, the chamber
    lets the barb snap out behind the shoulder at ``shoulder_y``.
    """
    s = d.snap
    x0 = -s.x_mm
    top = s.height_mm + s.z_clearance_mm

    def pent(xl: float, xr: float) -> list[tuple[float, float]]:
        return [(xl, -1.0), (xr, -1.0), (xr, top), ((xl + xr) / 2, top + (xr - xl) / 2), (xl, top)]

    channel = pent(x0 - s.beam_t_mm / 2 - s.clearance_mm, x0 + s.beam_t_mm / 2 + s.barb_depth_mm + s.clearance_mm)
    chamber = pent(x0 - s.window_half_w_mm, x0 + s.window_half_w_mm)
    return [(-1.0, s.shoulder_y_mm, channel), (s.shoulder_y_mm, s.window_depth_mm, chamber)]


def _xz_prism(pts: list[tuple[float, float]], y0: float, y1: float) -> Part:
    face = Plane.XZ.offset(-y0) * Polygon(*pts, align=None)     # Plane.XZ normal is −Y
    return as_part(extrude(face, amount=y1 - y0, dir=(0, 1, 0)))


def build_half(d: Dimensions) -> Part:
    big = 4 * d.split_r_mm
    half = as_part(_body(d) & Box(big, big, big, align=(Align.CENTER, Align.MIN, Align.CENTER)))
    hook = as_part(extrude(Polygon(*hook_outline(d), align=None), amount=d.snap.height_mm))
    half = safe_fuse([half, hook])
    for y0, y1, pts in window_sections(d):
        half = as_part(half - _xz_prism(pts, y0, y1))
    check_single_valid_solid(half, "half")
    return half


def other_half(half: Part) -> Part:
    return as_part(Rot(0, 0, 180) * half)


def build_model(**overrides: object) -> RosetteResult:
    d = p.derive_dimensions(**overrides)
    half = build_half(d)
    return RosetteResult(dimensions=d, half=half, other_half=other_half(half))


__all__ = ["RosetteResult", "body_profile", "build_half", "build_model", "hexagon_points",
           "hole_profile", "hook_outline", "other_half", "window_sections"]
