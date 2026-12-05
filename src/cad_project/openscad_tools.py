"""Generic helpers for checking a generated OpenSCAD file against a Build123d part.

* :func:`render` runs the ``openscad`` CLI with ``-D`` overrides and returns
  the exit code, STL path and log (an ``assert()`` failure = non-zero exit,
  no STL).
* :func:`compare_mesh` measures an OpenSCAD mesh against the reference part:
  volume, surface area, bounding box and point membership (random points in
  the bounding box plus any extra sample sets, e.g. thread zones).

Used by every model that ships a MakerWorld ``.scad`` (generated on demand).
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from build123d import Part
from numpy.typing import NDArray

from cad_project.measurements import measure
from cad_project.stl_mesh import Triangles, measure_mesh, points_inside

RENDER_TIMEOUT_S = 900
REFERENCE_MESH_TOL_MM = 0.02   # tessellation of the Build123d part for the membership test


@dataclass(frozen=True)
class MeshTolerances:
    volume_rel: float
    area_rel: float
    bbox_mm: float
    membership: float          # share of sample points classified differently
    random_points: int = 1500


@dataclass(frozen=True)
class RenderResult:
    returncode: int
    stl: Path
    log: str


def openscad_binary() -> str | None:
    return shutil.which("openscad")


def _scad_value(v: Any) -> str:
    return f'"{v}"' if isinstance(v, str) else repr(v)


def render(scad: Path, out: Path, defines: dict[str, Any] | None = None) -> RenderResult:
    exe = openscad_binary()
    if exe is None:
        raise FileNotFoundError("openscad is not installed (needed to check the .scad file).")
    args = [exe, "-o", str(out)]
    for k, v in (defines or {}).items():
        args += ["-D", f"{k}={_scad_value(v)}"]
    args.append(str(scad))
    proc = subprocess.run(args, capture_output=True, text=True, timeout=RENDER_TIMEOUT_S, check=False)
    return RenderResult(proc.returncode, out, proc.stdout + proc.stderr)


def reference_triangles(part: Part, tol_mm: float = REFERENCE_MESH_TOL_MM) -> Triangles:
    verts, faces = part.tessellate(tol_mm)
    v = np.array([[q.X, q.Y, q.Z] for q in verts], dtype=np.float64)
    return v[np.array(faces, dtype=np.int64)]


def compare_mesh(ref: Part, mesh: Triangles, tol: MeshTolerances,
                 extra_samples: dict[str, NDArray[np.float64]] | None = None,
                 seed: int = 0) -> dict[str, Any]:
    """Measured comparison of one OpenSCAD mesh with its Build123d part."""
    rm, mm = measure(ref), measure_mesh(mesh)
    bb = ref.bounding_box()
    lo = np.array([bb.min.X, bb.min.Y, bb.min.Z])
    hi = np.array([bb.max.X, bb.max.Y, bb.max.Z])
    bbox_dev = float(max(np.abs(lo - np.array(mm.bbox_min)).max(), np.abs(hi - np.array(mm.bbox_max)).max()))
    rng = np.random.default_rng(seed)
    samples = {"random": lo + rng.random((tol.random_points, 3)) * (hi - lo)}
    samples.update(extra_samples or {})
    ref_tri = reference_triangles(ref)
    disagree = {k: round(float(np.mean(points_inside(mesh, pts) != points_inside(ref_tri, pts))), 4)
                for k, pts in samples.items()}
    vol_dev = mm.volume_mm3 / rm.volume_mm3 - 1
    area_dev = mm.surface_area_mm2 / rm.surface_area_mm2 - 1
    ok = (abs(vol_dev) <= tol.volume_rel and abs(area_dev) <= tol.area_rel
          and bbox_dev <= tol.bbox_mm and all(v <= tol.membership for v in disagree.values()))
    return {"ok": ok, "volume_dev_pct": round(100 * vol_dev, 3), "area_dev_pct": round(100 * area_dev, 3),
            "bbox_dev_mm": round(bbox_dev, 4), "membership_disagreement": disagree,
            "triangles": mm.triangles}


__all__ = ["MeshTolerances", "RenderResult", "compare_mesh", "openscad_binary", "reference_triangles",
           "render"]
