"""Safe Build123d/OCCT helpers — known pitfalls encoded once, for every model.

Each helper exists because the naive call silently produced wrong geometry
in this repository (see ``.claude/skills/occt-pitfalls/SKILL.md`` and the
regression tests in ``tests/test_geom_utils.py``):

* :func:`safe_fuse` — one multi-argument ``fuse`` of many touching solids
  dropped ~6% of the volume without raising; sequential fusing is exact.
* :func:`as_part` — ``Part(solid.wrapped)`` builds a Part whose ``volume``
  is 0, so later booleans with it return nothing.
* :func:`revolve_profile` — the one way models build solids of revolution
  from an (r, z) polygon (local Y of ``Plane.XZ`` is +Z).
* :func:`check_single_valid_solid` — the post-boolean sanity check every
  model must run before exporting.
* :func:`convex_hull_solid` — exact planar polyhedra (pleated funnel
  sectors) without hand-written face lists.

Coincident surfaces (two copies of the same cylinder built differently,
e.g. revolved vs twisted) also break OCCT booleans; that cannot be fixed
by a helper — overlap the volumes by a small margin instead (see the
skill).
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from build123d import (
    Axis,
    BuildPart,
    BuildSketch,
    Face,
    Part,
    Plane,
    Polygon,
    Shape,
    Shell,
    Solid,
    Vector,
    Wire,
    revolve,
)
from scipy.spatial import ConvexHull


def safe_fuse(parts: Sequence[Shape]) -> Part:
    """Fuse ``parts`` one by one (never in one multi-argument OCCT fuse)."""
    if not parts:
        raise ValueError("safe_fuse() needs at least one part.")
    result = as_part(parts[0])
    for part in parts[1:]:
        result = result + part
    return result


def as_part(shape: Shape) -> Part:
    """Wrap any solid-like shape as a Part with a correct volume."""
    if isinstance(shape, Part):
        return shape
    return Part(children=[shape])


def revolve_profile(points: Sequence[tuple[float, float]]) -> Part:
    """Revolve a closed (r, z) polygon 360 deg around the Z axis."""
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            Polygon(*points, align=None)
        revolve(axis=Axis.Z)
    if bp.part is None:
        raise ValueError("revolve_profile() produced no solid.")
    return bp.part


def convex_hull_solid(points: Sequence[tuple[float, float, float]]) -> Part:
    """Exact planar-faced solid = convex hull of ``points``.

    Used for polyhedral regions (e.g. the space under one pleat of a folded
    funnel: the intersection of two half-spaces and a wedge is convex).
    Faces are the hull's triangles, oriented outwards.
    """
    pts = np.asarray(points, dtype=float)
    hull = ConvexHull(pts)
    faces = []
    for simplex, eq in zip(hull.simplices, hull.equations, strict=True):
        tri = [pts[i] for i in simplex]
        if np.dot(np.cross(tri[1] - tri[0], tri[2] - tri[0]), eq[:3]) < 0:
            tri = [tri[0], tri[2], tri[1]]
        faces.append(Face(Wire.make_polygon([Vector(*map(float, p)) for p in tri], close=True)))
    solid = as_part(Solid(Shell(faces)))
    check_single_valid_solid(solid, "convex_hull_solid")
    return solid


def check_single_valid_solid(part: Shape, name: str) -> None:
    """Raise ValueError unless ``part`` is exactly one valid solid with volume > 0."""
    solids = part.solids()
    if len(solids) != 1:
        raise ValueError(f"{name}: expected 1 solid, got {len(solids)}.")
    if not part.is_valid:
        raise ValueError(f"{name}: OCCT validity check failed.")
    if part.volume <= 0:
        raise ValueError(f"{name}: volume is {part.volume} (<= 0).")
