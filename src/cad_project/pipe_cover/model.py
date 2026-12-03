"""Build123d geometry for "Zaślepka rury — dzielona rozeta". Never exports or renders.

One half is modelled (X >= 0, back face on Z = 0 = print orientation); the
other half is the same part rotated 180° about Z, so both are printed from
one STL. Each half carries a tongue (split segment Y > 0) and a slot for
the other half's tongue (split segment Y < 0) — see specs/pipe-cover/spec.md.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from build123d import Align, Box, Part, Plane, Polygon, Pos, RegularPolygon, Rot, extrude

from cad_project.geom_utils import as_part, check_single_valid_solid, revolve_profile, safe_fuse
from cad_project.pipe_cover import parameters as p
from cad_project.pipe_cover.parameters import Dimensions

_MIN = (Align.MIN, Align.MIN, Align.MIN)
_OVERLAP_MM = 0.5  # tongue root sunk into the half for a robust fuse


@dataclass(frozen=True)
class PipeCoverFeatures:
    hole_across_flats_mm: float
    hole_corners_on_split: bool
    halves_identical: bool
    snap_count_per_half: int


@dataclass(frozen=True)
class PipeCoverResult:
    half: Part           # printed part (twice)
    other_half: Part     # the same part rotated 180° about Z (assembly)
    tongue: Part         # the other half's tongue in assembly position (checks)
    dimensions: Dimensions
    features: PipeCoverFeatures


def _gable_prism(x0: float, length: float, y_lo: float, y_hi: float, top: float) -> Part:
    """Channel cutter along +X: rectangle up to ``top`` + 45° gable roof."""
    mid, half_w = (y_lo + y_hi) / 2, (y_hi - y_lo) / 2
    profile = Polygon((y_lo, -1.0), (y_hi, -1.0), (y_hi, top), (mid, top + half_w), (y_lo, top),
                      align=None)
    return as_part(extrude(Plane.YZ.offset(x0) * profile, amount=length, dir=(1, 0, 0)))


def tongue_solid(d: Dimensions) -> Part:
    """Tongue + hook of one half (protruding in −X from the split plane)."""
    t, L, H = d.tongue_thickness_mm, d.tongue_length_mm, d.tongue_height_mm
    body = Pos(-L, d.snap_radius_mm - t / 2, 0) * Box(L + _OVERLAP_MM, t, H, align=_MIN)
    y0, h = d.tongue_outer_y_mm, d.hook_depth_mm
    dx = h / math.tan(math.radians(p.HOOK_RETAIN_DEG))
    x_a = -L
    x_b = x_a + p.HOOK_RAMP_MM
    x_c = x_b + p.HOOK_CREST_MM
    hook = extrude(Polygon((x_a, y0 - 0.05), (x_b, y0 + h), (x_c, y0 + h), (x_c + dx, y0 - 0.05),
                           align=None), amount=H, dir=(0, 0, 1))
    return safe_fuse([body, as_part(hook)])


def _hook_x_extent(d: Dimensions) -> float:
    dx = d.hook_depth_mm / math.tan(math.radians(p.HOOK_RETAIN_DEG))
    return p.HOOK_RAMP_MM + p.HOOK_CREST_MM + dx


def _slot_cutter(d: Dimensions) -> Part:
    c, L, H = d.snap_clearance_mm, d.tongue_length_mm, d.tongue_height_mm
    lo, hi = d.slot_y_range_mm
    channel = _gable_prism(-1.0, L + c + 1.0, -hi, -lo, H + c)
    n_lo, n_hi = d.notch_y_range_mm
    x_n = L - _hook_x_extent(d) - c
    notch = _gable_prism(x_n, L + c - x_n, -(n_hi + c), -n_lo, H + c)
    return safe_fuse([channel, notch])


def build_half(d: Dimensions) -> Part:
    R, hh, he, Rc = d.outer_radius_mm, d.height_at_hole_mm, d.height_at_edge_mm, d.hole_circumradius_mm
    disc = revolve_profile([(0, 0), (R, 0), (R, he), (Rc, hh), (0, hh)])
    hole = extrude(RegularPolygon(Rc, 6, rotation=30), amount=hh + 2, dir=(0, 0, 1))
    ring = disc - Pos(0, 0, -1) * hole
    half = ring & (Pos(0, -R - 1, -1) * Box(R + 1, 2 * R + 2, hh + 2, align=_MIN))
    half = safe_fuse([as_part(half), tongue_solid(d)])
    half = as_part(half - _slot_cutter(d))
    check_single_valid_solid(half, "pipe-cover half")
    return half


def build_model() -> PipeCoverResult:
    d = p.derive_dimensions()
    half = build_half(d)
    turn = Rot(0, 0, 180)
    other = as_part(turn * half)
    return PipeCoverResult(
        half=half,
        other_half=other,
        tongue=as_part(turn * tongue_solid(d)),
        dimensions=d,
        features=PipeCoverFeatures(
            hole_across_flats_mm=d.hole_across_flats_mm,
            hole_corners_on_split=True,
            halves_identical=True,
            snap_count_per_half=1,
        ),
    )
