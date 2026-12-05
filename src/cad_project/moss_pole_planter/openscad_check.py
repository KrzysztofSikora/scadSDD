"""Checks the generated OpenSCAD source against the Build123d parts (REQ-025).

OpenSCAD (``openscad`` on PATH) renders every part of the generated file to
STL; each mesh is measured (:mod:`cad_project.stl_mesh`) and compared with
the print-oriented Build123d part: volume, surface area, bounding box, and
point membership — random points in the bounding box plus points in the
thread zones, where a wrong helix phase or hand would show up as ~50 %
disagreement. Infeasible looks must be refused by the file's ``assert()``
with the same message as ``derive_dimensions()``.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from build123d import Part

from cad_project.measurements import measure
from cad_project.moss_pole_planter.openscad import PART_CHOICES, render_scad
from cad_project.moss_pole_planter.parameters import Dimensions
from cad_project.stl_mesh import Triangles, measure_mesh, points_inside, read_stl

#: Comparison limits — set by the approximation of the OpenSCAD mesh, not by
#: the result (decisions.md v4.1.0): polygonal circles ($fn = 180, small holes
#: $fn = 48), 72 helix steps per turn, a ruled twist skin of 72 sections.
VOLUME_REL_TOL = 0.005
AREA_REL_TOL = 0.01
BBOX_TOL_MM = 0.15
MEMBERSHIP_TOL = 0.02          # share of sample points classified differently
REFERENCE_MESH_TOL_MM = 0.02   # tessellation of the Build123d part for membership
RANDOM_POINTS = 1500
BAND_POINTS = 600
RENDER_TIMEOUT_S = 900

#: Looks that must be refused (customizer overrides → message fragment of derive_dimensions()).
INFEASIBLE_LOOKS: tuple[tuple[dict[str, float], str], ...] = (
    ({"window_tilt_deg": 30}, "Leaf window overhang"),
    ({"windows_per_row": 12}, "Web between windows"),
    ({"window_width": 25}, "smaller than its length"),
    ({"twist_rib_height": 8, "twist_angle_deg": 360}, "Twist rib overhang"),
)


def openscad_binary() -> str | None:
    return shutil.which("openscad")


@dataclass(frozen=True)
class RenderResult:
    part: str
    returncode: int
    stl: Path
    log: str


def _scad_value(v: float | str) -> str:
    return f'"{v}"' if isinstance(v, str) else repr(v)


def render(scad: Path, out: Path, part: str, defines: dict[str, Any] | None = None) -> RenderResult:
    exe = openscad_binary()
    if exe is None:
        raise FileNotFoundError("openscad is not installed (needed to check the .scad file).")
    args = [exe, "-o", str(out), "-D", f'part="{part}"']
    for k, v in (defines or {}).items():
        args += ["-D", f"{k}={_scad_value(v)}"]
    args.append(str(scad))
    proc = subprocess.run(args, capture_output=True, text=True, timeout=RENDER_TIMEOUT_S, check=False)
    return RenderResult(part, proc.returncode, out, proc.stdout + proc.stderr)


def _tri(part: Part) -> Triangles:
    verts, faces = part.tessellate(REFERENCE_MESH_TOL_MM)
    v = np.array([[p.X, p.Y, p.Z] for p in verts], dtype=np.float64)
    return v[np.array(faces, dtype=np.int64)]


def _bands(d: Dimensions, name: str, ref: Part) -> list[tuple[str, float, float, float, float]]:
    """Thread zones in print coordinates: (label, r0, r1, z0, z1)."""
    t = d.thread
    male = ("male", t.male_root_r_mm, t.male_apex_r_mm)
    female = ("female", t.female_bore_r_mm, t.female_root_r_mm)
    top = ref.bounding_box().max.Z
    fl, E = t.female_length_mm, t.engagement_mm
    zones: dict[str, list[tuple[tuple[str, float, float], float, float]]] = {
        "segment": [(male, 0.0, E), (female, top - fl, top)],
        "reservoir": [(male, 0.0, E), (female, top - fl, top)],
        "stem": [(male, 0.0, E), (female, d.stem.thread_start_z_mm, top)],
        "lid": [(male, top - E, top)],
        "insert": [(female, d.cover.socket_top_z_mm - fl - d.cover.column_bottom_z_mm,
                    d.cover.socket_top_z_mm - d.cover.column_bottom_z_mm)],
    }
    return [(lab, r0, r1, z0, z1) for (lab, r0, r1), z0, z1 in zones.get(name, [])]


def compare(d: Dimensions, name: str, ref: Part, mesh: Triangles, seed: int = 0) -> dict[str, Any]:
    """Measured comparison of one OpenSCAD mesh with its Build123d part."""
    rm, mm = measure(ref), measure_mesh(mesh)
    bb = ref.bounding_box()
    lo = np.array([bb.min.X, bb.min.Y, bb.min.Z])
    hi = np.array([bb.max.X, bb.max.Y, bb.max.Z])
    bbox_dev = float(max(np.abs(lo - np.array(mm.bbox_min)).max(), np.abs(hi - np.array(mm.bbox_max)).max()))
    rng = np.random.default_rng(seed)
    ref_tri = _tri(ref)
    samples = {"random": lo + rng.random((RANDOM_POINTS, 3)) * (hi - lo)}
    for lab, r0, r1, z0, z1 in _bands(d, name, ref):
        margin = 0.05
        r = r0 + margin + rng.random(BAND_POINTS) * (r1 - r0 - 2 * margin)
        a = rng.random(BAND_POINTS) * 2 * np.pi
        z = z0 + rng.random(BAND_POINTS) * (z1 - z0)
        samples[f"{lab}_thread"] = np.c_[r * np.cos(a), r * np.sin(a), z]
    disagree = {k: round(float(np.mean(points_inside(mesh, pts) != points_inside(ref_tri, pts))), 4)
                for k, pts in samples.items()}
    vol_dev = mm.volume_mm3 / rm.volume_mm3 - 1
    area_dev = mm.surface_area_mm2 / rm.surface_area_mm2 - 1
    ok = (abs(vol_dev) <= VOLUME_REL_TOL and abs(area_dev) <= AREA_REL_TOL
          and bbox_dev <= BBOX_TOL_MM and all(v <= MEMBERSHIP_TOL for v in disagree.values()))
    return {"ok": ok, "volume_dev_pct": round(100 * vol_dev, 3), "area_dev_pct": round(100 * area_dev, 3),
            "bbox_dev_mm": round(bbox_dev, 4), "membership_disagreement": disagree,
            "triangles": mm.triangles}


def check_openscad(d: Dimensions, printed: dict[str, Part]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Render and compare every part, then try the infeasible looks.

    Returns ``(matches, refusals)``, each with an ``ok`` flag.
    """
    if openscad_binary() is None:
        msg = "openscad not installed — the .scad file cannot be checked"
        return {"ok": False, "error": msg}, {"ok": False, "error": msg}
    with tempfile.TemporaryDirectory(prefix="moss-scad-") as tmp:
        scad = Path(tmp) / "model.scad"
        scad.write_text(render_scad(d), encoding="utf-8")
        jobs: list[tuple[str, Path, dict[str, float] | None]] = [
            (n, Path(tmp) / f"{n}.stl", None) for n in PART_CHOICES]
        jobs += [(f"infeasible-{i}", Path(tmp) / f"bad{i}.stl", defs)
                 for i, (defs, _) in enumerate(INFEASIBLE_LOOKS)]
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(
                lambda j: render(scad, j[1], "sieve" if j[0].startswith("infeasible") else j[0], j[2]),
                jobs))
        by_job = dict(zip([j[0] for j in jobs], results, strict=True))
        matches: dict[str, Any] = {}
        for n in PART_CHOICES:
            r = by_job[n]
            if r.returncode != 0 or not r.stl.is_file():
                matches[n] = {"ok": False, "error": r.log.strip().splitlines()[-3:]}
                continue
            matches[n] = compare(d, n, printed[n], read_stl(r.stl))
        matches_ok = all(v["ok"] for v in matches.values())
        refusals: dict[str, Any] = {}
        for i, (defs, fragment) in enumerate(INFEASIBLE_LOOKS):
            r = by_job[f"infeasible-{i}"]
            refused = r.returncode != 0 and not r.stl.is_file() and fragment in r.log
            refusals[", ".join(f"{k}={v}" for k, v in defs.items())] = {
                "refused": refused, "message_fragment": fragment}
        refusals_ok = all(v["refused"] for v in refusals.values())
    return ({"ok": matches_ok, "parts": matches},
            {"ok": refusals_ok, "looks": refusals})


__all__ = ["INFEASIBLE_LOOKS", "check_openscad", "compare", "openscad_binary", "render"]
