"""Checks the generated rosette ``.scad`` against the Build123d model (on demand).

Every outline × profile combination with the default sizes, plus a few
other sizes from the Customizer ranges, is rendered (``part = "half"``) and
compared with :func:`cad_project.pipe_rosette.model.build_model` for the
same values: volume, area, bounding box, point membership (random + snap
window and hook zone). Infeasible settings must be refused by ``assert()``
with the same message as ``derive_dimensions()``.
"""

from __future__ import annotations

import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from cad_project import openscad_tools as tools
from cad_project.parameters import SpecificationError
from cad_project.pipe_rosette import parameters as p
from cad_project.pipe_rosette.model import build_model
from cad_project.pipe_rosette.openscad import render_scad
from cad_project.stl_mesh import read_stl

#: Limits from the mesh approximation ($fn = 180 circles; flat faces are exact) — decisions.md.
TOLERANCES = tools.MeshTolerances(volume_rel=0.005, area_rel=0.01, bbox_mm=0.1, membership=0.02)
SNAP_POINTS = 800

#: Configurations compared besides the six default combinations.
EXTRA_CONFIGS: tuple[dict[str, Any], ...] = (
    {"outline": "round", "profile": "rounded", "pipe_diameter": 22.0, "rosette_diameter": 80.0,
     "thickness": 12.0, "edge_thickness": 4.0},
    {"outline": "hex", "profile": "chamfer", "pipe_diameter": 12.0, "rosette_diameter": 50.0,
     "thickness": 9.0, "plateau_width": 6.0},
)
#: Settings that must be refused (overrides → message fragment of derive_dimensions()).
INFEASIBLE: tuple[tuple[dict[str, Any], str], ...] = (
    ({"profile": "flat", "thickness": 6.0}, "too thin for the snap"),
    ({"pipe_diameter": 40.0}, "Snap window does not fit"),
    ({"rosette_diameter": 24.0}, "too small for the pipe hole"),
    ({"edge_thickness": 12.0}, "edge_thickness must be"),
)


def configs() -> list[dict[str, Any]]:
    return [{"outline": o, "profile": pr} for o in p.OUTLINES for pr in p.PROFILES] + list(EXTRA_CONFIGS)


def _label(cfg: dict[str, Any]) -> str:
    return ", ".join(f"{k}={v}" for k, v in cfg.items())


def _snap_samples(cfg: dict[str, Any], seed: int) -> dict[str, np.ndarray]:
    """Points around the hook (+X, Y < 0) and the window (−X, Y > 0)."""
    s = p.derive_dimensions(**cfg).snap
    rng = np.random.default_rng(seed)
    w, top = s.window_half_w_mm + 0.5, s.roof_apex_z_mm + 0.5
    n = SNAP_POINTS
    hook = np.c_[s.x_mm - w + rng.random(n) * 2 * w, -s.window_depth_mm - 0.5 + rng.random(n) * (s.window_depth_mm + 1),
                 rng.random(n) * top]
    window = np.c_[-s.x_mm - w + rng.random(n) * 2 * w, -0.5 + rng.random(n) * (s.window_depth_mm + 1),
                   rng.random(n) * top]
    return {"hook": hook, "window": window}


def check_openscad() -> tuple[dict[str, Any], dict[str, Any]]:
    if tools.openscad_binary() is None:
        msg = "openscad not installed — the .scad file cannot be checked"
        return {"ok": False, "error": msg}, {"ok": False, "error": msg}
    with tempfile.TemporaryDirectory(prefix="rosette-scad-") as tmp:
        scad = Path(tmp) / "rosette.scad"
        scad.write_text(render_scad(), encoding="utf-8")
        jobs = [(f"ok{i}", {"part": "half", **cfg}) for i, cfg in enumerate(configs())]
        jobs += [(f"bad{i}", {"part": "half", **cfg}) for i, (cfg, _) in enumerate(INFEASIBLE)]
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = dict(zip([j[0] for j in jobs], pool.map(
                lambda j: tools.render(scad, Path(tmp) / f"{j[0]}.stl", j[1]), jobs), strict=True))
        matches: dict[str, Any] = {}
        for i, cfg in enumerate(configs()):
            r = results[f"ok{i}"]
            if r.returncode != 0 or not r.stl.is_file():
                matches[_label(cfg)] = {"ok": False, "error": r.log.strip().splitlines()[-3:]}
                continue
            ref = build_model(**cfg).half
            matches[_label(cfg)] = tools.compare_mesh(ref, read_stl(r.stl), TOLERANCES,
                                                      _snap_samples(cfg, i), seed=i)
        refusals: dict[str, Any] = {}
        for i, (cfg, fragment) in enumerate(INFEASIBLE):
            r = results[f"bad{i}"]
            try:
                p.derive_dimensions(**cfg)
                python_refused = False
            except SpecificationError as exc:
                python_refused = fragment in str(exc)
            scad_refused = r.returncode != 0 and not r.stl.is_file() and fragment in r.log
            refusals[_label(cfg)] = {"scad_refused": scad_refused, "python_refused": python_refused,
                                     "message_fragment": fragment}
    return ({"ok": all(v["ok"] for v in matches.values()), "configs": matches},
            {"ok": all(v["scad_refused"] and v["python_refused"] for v in refusals.values()),
             "settings": refusals})


__all__ = ["EXTRA_CONFIGS", "INFEASIBLE", "check_openscad", "configs"]
