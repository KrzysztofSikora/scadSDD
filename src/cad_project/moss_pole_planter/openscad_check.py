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

import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from build123d import Part

from cad_project import openscad_tools as _tools
from cad_project.moss_pole_planter.openscad import PART_CHOICES, render_scad
from cad_project.moss_pole_planter.parameters import Dimensions
from cad_project.stl_mesh import Triangles, read_stl

#: Comparison limits — set by the approximation of the OpenSCAD mesh, not by
#: the result (decisions.md v4.1.0): polygonal circles ($fn = 180, small holes
#: $fn = 48), 72 helix steps per turn, a ruled twist skin of 72 sections.
VOLUME_REL_TOL = 0.005
AREA_REL_TOL = 0.01
BBOX_TOL_MM = 0.15
MEMBERSHIP_TOL = 0.02          # share of sample points classified differently
RANDOM_POINTS = 1500
BAND_POINTS = 600
_TOL = _tools.MeshTolerances(VOLUME_REL_TOL, AREA_REL_TOL, BBOX_TOL_MM, MEMBERSHIP_TOL, RANDOM_POINTS)
openscad_binary = _tools.openscad_binary

#: Looks that must be refused (customizer overrides → message fragment of derive_dimensions()).
INFEASIBLE_LOOKS: tuple[tuple[dict[str, float], str], ...] = (
    ({"window_tilt_deg": 30}, "Leaf window overhang"),
    ({"windows_per_row": 12}, "Web between windows"),
    ({"window_width": 25}, "smaller than its length"),
    ({"twist_rib_height": 8, "twist_angle_deg": 360}, "Twist rib overhang"),
)


@dataclass(frozen=True)
class RenderResult:
    part: str
    returncode: int
    stl: Path
    log: str


def render(scad: Path, out: Path, part: str, defines: dict[str, Any] | None = None) -> RenderResult:
    r = _tools.render(scad, out, {"part": part, **(defines or {})})
    return RenderResult(part, r.returncode, r.stl, r.log)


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
    """Measured comparison of one OpenSCAD mesh with its Build123d part (+ thread zones)."""
    rng = np.random.default_rng(seed + 1)
    extra = {}
    for lab, r0, r1, z0, z1 in _bands(d, name, ref):
        margin = 0.05
        r = r0 + margin + rng.random(BAND_POINTS) * (r1 - r0 - 2 * margin)
        a = rng.random(BAND_POINTS) * 2 * np.pi
        z = z0 + rng.random(BAND_POINTS) * (z1 - z0)
        extra[f"{lab}_thread"] = np.c_[r * np.cos(a), r * np.sin(a), z]
    return _tools.compare_mesh(ref, mesh, _TOL, extra, seed)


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
