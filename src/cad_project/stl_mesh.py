"""Generic triangle-mesh utilities for STL files produced outside Build123d (e.g. OpenSCAD).

Reads ASCII or binary STL into a ``(n, 3, 3)`` array and measures it exactly
as a mesh: volume (divergence theorem), surface area, bounding box and
point membership (ray parity along +Z). Used to compare an independently
generated mesh with the Build123d reference part — never to produce
reference values.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

Triangles = NDArray[np.float64]


def read_stl(path: Path) -> Triangles:
    data = path.read_bytes()
    if data[:5].lower() == b"solid" and b"facet" in data[:1024]:
        nums = [line.split()[1:] for line in data.decode("ascii", "replace").splitlines()
                if line.strip().startswith("vertex")]
        arr = np.array(nums, dtype=np.float64)
        return arr.reshape(-1, 3, 3)
    (count,) = struct.unpack_from("<I", data, 80)
    rec = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]),
                        count=count, offset=84)
    return rec["v"].astype(np.float64)


@dataclass(frozen=True)
class MeshMeasurements:
    triangles: int
    volume_mm3: float
    surface_area_mm2: float
    bbox_min: tuple[float, float, float]
    bbox_max: tuple[float, float, float]

    @property
    def bbox_size(self) -> tuple[float, float, float]:
        return (self.bbox_max[0] - self.bbox_min[0], self.bbox_max[1] - self.bbox_min[1],
                self.bbox_max[2] - self.bbox_min[2])


def measure_mesh(tri: Triangles) -> MeshMeasurements:
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    volume = float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)
    area = float(np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2.0)
    pts = tri.reshape(-1, 3)
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    return MeshMeasurements(len(tri), volume, area, (float(lo[0]), float(lo[1]), float(lo[2])),
                            (float(hi[0]), float(hi[1]), float(hi[2])))


def points_inside(tri: Triangles, points: NDArray[np.float64], chunk: int = 256) -> NDArray[np.bool_]:
    """Membership of each point: parity of mesh crossings of the ray from it along +Z.

    The ray direction is nudged off the axes so it does not run along mesh
    edges of revolved geometry.
    """
    d = np.array([1e-4, 2.3e-4, 1.0])
    d /= np.linalg.norm(d)
    v0, e1, e2 = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    h = np.cross(np.broadcast_to(d, e2.shape), e2)
    det = np.einsum("ij,ij->i", e1, h)
    ok = np.abs(det) > 1e-12
    v0, e1, e2, h, det = v0[ok], e1[ok], e2[ok], h[ok], det[ok]
    inv = 1.0 / det
    q_cross = None
    out = np.zeros(len(points), dtype=bool)
    for start in range(0, len(points), chunk):
        p = points[start:start + chunk]
        s = p[:, None, :] - v0[None, :, :]                          # (P, T, 3)
        u = np.einsum("ptk,tk->pt", s, h) * inv
        q_cross = np.cross(s, e1[None, :, :])
        v = np.einsum("k,ptk->pt", d, q_cross) * inv
        t = np.einsum("ptk,tk->pt", q_cross, e2) * inv
        hit = (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
        out[start:start + chunk] = (hit.sum(axis=1) % 2) == 1
    return out


__all__ = ["MeshMeasurements", "Triangles", "measure_mesh", "points_inside", "read_stl"]
