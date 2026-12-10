"""Validation of the flower-wave vase against specs/flower-wave-vase — measured on the solid.

``actual`` values come from the Build123d solid: bounding box, horizontal
sections (crest diameters, wave count, wave phase), distances between the
inner and outer wall faces, an axis probe through the floor, the rim face and
the shared printability scan. The analytic surface of :mod:`parameters` is
used only for the expected values.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any

import numpy as np
from build123d import Align, Compound, Cylinder, Edge, GeomType, Pos, Solid, Wire

from cad_project.flower_wave_vase import parameters as p
from cad_project.flower_wave_vase.model import VaseResult, build_model
from cad_project.flower_wave_vase.parameters import Dimensions
from cad_project.measurements import measure
from cad_project.printability import analyse

REPORT_PATH = p.REPO_ROOT / "output" / "flower-wave-vase" / "reports" / "validation-report.json"
_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)
_SECTION_STEP_MM = 0.1
_ANGLE_BINS = 720
_WALL_PROBES_AROUND = 48
_WALL_PROBES_UP = 16
_PHASE_TOLERANCE_DEG = 1.0
_AXIS_PROBE_RADIUS_MM = 1.0
_BED_EPS_MM = 0.01
_VOLUME_EPS = 1e-6
PLA_DENSITY_G_CM3 = 1.24          # informative mass in the report (not a requirement)


@dataclass(frozen=True)
class Check:
    id: str
    description: str
    expected: Any
    actual: Any
    tolerance: float | None
    status: str
    message: str = ""


def _check(cid: str, desc: str, ok: bool, expected: Any, actual: Any, tol: float | None = None,
           msg: str = "") -> Check:
    return Check(cid, desc, expected, actual, tol, "passed" if ok else "failed", "" if ok else msg)


def _solids(shape: Any) -> list[Solid]:
    return list(shape.solids()) if shape is not None and hasattr(shape, "solids") else []


def precise_volume_mm3(shape: Any) -> float:
    """Volume integrated to 1e-6 relative error: the default estimate is a
    few per cent low on the large B-spline wall faces."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape.wrapped, props, _VOLUME_EPS, False)
    return float(props.Mass())


def section_edges(solid: Solid, z: float) -> list[Edge]:
    """Edges of the horizontal section of ``solid`` at height ``z``."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt

    sec = BRepAlgoAPI_Section(solid.wrapped, gp_Pln(gp_Pnt(0, 0, z), gp_Dir(0, 0, 1)), True)
    return list(Compound(sec.Shape()).edges())


def section_points(edges: list[Edge]) -> np.ndarray:
    """Points along every edge, about one per ``_SECTION_STEP_MM`` (curve parameter steps)."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve

    out = []
    for e in edges:
        curve = BRepAdaptor_Curve(e.wrapped)
        for u in np.linspace(curve.FirstParameter(), curve.LastParameter(),
                             max(2, int(e.length / _SECTION_STEP_MM))):
            pnt = curve.Value(float(u))
            out.append((pnt.X(), pnt.Y(), pnt.Z()))
    return np.array(out)


def outer_radius_profile(points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(bin angles, largest radius per angular bin) of a section's points."""
    ang = np.mod(np.arctan2(points[:, 1], points[:, 0]), 2 * np.pi)
    rad = np.hypot(points[:, 0], points[:, 1])
    bins = (ang / (2 * np.pi) * _ANGLE_BINS).astype(int) % _ANGLE_BINS
    r = np.full(_ANGLE_BINS, np.nan)
    np.fmax.at(r, bins, rad)
    centres = (np.arange(_ANGLE_BINS) + 0.5) / _ANGLE_BINS * 2 * np.pi
    ok = ~np.isnan(r)
    return centres[ok], r[ok]


def crests(angles: np.ndarray, radii: np.ndarray, min_prominence: float) -> list[float]:
    """Angles of the local maxima of a closed radial profile that stand at
    least ``min_prominence`` above the lowest point between them."""
    n = len(radii)
    out = []
    for i in range(n):
        if radii[i] >= radii[(i - 1) % n] and radii[i] > radii[(i + 1) % n]:
            out.append(i)
    keep = []
    for k, i in enumerate(out):
        j = out[(k + 1) % len(out)]
        span = (np.arange(i, i + ((j - i) % n or n) + 1)) % n
        if radii[i] - radii[span].min() >= min_prominence:
            keep.append(float(angles[i]))
    return keep


def wave_phase_deg(crest_angles: list[float], waves: int) -> float:
    """Circular mean of the crest angles modulo one wave period (degrees, in [0, 360/n))."""
    period = 2 * np.pi / waves
    z = np.exp(1j * np.asarray(crest_angles) * waves).mean()
    return float(np.degrees(np.mod(np.angle(z) / waves, period)))


def _phase_error_deg(measured: float, expected: float, waves: int) -> float:
    period = 360.0 / waves
    return abs((measured - expected + period / 2) % period - period / 2)


def _wall_faces(solid: Solid, d: Dimensions) -> tuple[Any, Any]:
    walls = [f for f in solid.faces() if f.geom_type != GeomType.PLANE
             and d.height_mm / 2 < f.bounding_box().size.Z]
    outer = min(walls, key=lambda f: f.bounding_box().min.Z)
    inner = max(walls, key=lambda f: f.bounding_box().min.Z)
    return outer, inner


def wall_thickness_samples(solid: Solid, d: Dimensions) -> np.ndarray:
    """Distance from points of the inner wall face to the outer wall face."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.gp import gp_Pnt

    outer, inner = _wall_faces(solid, d)
    out = []
    for i in range(_WALL_PROBES_AROUND):
        for j in range(_WALL_PROBES_UP):
            pt = inner.position_at((i + 0.5) / _WALL_PROBES_AROUND, (j + 0.5) / _WALL_PROBES_UP)
            vtx = BRepBuilderAPI_MakeVertex(gp_Pnt(pt.X, pt.Y, pt.Z)).Vertex()
            dist = BRepExtrema_DistShapeShape(vtx, outer.wrapped)
            out.append(dist.Value())
    return np.array(out)


def water_capacity_ml(solid: Solid, d: Dimensions) -> float:
    """Volume of the cavity up to the lowest point of the rim (measured)."""
    z_top = d.height_mm - d.rim_depth_mm
    r = d.max_part_size_mm
    fill = Pos(0, 0, d.floor_mm / 2) * Cylinder(r, z_top - d.floor_mm / 2, align=_BOTTOM)
    pieces = _solids(fill - solid)
    inside = [s for s in pieces if d.top_d_mm > s.bounding_box().size.X]
    return sum(precise_volume_mm3(s) for s in inside) / 1000.0


def run_checks(r: VaseResult) -> list[Check]:  # noqa: PLR0915 - one flat list of measured checks
    d, vase = r.dimensions, r.vase
    checks: list[Check] = []
    m = measure(vase)
    checks.append(_check("single_solid", "Jedna poprawna, zamknięta bryła (REQ-001).",
                         m.solid_count == 1 and m.is_valid, {"solids": 1, "valid": True},
                         {"solids": m.solid_count, "valid": m.is_valid}))
    bb = vase.bounding_box()
    tol_h = p.tolerance("height")
    checks.append(_check("height", "Wysokość do szczytów krawędzi (REQ-002).",
                         abs(bb.size.Z - d.height_mm) <= tol_h and abs(bb.min.Z) < 1e-6, d.height_mm,
                         round(bb.size.Z, 3), tol_h, "height off"))
    # crest diameters from sections; top = the rim crests (largest radius of the whole vase)
    pts_all = section_points(list(vase.edges()))
    top_d = 2 * float(np.hypot(pts_all[:, 0], pts_all[:, 1]).max())
    tol_top = p.tolerance("top_diameter")
    checks.append(_check("top_diameter", "Średnica maks. = po szczytach fal krawędzi (REQ-002).",
                         abs(top_d - d.top_d_mm) <= tol_top, d.top_d_mm, round(top_d, 3), tol_top,
                         "top diameter off"))
    sections: dict[str, tuple[float, np.ndarray, np.ndarray]] = {}
    for name, z in (("base", _BED_EPS_MM), ("lower", 20.0), ("belly", d.belly_z_mm),
                    ("middle", d.height_mm / 2), ("neck", d.neck_z_mm),
                    ("upper", d.height_mm - d.rim_depth_mm - 5.0)):
        ang, rad = outer_radius_profile(section_points(section_edges(vase, z)))
        sections[name] = (z, ang, rad)
    base_d = 2 * float(sections["base"][2].max())
    tol_b = p.tolerance("base_diameter")
    checks.append(_check("base_diameter", "Średnica podstawy po szczytach fal (rzut od spodu, REQ-002).",
                         abs(base_d - d.base_d_mm) <= tol_b, d.base_d_mm, round(base_d, 3), tol_b,
                         "base diameter off"))
    prof_actual = {k: round(2 * float(sections[k][2].max()), 2) for k in ("belly", "neck")}
    prof_expected = {"belly": d.belly_d_mm, "neck": d.neck_d_mm}
    tol_prof = max(p.tolerance("belly_diameter"), p.tolerance("neck_diameter"))
    checks.append(_check("profile_matches_graphic", "Sylwetka z grafiki: brzusiec i szyjka (średnice po "
                         "szczytach fal na zadanych wysokościach, REQ-001).",
                         all(abs(prof_actual[k] - prof_expected[k]) <= tol_prof for k in prof_expected),
                         prof_expected, prof_actual, tol_prof, "silhouette differs from the graphic"))
    counts = {k: len(crests(a, rr, d.amplitude_mm / 4)) for k, (_z, a, rr) in sections.items()}
    checks.append(_check("wave_count", "Liczba fal na obwodzie w każdym przekroju (REQ-004).",
                         all(c == d.waves for c in counts.values()), d.waves, counts,
                         msg="wrong wave count"))
    phases = {}
    errors = {}
    for k in ("lower", "middle", "upper"):
        z, a, rr = sections[k]
        measured = wave_phase_deg(crests(a, rr, d.amplitude_mm / 4), d.waves)
        expected = float(np.degrees(d.phase(z))) % (360.0 / d.waves)
        phases[k] = {"z": round(z, 1), "measured_deg": round(measured, 2), "expected_deg": round(expected, 2)}
        errors[k] = _phase_error_deg(measured, expected, d.waves)
    turn = float(np.degrees(d.phase(sections["upper"][0]) - d.phase(sections["lower"][0])))
    checks.append(_check("waves_twist", "Fale biegną spiralnie w kształt S: kąt szczytów w przekrojach = "
                         "skręt + wygięcie S (REQ-004).", max(errors.values()) <= _PHASE_TOLERANCE_DEG,
                         {"turn_lower_to_upper_deg": round(turn, 2)}, phases, _PHASE_TOLERANCE_DEG,
                         "wave phase differs"))
    rim_faces = [f for f in vase.faces() if f.geom_type != GeomType.PLANE
                 and d.height_mm / 2 >= f.bounding_box().size.Z]
    rim_bb = rim_faces[0].bounding_box() if len(rim_faces) == 1 else None
    rim_depth = (rim_bb.max.Z - rim_bb.min.Z) if rim_bb else float("nan")
    z_mid_rim = d.height_mm - d.rim_depth_mm / 2
    rim_pieces = len(Wire.combine(section_edges(vase, z_mid_rim)))
    tol_rim = p.tolerance("rim_wave_depth")
    checks.append(_check("rim_wave", "Falująca krawędź: głębokość fali krawędzi i jeden szczyt krawędzi na "
                         "falę (przekrój w połowie głębokości fali, REQ-004).",
                         rim_bb is not None and abs(rim_depth - d.rim_depth_mm) <= tol_rim
                         and rim_pieces == d.waves,
                         {"rim_wave_depth": d.rim_depth_mm, "rim_crests": d.waves},
                         {"rim_wave_depth": round(rim_depth, 3), "rim_crests": rim_pieces}, tol_rim,
                         "rim wave wrong"))
    walls = wall_thickness_samples(vase, d)
    tol_w = p.tolerance("wall_thickness")
    checks.append(_check("wall_thickness", "Stała grubość ścianki po normalnej (przekrój A–A; odległość "
                         f"ścianki wewnętrznej od zewnętrznej w {walls.size} punktach, REQ-003).",
                         float(np.abs(walls - d.wall_mm).max()) <= tol_w, d.wall_mm,
                         {"min": round(float(walls.min()), 3), "max": round(float(walls.max()), 3),
                          "mean": round(float(walls.mean()), 3)}, tol_w, "wall thickness off"))
    probe = vase & Cylinder(_AXIS_PROBE_RADIUS_MM, d.height_mm, align=_BOTTOM)
    probe_solids = _solids(probe)
    floor = probe_solids[0].bounding_box().max.Z if len(probe_solids) == 1 else float("nan")
    tol_f = p.tolerance("floor_thickness")
    checks.append(_check("closed_floor", "Pełne dno: sonda wzdłuż osi przechodzi przez materiał tylko od "
                         "stołu do grubości dna, wyżej pusto (wazon trzyma wodę, REQ-006).",
                         len(probe_solids) == 1 and abs(floor - d.floor_mm) <= tol_f
                         and abs(probe_solids[0].bounding_box().min.Z) < 1e-6,
                         d.floor_mm, {"probe_pieces": len(probe_solids), "floor_mm": round(floor, 3)}, tol_f,
                         "floor not closed"))
    rep = analyse(vase)
    base_wires = Wire.combine(section_edges(vase, _BED_EPS_MM))
    _z0, base_ang, base_rad = sections["base"]
    base_area = float(np.sum(base_rad ** 2) / 2 * (2 * np.pi / base_rad.size))   # polar area, fine bins
    checks.append(_check("flat_base", "Płaska podstawa: cały obrys dna leży na stole (pole styku = pole "
                         "przekroju tuż nad stołem, bez otworu, REQ-006).",
                         len(base_wires) == 1 and abs(rep.bed_contact_area_mm2 - base_area) <= 0.01 * base_area,
                         {"contact_equals_section": True},
                         {"bed_contact_mm2": round(rep.bed_contact_area_mm2, 1),
                          "section_area_mm2": round(base_area, 1), "section_loops": len(base_wires)},
                         msg="base not flat on the bed"))
    size = d.max_part_size_mm
    checks.append(_check("fits_printer", "Mieści się w polu roboczym Bambu Lab P1S (REQ-007).",
                         max(bb.size.X, bb.size.Y, bb.size.Z) <= size, size,
                         {"x": round(bb.size.X, 2), "y": round(bb.size.Y, 2), "z": round(bb.size.Z, 2)},
                         msg="does not fit the printer"))
    problems = rep.problems(max_overhang_deg=d.max_overhang_deg, bed_size_mm=size, min_bed_contact_mm2=0.0)
    checks.append(_check("max_overhang", "Druk podstawą do stołu bez podpór: nawisy ≤ limit, brak poziomych "
                         "sufitów (REQ-007).", not problems, d.max_overhang_deg,
                         {"max_overhang_deg": round(rep.max_overhang_deg, 2),
                          "worst_z_mm": None if rep.worst_overhang_z_mm is None else round(rep.worst_overhang_z_mm, 1),
                          "horizontal_ceilings": list(rep.horizontal_ceilings), "problems": problems},
                         msg="; ".join(problems)))
    return checks


def build_report(r: VaseResult, exports: dict[str, Any] | None = None,
                 previews: dict[str, Any] | None = None) -> dict[str, Any]:
    checks = run_checks(r)
    m = measure(r.vase)
    volume = precise_volume_mm3(r.vase)
    d = r.dimensions
    return {
        "status": "passed" if all(c.status == "passed" for c in checks) else "failed",
        "model_id": p.MODEL_ID,
        "spec_version": p.SPEC_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "derived": {"water_capacity_ml_to_rim_valley": round(water_capacity_ml(r.vase, d), 1),
                    "predicted_overhang_deg": round(d.predicted_overhang_deg, 2),
                    "surface_grid": {"rows": d.rows, "columns": d.columns},
                    "wave_turn_base_to_rim_deg": round(math.degrees(float(d.phase(d.height_mm))), 2)},
        "parts": {"vase": {"volume_mm3": round(volume, 1), "surface_area_mm2": round(m.surface_area_mm2, 1),
                           "mass_pla_g": round(volume / 1000 * PLA_DENSITY_G_CM3, 1),
                           "bounding_box_mm": {"x": round(m.bounding_box_mm.x_mm, 3),
                                               "y": round(m.bounding_box_mm.y_mm, 3),
                                               "z": round(m.bounding_box_mm.z_mm, 3)},
                           "print_count": 1}},
        "features": asdict(r.features),
        "checks": [asdict(c) for c in checks],
        "exports": exports or {},
        "previews": previews or {},
    }


def error_report(exc: Exception, stage: str) -> dict[str, Any]:
    return {"status": "failed", "model_id": p.MODEL_ID, "spec_version": p.SPEC_VERSION,
            "generated_at": datetime.now(UTC).isoformat(),
            "error": {"stage": stage, "type": type(exc).__name__, "message": str(exc)}, "checks": []}


__all__ = ["REPORT_PATH", "build_model", "build_report", "error_report", "run_checks"]
