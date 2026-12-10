"""Triangle meshes of B-rep solids and their robust union (manifold3d).

Generic: any Build123d / OCCT solid. Used where an OCCT boolean of many
freeform (B-spline) faces is unreliable — the solids are meshed one by one
(always reliable for a single valid solid) and united on the mesh, which
manifold3d guarantees to be closed and manifold.
"""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

_WELD_DECIMALS = 5  # vertices of neighbouring faces coincide to < 1e-5 mm


@dataclass(frozen=True)
class TriangleMesh:
    vertices: np.ndarray  # (n, 3) float64, mm
    faces: np.ndarray  # (m, 3) int64, counter-clockwise seen from outside


@dataclass(frozen=True)
class MeshCheck:
    triangles: int
    components: int
    open_or_shared_edges: int  # edges not used by exactly two triangles
    inconsistent_edges: int  # edges used twice in the same direction
    degenerate_triangles: int
    volume_mm3: float
    bbox_min: tuple[float, float, float]
    bbox_max: tuple[float, float, float]
    max_overhang_deg: float  # downward-facing triangles off the bed, from vertical

    @property
    def watertight(self) -> bool:
        return (self.components == 1 and self.open_or_shared_edges == 0
                and self.inconsistent_edges == 0 and self.degenerate_triangles == 0)


def solid_mesh(shape: Any, tolerance_mm: float, angular_tolerance_rad: float) -> TriangleMesh:
    """Mesh one solid (absolute chordal deflection); faces welded along
    their shared edges. Raises if any face could not be meshed."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS

    wrapped = getattr(shape, "wrapped", shape)
    BRepMesh_IncrementalMesh(wrapped, tolerance_mm, False, angular_tolerance_rad, True).Perform()
    verts: list[np.ndarray] = []
    faces: list[np.ndarray] = []
    offset = 0
    explorer = TopExp_Explorer(wrapped, TopAbs_FACE)
    while explorer.More():
        face = TopoDS.Face(explorer.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        if tri is None:
            raise RuntimeError("a face could not be meshed")
        trsf = loc.Transformation()
        pts = [tri.Node(i).Transformed(trsf) for i in range(1, tri.NbNodes() + 1)]
        verts.append(np.array([(p.X(), p.Y(), p.Z()) for p in pts]))
        idx = np.array([tri.Triangle(i).Get() for i in range(1, tri.NbTriangles() + 1)]) - 1
        if face.Orientation() == TopAbs_REVERSED:
            idx = idx[:, [0, 2, 1]]
        faces.append(idx + offset)
        offset += len(pts)
        explorer.Next()
    v = np.concatenate(verts)
    f = np.concatenate(faces)
    welded, inverse = np.unique(v.round(_WELD_DECIMALS), axis=0, return_inverse=True)
    f = inverse.reshape(-1)[f]
    keep = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    return TriangleMesh(welded, f[keep])


def union_meshes(meshes: list[TriangleMesh], *, fill_voids: bool = False) -> TriangleMesh:
    """Boolean union of closed meshes (manifold3d); raises on a non-manifold
    input or result. ``fill_voids`` drops enclosed pockets (inner shells,
    negative volume) — they become material."""
    import manifold3d as mf

    solids = []
    for i, m in enumerate(meshes):
        solid = mf.Manifold(mf.Mesh(vert_properties=m.vertices.astype(np.float32),
                                    tri_verts=m.faces.astype(np.uint32)))
        if solid.status() != mf.Error.NoError:
            raise RuntimeError(f"mesh {i} is not a closed manifold: {solid.status()}")
        solids.append(solid)
    union = mf.Manifold.batch_boolean(solids, mf.OpType.Add)
    if union.status() != mf.Error.NoError:
        raise RuntimeError(f"mesh union failed: {union.status()}")
    out = union.to_mesh()
    mesh = TriangleMesh(np.asarray(out.vert_properties, dtype=np.float64)[:, :3],
                        np.asarray(out.tri_verts, dtype=np.int64))
    return _drop_voids(mesh) if fill_voids else mesh


def _components(mesh: TriangleMesh) -> np.ndarray:
    """Component label of every triangle (triangles sharing a vertex)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    f = mesh.faces
    n = len(mesh.vertices)
    rows = np.concatenate([f[:, 0], f[:, 1]])
    cols = np.concatenate([f[:, 1], f[:, 2]])
    graph = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n))
    _count, labels = connected_components(graph, directed=False)
    return np.asarray(labels[f[:, 0]])


def _signed_volumes(mesh: TriangleMesh, labels: np.ndarray) -> dict[int, float]:
    tri = mesh.vertices[mesh.faces]
    vol = np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])) / 6
    return {int(k): float(vol[labels == k].sum()) for k in np.unique(labels)}


def _drop_voids(mesh: TriangleMesh) -> TriangleMesh:
    """Remove enclosed pockets: inner shells (negative signed volume)."""
    labels = _components(mesh)
    keep_labels = [k for k, vol in _signed_volumes(mesh, labels).items() if vol > 0]
    keep = np.isin(labels, keep_labels)
    used, faces = np.unique(mesh.faces[keep], return_inverse=True)
    return TriangleMesh(mesh.vertices[used], faces.reshape(-1, 3))


def check_mesh(mesh: TriangleMesh, *, bed_eps_mm: float = 0.05) -> MeshCheck:
    """Topology (closed, consistently oriented, one body), volume, bbox and
    the steepest downward-facing triangle above the bed."""
    v, f = mesh.vertices, mesh.faces
    tri = v[f]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area2 = np.linalg.norm(cross, axis=1)
    directed = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    _u, undirected_count = np.unique(np.sort(directed, axis=1), axis=0, return_counts=True)
    _d, directed_count = np.unique(directed, axis=0, return_counts=True)
    components = len(np.unique(_components(mesh)))
    used = np.unique(f)
    z_bed = float(v[:, 2].min())
    normals = cross / np.maximum(area2, 1e-300)[:, None]
    above = tri[:, :, 2].max(axis=1) > z_bed + bed_eps_mm
    down = np.clip(-normals[:, 2], 0.0, 1.0)
    overhang = float(np.degrees(np.arcsin(down[above & (area2 > 1e-12)].max(initial=0.0))))
    volume = float(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6)
    return MeshCheck(
        triangles=len(f),
        components=components,
        open_or_shared_edges=int((undirected_count != 2).sum()),
        inconsistent_edges=int((directed_count > 1).sum()),
        degenerate_triangles=int((area2 <= 1e-12).sum()),
        volume_mm3=volume,
        bbox_min=tuple(float(x) for x in v[used].min(axis=0)),  # type: ignore[arg-type]
        bbox_max=tuple(float(x) for x in v[used].max(axis=0)),  # type: ignore[arg-type]
        max_overhang_deg=overhang if math.isfinite(overhang) else 90.0,
    )


def write_stl(mesh: TriangleMesh, path: Path) -> None:
    """Binary STL."""
    tri = mesh.vertices[mesh.faces]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    normals = cross / np.maximum(np.linalg.norm(cross, axis=1), 1e-300)[:, None]
    records = np.zeros(len(tri), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")])
    records["n"] = normals
    records["v"] = tri
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as fh:
        fh.write(b"binary STL".ljust(80, b" "))
        fh.write(struct.pack("<I", len(tri)))
        fh.write(records.tobytes())


def overhang_area_mm2(mesh: TriangleMesh, angle_deg: float, *, bed_eps_mm: float = 0.05) -> float:
    """Total area of the triangles off the bed that face downwards more
    steeply than ``angle_deg`` from vertical."""
    tri = mesh.vertices[mesh.faces]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area2 = np.linalg.norm(cross, axis=1)
    down = -cross[:, 2] / np.maximum(area2, 1e-300)
    above = tri[:, :, 2].max(axis=1) > mesh.vertices[:, 2].min() + bed_eps_mm
    steep = above & (down > math.sin(math.radians(angle_deg)))
    return float(area2[steep].sum() / 2)
