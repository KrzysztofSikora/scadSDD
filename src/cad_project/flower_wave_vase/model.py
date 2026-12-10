"""Build123d geometry for "Wazon Fala Kwiatu". Never exports or renders.

One part in print orientation (the flat base on the bed at Z = 0). The wall
is two B-spline surfaces interpolating the analytic surface of
:mod:`parameters` exactly at the grid points — periodic around the vase (no
seam crease) and clamped along the height — closed by the flat base, the
flat floor of the cavity and a ruled strip along the wavy rim, sewn into one
solid.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from build123d import Solid
from scipy.interpolate import make_interp_spline

from cad_project.flower_wave_vase import parameters as p
from cad_project.flower_wave_vase.parameters import Dimensions
from cad_project.geom_utils import check_single_valid_solid

_SEW_TOLERANCE_MM = 1e-3
_FACE_TOLERANCE_MM = 1e-6


@dataclass(frozen=True)
class VaseFeatures:
    waves: int
    rows: int
    columns: int
    predicted_overhang_deg: float


@dataclass(frozen=True)
class VaseResult:
    dimensions: Dimensions
    vase: Solid                   # print orientation
    features: VaseFeatures


def interpolating_surface(grid: np.ndarray) -> Any:
    """Degree-3 B-spline surface through a (rows, columns, 3) grid: periodic
    and uniform around (U = column index), clamped along the rows (V in 0..1)."""
    from OCP.collections import Array1_double, Array1_int, Array2_gp_Pnt
    from OCP.Geom import Geom_BSplineSurface
    from OCP.gp import gp_Pnt

    rows, cols, _ = grid.shape
    # Periodic uniform cubic: point_i = (P_{i-1} + 4 P_i + P_{i+1}) / 6 -> circulant solve.
    eig = (4 + 2 * np.cos(2 * np.pi * np.arange(cols) / cols)) / 6
    u_poles = np.real(np.fft.ifft(np.fft.fft(grid, axis=1) / eig[None, :, None], axis=1))
    spline = make_interp_spline(np.linspace(0.0, 1.0, rows), u_poles, k=3, axis=0)
    # OCCT's periodic basis is shifted by one span against the circulant system.
    poles_np = np.roll(np.asarray(spline.c), 1, axis=1)
    v_knots, v_mults = np.unique(spline.t, return_counts=True)
    poles = Array2_gp_Pnt(1, cols, 1, poles_np.shape[0])
    for i in range(cols):
        for j in range(poles_np.shape[0]):
            poles.SetValue(i + 1, j + 1, gp_Pnt(*(float(c) for c in poles_np[j, i])))
    uk, um = Array1_double(1, cols + 1), Array1_int(1, cols + 1)
    for i in range(cols + 1):
        uk.SetValue(i + 1, float(i))
        um.SetValue(i + 1, 1)
    vk, vm = Array1_double(1, len(v_knots)), Array1_int(1, len(v_knots))
    for i, (k, m) in enumerate(zip(v_knots, v_mults, strict=True)):
        vk.SetValue(i + 1, float(k))
        vm.SetValue(i + 1, int(m))
    return Geom_BSplineSurface(poles, uk, vk, um, vm, 3, 3, True, False)


def _sew_solid(faces: list[Any]) -> Solid:
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Sewing
    from OCP.ShapeFix import ShapeFix_Solid
    from OCP.TopAbs import TopAbs_SHELL
    from OCP.TopoDS import TopoDS

    sewing = BRepBuilderAPI_Sewing(_SEW_TOLERANCE_MM)
    for face in faces:
        sewing.Add(face)
    sewing.Perform()
    sewn = sewing.SewedShape()
    if sewn.ShapeType() != TopAbs_SHELL or sewing.NbFreeEdges() or sewing.NbMultipleEdges():
        raise RuntimeError(f"flower-wave-vase: the wall did not sew into one closed shell "
                           f"({sewing.NbFreeEdges()} free, {sewing.NbMultipleEdges()} multiple edges)")
    fix = ShapeFix_Solid(BRepBuilderAPI_MakeSolid(TopoDS.Shell(sewn)).Solid())
    fix.Perform()
    solid = Solid(fix.Solid())
    if not (solid.is_valid and solid.volume > 0):
        raise RuntimeError("flower-wave-vase: the sewn wall is not a valid solid")
    return solid


def build_vase(d: Dimensions) -> Solid:
    from OCP.BRepBuilderAPI import (
        BRepBuilderAPI_MakeEdge,
        BRepBuilderAPI_MakeFace,
        BRepBuilderAPI_MakeWire,
    )
    from OCP.BRepFill import BRepFill

    _theta, outer, inner = d.surface_grids()
    s_out, s_in = interpolating_surface(outer), interpolating_surface(inner)
    faces: list[Any] = [BRepBuilderAPI_MakeFace(s_out, _FACE_TOLERANCE_MM).Face(),
                        BRepBuilderAPI_MakeFace(s_in, _FACE_TOLERANCE_MM).Face()]
    edges: dict[str, Any] = {}
    for name, srf in (("out", s_out), ("in", s_in)):
        _u1, _u2, v1, v2 = srf.Bounds()
        edges[f"{name}_bottom"] = BRepBuilderAPI_MakeEdge(srf.VIso(v1)).Edge()
        edges[f"{name}_top"] = BRepBuilderAPI_MakeEdge(srf.VIso(v2)).Edge()
    for key in ("out_bottom", "in_bottom"):      # flat base on the bed, flat floor of the cavity
        wire = BRepBuilderAPI_MakeWire(edges[key]).Wire()
        faces.append(BRepBuilderAPI_MakeFace(wire, True).Face())
    faces.append(BRepFill.Face_s(edges["out_top"], edges["in_top"]))   # the wavy rim
    return _sew_solid(faces)


def build_model() -> VaseResult:
    d = p.derive_dimensions()
    vase = build_vase(d)
    check_single_valid_solid(vase, "vase")
    return VaseResult(d, vase, VaseFeatures(d.waves, d.rows, d.columns, d.predicted_overhang_deg))


__all__ = ["VaseFeatures", "VaseResult", "build_model", "build_vase", "interpolating_surface"]
