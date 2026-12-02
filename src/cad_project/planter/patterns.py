"""Interchangeable decorative pattern modules for the planter reservoir.

A pattern only produces a *relief* solid in the decor zone — the annulus
between the functional wall (``outer_diameter/2 - decor_zone_depth``) and
``outer_diameter/2``. ``cad_project.planter.model`` clips the relief to
that zone and unions it with the functional reservoir, so a pattern can
never change the reservoir's interior, the seat or the insert fit
(``specs/planter/decisions.md``, "v3.0.0 — moduły wzorów").

Adding a pattern = one class implementing :class:`DecorPattern` and one
entry in :data:`PATTERNS`. Nothing else in the system changes.

Every relief is a vertical linear extrusion (optionally twisted) of a
closed section whose outermost point is exactly ``r_base + depth`` — so
the measured outer diameter is identical for every pattern, and the only
printability concern is the twist, checked as a helix angle against the
support-free limit.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Protocol

from build123d import (
    BuildLine,
    BuildSketch,
    Circle,
    Part,
    Plane,
    PolarLocations,
    Solid,
    Spline,
    make_face,
)

from cad_project.geom_utils import as_part
from cad_project.parameters import SpecificationError


@dataclass(frozen=True)
class TextureSpec:
    """Decorative pattern of a variant. depth/count/twist are 0 for ``smooth``."""

    type: str
    depth_mm: float = 0.0
    count: int = 0
    twist_deg: float = 0.0


def helix_angle_deg(twist_deg: float, tip_radius: float, height: float) -> float:
    """Angle from vertical of a feature twisted by ``twist_deg`` over ``height``."""
    if twist_deg == 0 or height <= 0:
        return 0.0
    return math.degrees(math.atan(math.radians(abs(twist_deg)) * tip_radius / height))


class DecorPattern(Protocol):
    name: str
    has_relief: bool

    def check(
        self, tex: TextureSpec, variant_id: str, r_base: float, height: float, max_angle: float
    ) -> float:
        """Raise SpecificationError if unprintable/invalid; return the helix angle."""
        ...

    def relief(self, tex: TextureSpec, r_base: float, z0: float, z1: float) -> Part:
        """Relief solid between z0 and z1, outermost radius r_base + depth."""
        ...


def _common_check(
    tex: TextureSpec, variant_id: str, r_base: float, height: float, max_angle: float
) -> float:
    if tex.count < 3:
        raise SpecificationError(
            f"Variant '{variant_id}': pattern '{tex.type}' needs count >= 3, got {tex.count}."
        )
    helix = helix_angle_deg(tex.twist_deg, r_base + tex.depth_mm, height)
    if helix > max_angle:
        raise SpecificationError(
            f"Variant '{variant_id}': pattern '{tex.type}' twist gives a helix angle of "
            f"{helix:.1f} deg from vertical, above the {max_angle} deg support-free limit. "
            "Reduce twist_deg or increase height."
        )
    return helix


def _twisted(face_sketch: BuildSketch, z0: float, z1: float, twist_deg: float) -> Part:
    face = face_sketch.sketch.faces()[0]
    if twist_deg == 0:
        return as_part(Solid.extrude(face, (0, 0, z1 - z0)))
    solid = Solid.extrude_linear_with_rotation(face, (0, 0, z0), (0, 0, z1 - z0), twist_deg)
    return as_part(solid)


def _rib_radius(tex: TextureSpec, r_base: float) -> float:
    return (2 * math.pi * r_base / tex.count) / 4


def _ribs(tex: TextureSpec, r_base: float, z0: float, z1: float, twist_deg: float) -> Part:
    rib_r = _rib_radius(tex, r_base)
    with BuildSketch(Plane.XY.offset(z0)) as section:
        Circle(r_base)
        with PolarLocations(r_base + tex.depth_mm - rib_r, tex.count):
            Circle(rib_r)
    return _twisted(section, z0, z1, twist_deg)


def _check_rib_depth(tex: TextureSpec, variant_id: str, r_base: float) -> None:
    rib_r = _rib_radius(tex, r_base)
    if tex.depth_mm >= rib_r:
        raise SpecificationError(
            f"Variant '{variant_id}': pattern depth {tex.depth_mm} mm must be smaller than the "
            f"rib radius {rib_r:.2f} mm (pitch/4) — reduce depth or count."
        )


class SmoothPattern:
    """Plain cylinder — the decor zone is filled completely."""

    name = "smooth"
    has_relief = False

    def check(self, tex, variant_id, r_base, height, max_angle) -> float:  # noqa: ANN001
        return 0.0

    def relief(self, tex, r_base, z0, z1) -> Part:  # noqa: ANN001
        raise NotImplementedError("smooth has no relief")


class SpiralRibsPattern:
    """Round ribs (radius = pitch/4) twisted around the axis."""

    name = "spiral_ribs"
    has_relief = True

    def check(self, tex, variant_id, r_base, height, max_angle) -> float:  # noqa: ANN001
        _check_rib_depth(tex, variant_id, r_base)
        return _common_check(tex, variant_id, r_base, height, max_angle)

    def relief(self, tex, r_base, z0, z1) -> Part:  # noqa: ANN001
        return _ribs(tex, r_base, z0, z1, tex.twist_deg)


class DiamondsPattern:
    """Two rib sets twisted in opposite directions — they cross into diamonds."""

    name = "diamonds"
    has_relief = True

    def check(self, tex, variant_id, r_base, height, max_angle) -> float:  # noqa: ANN001
        _check_rib_depth(tex, variant_id, r_base)
        if tex.twist_deg == 0:
            raise SpecificationError(
                f"Variant '{variant_id}': pattern 'diamonds' needs a non-zero twist_deg "
                "(two opposite twists form the diamonds)."
            )
        return _common_check(tex, variant_id, r_base, height, max_angle)

    def relief(self, tex, r_base, z0, z1) -> Part:  # noqa: ANN001
        # Only the first set carries the core cylinder: two oppositely
        # twisted copies of the same core surface are coincident and make
        # the OCCT boolean fail. Ribs of the second set are separate solids
        # that overlap the core (they reach inside r_base).
        relief = _ribs(tex, r_base, z0, z1, tex.twist_deg)
        rib_r = _rib_radius(tex, r_base)
        offset_angle = 180.0 / tex.count
        with (
            BuildSketch(Plane.XY.offset(z0)) as section,
            PolarLocations(r_base + tex.depth_mm - rib_r, tex.count, start_angle=offset_angle),
        ):
            Circle(rib_r)
        for face in section.sketch.faces():
            solid = Solid.extrude_linear_with_rotation(
                face, (0, 0, z0), (0, 0, z1 - z0), -tex.twist_deg
            )
            relief = relief + as_part(solid)
        return relief


class WavesPattern:
    """Smooth sinusoidal flutes r(θ) = r_base + depth·(1 + cos(count·θ))/2."""

    name = "waves"
    has_relief = True
    _SAMPLES_PER_LOBE = 8

    def check(self, tex, variant_id, r_base, height, max_angle) -> float:  # noqa: ANN001
        return _common_check(tex, variant_id, r_base, height, max_angle)

    def relief(self, tex, r_base, z0, z1) -> Part:  # noqa: ANN001
        n = tex.count * self._SAMPLES_PER_LOBE
        points = []
        for k in range(n):
            theta = 2 * math.pi * k / n
            r = r_base + tex.depth_mm * (1 + math.cos(tex.count * theta)) / 2
            points.append((r * math.cos(theta), r * math.sin(theta)))
        with BuildSketch(Plane.XY.offset(z0)) as section:
            with BuildLine(Plane.XY.offset(z0)):
                Spline(*points, periodic=True)
            make_face()
        return _twisted(section, z0, z1, tex.twist_deg)


PATTERNS: dict[str, DecorPattern] = {
    pattern.name: pattern
    for pattern in (SmoothPattern(), SpiralRibsPattern(), WavesPattern(), DiamondsPattern())
}
