"""Headless isometric PNG preview rendering.

The execution environment has ``cadquery-ocp-novtk`` (OCP built without VTK
bindings), so Build123d/OCP's own interactive 3D viewers are not available.
Instead this module tessellates each face of the solid individually
(``Face.tessellate``) and rasterizes a simple Lambert-shaded isometric view
with matplotlib's ``Agg`` backend, which is fully headless and needs no
GUI, X server, or VTK.

Faces are drawn in a single figure but as separate ``Poly3DCollection``
instances ordered from lowest to highest average Z, with
``ax.computed_zorder = False`` forcing that draw order. This avoids a
rendering artifact observed when tessellating the whole solid into one
collection: `Poly3DCollection`'s default per-polygon "average" depth sort
mis-ordered large, irregular triangles produced by OCCT's triangulation of
the top face (a rectangle with four holes cut out), causing far geometry to
incorrectly paint over near geometry. See specs/decisions.md.

Rendering failures must never block STEP/STL export — callers should treat
:func:`render_preview_png` failures as an independent, separately reported
error (see ``src/cad_project/cli.py``).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from build123d import GeomType, Part

from cad_project import parameters as p
from cad_project.parameters import REPO_ROOT

PREVIEW_PATH: Path = REPO_ROOT / "output" / "previews" / "model.png"

_ISOMETRIC_ELEVATION_DEG = 35.264
_ISOMETRIC_AZIMUTH_DEG = 45.0
_LIGHT_DIRECTION = np.array([0.5, 0.5, 0.85])
_LIGHT_DIRECTION = _LIGHT_DIRECTION / np.linalg.norm(_LIGHT_DIRECTION)
_BASE_COLOR = np.array([0.55, 0.65, 0.85])
_HOLE_SHADE_FACTOR = 0.55
_MIN_SHADE = 0.25
_FIGURE_SIZE_INCHES = 6.0
_FIGURE_DPI = 160
_TESSELLATION_TOLERANCE_MM = 0.1


@dataclass(frozen=True)
class RenderOutcome:
    status: str  # "passed" | "failed"
    path: str
    error: str | None = None


def _face_mesh(face, tolerance: float) -> np.ndarray | None:
    vertices, triangles = face.tessellate(tolerance)
    if not triangles:
        return None
    points = np.array([(v.X, v.Y, v.Z) for v in vertices])
    tri_indices = np.array(triangles)
    return points[tri_indices]


def _shade_triangles(mesh: np.ndarray, *, darken: bool) -> np.ndarray:
    v0, v1, v2 = mesh[:, 0], mesh[:, 1], mesh[:, 2]
    normals = np.cross(v1 - v0, v2 - v0)
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    lengths[lengths == 0] = 1.0
    normals = normals / lengths
    shade = np.clip(np.abs(normals @ _LIGHT_DIRECTION), _MIN_SHADE, 1.0)
    colors = _BASE_COLOR[None, :] * shade[:, None]
    if darken:
        colors = colors * _HOLE_SHADE_FACTOR
    return np.clip(colors, 0.0, 1.0)


def _is_hole_wall(face) -> bool:
    if face.geom_type != GeomType.CYLINDER:
        return False
    radius = getattr(face, "radius", None)
    if radius is None:
        return False
    return abs(radius - p.HOLE_DIAMETER_MM / 2) <= 0.01


def render_preview_png(part: Part, path: Path = PREVIEW_PATH) -> RenderOutcome:
    """Render an isometric, light-background PNG preview of ``part``.

    Never raises: any failure is captured and returned as a failed
    :class:`RenderOutcome` so callers can report it without aborting the
    rest of the export pipeline.
    """
    try:
        return _render(part, path)
    except Exception as exc:  # noqa: BLE001 - deliberately captured for the report
        return RenderOutcome(status="failed", path=str(path), error=str(exc))


def _render(part: Part, path: Path) -> RenderOutcome:
    import matplotlib

    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    faces = list(part.faces())
    if not faces:
        return RenderOutcome(status="failed", path=str(path), error="Part has no faces to render.")

    face_layers: list[tuple[float, np.ndarray, bool]] = []
    for face in faces:
        mesh = _face_mesh(face, _TESSELLATION_TOLERANCE_MM)
        if mesh is None:
            continue
        avg_z = float(mesh[:, :, 2].mean())
        face_layers.append((avg_z, mesh, _is_hole_wall(face)))

    if not face_layers:
        return RenderOutcome(
            status="failed", path=str(path), error="Tessellation produced no triangles."
        )

    face_layers.sort(key=lambda item: item[0])

    bbox = part.bounding_box()

    fig = plt.figure(
        figsize=(_FIGURE_SIZE_INCHES, _FIGURE_SIZE_INCHES),
        dpi=_FIGURE_DPI,
        facecolor="white",
    )
    ax = fig.add_subplot(111, projection="3d")
    ax.computed_zorder = False
    ax.set_facecolor("white")

    for order, (_avg_z, mesh, is_hole) in enumerate(face_layers):
        colors = _shade_triangles(mesh, darken=is_hole)
        collection = Poly3DCollection(
            mesh,
            facecolor=colors,
            edgecolor=(0.15, 0.15, 0.15, 0.5),
            linewidths=0.15,
        )
        collection.set_zorder(order)
        ax.add_collection3d(collection)

    ax.set_xlim(bbox.min.X, bbox.max.X)
    ax.set_ylim(bbox.min.Y, bbox.max.Y)
    ax.set_zlim(bbox.min.Z, bbox.max.Z)
    ax.set_box_aspect((bbox.size.X, bbox.size.Y, max(bbox.size.Z, bbox.size.X * 0.15)))
    ax.view_init(elev=_ISOMETRIC_ELEVATION_DEG, azim=_ISOMETRIC_AZIMUTH_DEG)
    ax.set_axis_off()

    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(pad=0)
    fig.savefig(path, facecolor="white")
    plt.close(fig)

    if not path.exists() or path.stat().st_size == 0:
        return RenderOutcome(
            status="failed", path=str(path), error="Figure save produced no file / empty file."
        )
    return RenderOutcome(status="passed", path=str(path))


def existing_preview_outcome(path: Path = PREVIEW_PATH) -> RenderOutcome:
    """Check whether a previously rendered preview exists, without rendering.

    Used by ``cad_project.cli validate`` as opposed to ``render``/``all``.
    """
    if path.exists() and path.stat().st_size > 0:
        return RenderOutcome(status="passed", path=str(path))
    return RenderOutcome(
        status="failed",
        path=str(path),
        error=f"Preview file not found at {path}. Run `render` or `all` first.",
    )


# ---------------------------------------------------------------------------
# Multi-part presentation renders (opt-in; render_preview_png is unchanged).
# ---------------------------------------------------------------------------

_SCENE_TESSELLATION_TOLERANCE_MM = 0.15
# Painter's sorting by triangle centroid is only reliable for small
# triangles; long slivers (e.g. full-height strips of a cylinder wall) are
# bisected along their longest edge until no edge exceeds this length.
_SCENE_MAX_EDGE_MM = 5.0


def _bisect_long_triangles(tris: np.ndarray, max_edge: float) -> np.ndarray:
    for _ in range(12):
        e = np.stack(
            [
                np.linalg.norm(tris[:, 1] - tris[:, 0], axis=1),
                np.linalg.norm(tris[:, 2] - tris[:, 1], axis=1),
                np.linalg.norm(tris[:, 0] - tris[:, 2], axis=1),
            ],
            axis=1,
        )
        longest = e.argmax(axis=1)
        too_long = e.max(axis=1) > max_edge
        if not too_long.any():
            break
        keep, split = tris[~too_long], tris[too_long]
        k = longest[too_long]
        # Rotate vertices so the longest edge is (v0, v1), then split at its midpoint.
        idx = np.stack([k, (k + 1) % 3, (k + 2) % 3], axis=1)
        r = np.take_along_axis(split, idx[:, :, None].repeat(3, axis=2), axis=1)
        mid = (r[:, 0] + r[:, 1]) / 2
        a = np.stack([r[:, 0], mid, r[:, 2]], axis=1)
        b = np.stack([mid, r[:, 1], r[:, 2]], axis=1)
        tris = np.concatenate([keep, a, b])
    return tris


def render_scene_png(
    items: Sequence[tuple[Part | np.ndarray, tuple[float, float, float]]],
    path: Path,
    *,
    elevation_deg: float = 25.0,
    azimuth_deg: float = 45.0,
    size_px: int = 1400,
    edge_alpha: float = 0.0,
) -> RenderOutcome:
    """Render several solids, each in its own colour, into one PNG. An item
    may also be a ready triangle mesh: an ``(n, 3, 3)`` array of vertices.

    Unlike :func:`render_preview_png` (which keeps the bracket-specific
    per-face Z ordering, see the module docstring), all triangles of the
    scene go into one collection that matplotlib depth-sorts per triangle
    along the actual view direction. With a fine tessellation this hides
    back faces correctly on curved, textured and multi-part geometry.
    Never raises; failures are returned as a failed :class:`RenderOutcome`.
    """
    try:
        return _render_scene(items, path, elevation_deg, azimuth_deg, size_px, edge_alpha)
    except Exception as exc:  # noqa: BLE001 - deliberately captured for the report
        return RenderOutcome(status="failed", path=str(path), error=str(exc))


def _scene_face_mesh(face) -> np.ndarray | None:  # noqa: ANN001
    """Tessellate finely; retry coarser for faces OCCT cannot mesh finely
    (seen on small text glyph faces)."""
    for tolerance in (_SCENE_TESSELLATION_TOLERANCE_MM, 0.5, 1.0):
        try:
            return _face_mesh(face, tolerance)
        except AttributeError:
            continue
    return None


def _render_scene(items, path, elevation_deg, azimuth_deg, size_px, edge_alpha) -> RenderOutcome:  # noqa: ANN001
    import matplotlib

    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    meshes: list[np.ndarray] = []
    colors: list[np.ndarray] = []
    lo = np.full(3, np.inf)
    hi = np.full(3, -np.inf)
    elev, azim = np.radians(elevation_deg), np.radians(azimuth_deg)
    eye = np.array([np.cos(elev) * np.cos(azim), np.cos(elev) * np.sin(azim), np.sin(elev)])
    light = 0.55 * eye + 0.45 * np.array([0.0, 0.0, 1.0])
    light = light / np.linalg.norm(light)
    for part, rgb in items:
        base = np.asarray(rgb, dtype=float)
        if isinstance(part, np.ndarray):  # a ready triangle mesh, (n, 3, 3)
            face_meshes = [_bisect_long_triangles(part, _SCENE_MAX_EDGE_MM)]
        else:
            face_meshes = []
            for face in part.faces():
                mesh = _scene_face_mesh(face)
                if mesh is not None:
                    face_meshes.append(_bisect_long_triangles(mesh, _SCENE_MAX_EDGE_MM))
        for mesh in face_meshes:
            v0, v1, v2 = mesh[:, 0], mesh[:, 1], mesh[:, 2]
            normals = np.cross(v1 - v0, v2 - v0)
            lengths = np.linalg.norm(normals, axis=1, keepdims=True)
            lengths[lengths == 0] = 1.0
            normals = normals / lengths
            shade = 0.35 + 0.65 * np.abs(normals @ light)
            meshes.append(mesh)
            colors.append(np.clip(base[None, :] * shade[:, None], 0.0, 1.0))
            lo = np.minimum(lo, mesh.reshape(-1, 3).min(axis=0))
            hi = np.maximum(hi, mesh.reshape(-1, 3).max(axis=0))
    if not meshes:
        return RenderOutcome(status="failed", path=str(path), error="Nothing to render.")

    all_tris = np.concatenate(meshes)
    all_colors = np.concatenate(colors)
    # Painter's order (far -> near) along the view direction.
    order = np.argsort(all_tris.mean(axis=1) @ eye)
    all_tris, all_colors = all_tris[order], all_colors[order]

    dpi = 200
    fig = plt.figure(figsize=(size_px / dpi, size_px / dpi), dpi=dpi, facecolor="white")
    ax = fig.add_subplot(111, projection="3d")
    ax.computed_zorder = False
    collection = Poly3DCollection(
        all_tris,
        facecolors=all_colors,
        edgecolors=(0.1, 0.1, 0.1, edge_alpha),
        linewidths=0.1 if edge_alpha > 0 else 0.0,
        zsort="average",
    )
    ax.add_collection3d(collection)
    size = hi - lo
    ax.set_xlim(lo[0], hi[0])
    ax.set_ylim(lo[1], hi[1])
    ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect(tuple(np.maximum(size, size.max() * 0.05)))
    ax.view_init(elev=elevation_deg, azim=azimuth_deg)
    ax.set_axis_off()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    if not path.exists() or path.stat().st_size == 0:
        return RenderOutcome(status="failed", path=str(path), error="Empty render file.")
    return RenderOutcome(status="passed", path=str(path))
