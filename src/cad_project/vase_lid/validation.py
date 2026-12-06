"""Validation of the vase lid against specs/vase-lid — measured on the solid.

``actual`` values come from the Build123d solid (bounding box, probes,
intersections with a model of the vase rim, distances, printability scan);
the rib strain is the only computed value (beam formula on the dimensions
the tongue is built from, see decisions.md).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any

from build123d import Align, Cylinder, Pos

from cad_project.measurements import measure
from cad_project.printability import analyse
from cad_project.vase_lid import parameters as p
from cad_project.vase_lid.model import LidResult, build_model, vase_ring

REPORT_PATH = p.REPO_ROOT / "output" / "vase-lid" / "reports" / "validation-report.json"
_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)
_OVERLAP_LIMIT_MM3 = 1e-4
_PROBE_MM = 0.05


@dataclass(frozen=True)
class Check:
    id: str
    description: str
    expected: Any
    actual: Any
    tolerance: float | None
    status: str
    message: str = ""


def _vol(shape: Any) -> float:
    return float(sum(s.volume for s in shape.solids())) if shape is not None and hasattr(shape, "solids") else 0.0


def _check(cid: str, desc: str, ok: bool, expected: Any, actual: Any, tol: float | None = None,
           msg: str = "") -> Check:
    return Check(cid, desc, expected, actual, tol, "passed" if ok else "failed", "" if ok else msg)


def run_checks(r: LidResult) -> list[Check]:
    d, lid = r.dimensions, r.lid
    checks: list[Check] = []
    m = measure(lid)
    checks.append(_check("single_solid", "Jedna poprawna bryła (REQ-001).", m.solid_count == 1 and m.is_valid,
                         {"solids": 1, "valid": True}, {"solids": m.solid_count, "valid": m.is_valid}))
    bb = lid.bounding_box()
    tol_d = p.tolerance("vase_outer_diameter")
    exp_d = p.value("vase_outer_diameter")
    checks.append(_check("outer_diameter", "Średnica pokrywki = średnica zewnętrzna szkła (REQ-002).",
                         abs(bb.size.X - exp_d) <= tol_d and abs(bb.size.Y - exp_d) <= tol_d, exp_d,
                         {"x": round(bb.size.X, 3), "y": round(bb.size.Y, 3)}, tol_d, "outer diameter off"))
    # opening (REQ-001/003): probe r − δ passes through the ring, r + δ hits it
    z0, h = d.top_chamfer_mm + 0.1, d.plate_mm - d.top_chamfer_mm - 0.2
    inner = _vol(lid & (Pos(0, 0, z0) * Cylinder(d.opening_r_mm - _PROBE_MM, h, align=_BOTTOM)))
    outer = _vol(lid & (Pos(0, 0, z0) * Cylinder(d.opening_r_mm + _PROBE_MM, h, align=_BOTTOM)))
    exp_open = p.value("vase_outer_diameter") - 2 * p.value("flange_width")
    checks.append(_check("opening_diameter", "Pusty środek: otwór Ø = Ø szkła − 2 × flange_width (sonda ±0,05 mm).",
                         inner < 1e-6 < outer and abs(2 * d.opening_r_mm - exp_open) < 1e-9, exp_open,
                         {"opening_diameter": round(2 * d.opening_r_mm, 3), "probe_inside_mm3": round(inner, 6),
                          "probe_outside_mm3": round(outer, 4)}, msg="opening probe failed"))
    depth = bb.max.Z - d.plate_mm
    tol_c = p.tolerance("collar_depth")
    checks.append(_check("collar_depth", "Kołnierz wchodzi collar_depth w głąb szkła, licząc od krawędzi "
                         "(REQ-003).", abs(depth - p.value("collar_depth")) <= tol_c, p.value("collar_depth"),
                         round(depth, 3), tol_c, "collar depth off"))
    # rests on the rim (REQ-002): glass without the rib contact zone touches the ring, no overlap
    free_glass = vase_ring(d, d.rib.bump_r_mm + 0.01)
    ov = _vol(lid & free_glass)
    gap = lid.distance_to(free_glass)
    checks.append(_check("rests_on_rim", "Pierścień leży na krawędzi szkła (styk, odległość = 0), kołnierz "
                         "nie koliduje ze szkłem poza żeberkami.", ov < _OVERLAP_LIMIT_MM3 and gap < 1e-6,
                         {"overlap_mm3": 0, "distance_mm": 0},
                         {"overlap_mm3": round(ov, 6), "distance_mm": round(gap, 6)}, msg="lid does not rest on rim"))
    # ribs grip the vase over its tolerance (REQ-003)
    tol_r = p.value("vase_radial_tolerance")
    grip: dict[str, Any] = {}
    ok_grip = True
    for label, ri in (("smallest", d.vase_inner_r_mm - tol_r), ("nominal", d.vase_inner_r_mm),
                      ("largest", d.vase_inner_r_mm + tol_r)):
        inter = lid & vase_ring(d, ri)
        sol = inter.solids() if inter else []
        grip[label] = {"vase_inner_diameter": round(2 * ri, 2), "contacts": len(sol),
                       "overlap_mm3": round(sum(s.volume for s in sol), 4)}
        ok_grip &= len(sol) == d.rib.count and all(s.volume > _OVERLAP_LIMIT_MM3 for s in sol)
    beyond = _vol(lid & vase_ring(d, d.rib.bump_r_mm + _PROBE_MM))
    grip["beyond_bump"] = {"vase_inner_diameter": round(2 * (d.rib.bump_r_mm + _PROBE_MM), 2),
                           "overlap_mm3": round(beyond, 6)}
    checks.append(_check("ribs_grip_vase", "Każde z rib_count żeberek dociska szkło w całym zakresie "
                         "wnętrza ± vase_radial_tolerance; poza garbem brak kontaktu.",
                         ok_grip and beyond < _OVERLAP_LIMIT_MM3, {"contacts": d.rib.count}, grip,
                         msg="a rib loses contact"))
    checks.append(_check("rib_strain", "Odkształcenie języczka przy najmniejszym szkle ε = 1,5·t·δ/a² (%) "
                         "≤ max_rib_strain.", d.rib.strain <= p.value("max_rib_strain"),
                         100 * p.value("max_rib_strain"),
                         {"strain_pct": round(100 * d.rib.strain, 3), "deflection_mm": round(d.rib.deflection_max_mm, 3),
                          "lever_mm": round(d.rib.lever_mm, 3)}, msg="rib strain too high"))
    # plexi pocket (REQ-004): largest disc fits, smallest disc rests on the ring
    T, t = d.plate_mm, d.plexi_thickness_mm
    big = Pos(0, 0, T) * Cylinder(d.plexi_max_d_mm / 2, t, align=_BOTTOM)
    small = Pos(0, 0, T - _PROBE_MM) * Cylinder(d.plexi_min_d_mm / 2, t, align=_BOTTOM)
    v_big, v_small = _vol(lid & big), _vol(lid & small)
    checks.append(_check("plexi_pocket", "Gniazdo plexi: krążek Ø max mieści się bez kolizji, krążek Ø min "
                         "opiera się na pierścieniu (zakładka pod klej), plexi w głębokości kołnierza.",
                         v_big < _OVERLAP_LIMIT_MM3 and v_small > _OVERLAP_LIMIT_MM3 and T + t <= bb.max.Z,
                         {"plexi_d_range": [d.plexi_min_d_mm, d.plexi_max_d_mm]},
                         {"plexi_d_range": [d.plexi_min_d_mm, d.plexi_max_d_mm],
                          "recommended_d": d.plexi_recommended_d_mm, "max_disc_overlap_mm3": round(v_big, 6),
                          "min_disc_support_mm3": round(v_small, 4)}, msg="plexi pocket wrong"))
    rep = analyse(lid)
    problems = rep.problems(max_overhang_deg=d.max_overhang_deg, bed_size_mm=d.max_part_size_mm,
                            min_bed_contact_mm2=0.0)
    checks.append(_check("printable_without_supports", "Wierzch na stole: nawisy ≤ limit (skos garbu 45°), "
                         "brak poziomych sufitów, mieści się na stole (REQ-004).", not problems, [],
                         {"max_overhang_deg": round(rep.max_overhang_deg, 2),
                          "horizontal_ceilings": list(rep.horizontal_ceilings),
                          "bed_contact_mm2": round(rep.bed_contact_area_mm2, 1), "problems": problems},
                         msg="; ".join(problems)))
    return checks


def build_report(r: LidResult, exports: dict[str, Any] | None = None,
                 previews: dict[str, Any] | None = None) -> dict[str, Any]:
    checks = run_checks(r)
    m = measure(r.lid)
    return {
        "status": "passed" if all(c.status == "passed" for c in checks) else "failed",
        "model_id": p.MODEL_ID,
        "spec_version": p.SPEC_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "derived": {"opening_diameter": round(2 * r.dimensions.opening_r_mm, 3),
                    "collar_outer_diameter": round(2 * r.dimensions.collar_outer_r_mm, 3),
                    "plexi_diameter_range": [r.dimensions.plexi_min_d_mm, r.dimensions.plexi_max_d_mm],
                    "plexi_recommended_diameter": r.dimensions.plexi_recommended_d_mm,
                    "rib": {k: (round(v, 4) if isinstance(v, float) else v)
                            for k, v in asdict(r.dimensions.rib).items()}},
        "parts": {"lid": {"volume_mm3": round(m.volume_mm3, 3), "surface_area_mm2": round(m.surface_area_mm2, 3),
                          "bounding_box_mm": {"x": round(m.bounding_box_mm.x_mm, 4),
                                              "y": round(m.bounding_box_mm.y_mm, 4),
                                              "z": round(m.bounding_box_mm.z_mm, 4)},
                          "print_count": 1}},
        "checks": [asdict(c) for c in checks],
        "exports": exports or {},
        "previews": previews or {},
    }


def error_report(exc: Exception, stage: str) -> dict[str, Any]:
    return {"status": "failed", "model_id": p.MODEL_ID, "spec_version": p.SPEC_VERSION,
            "generated_at": datetime.now(UTC).isoformat(),
            "error": {"stage": stage, "type": type(exc).__name__, "message": str(exc)}, "checks": []}


__all__ = ["REPORT_PATH", "build_model", "build_report", "error_report", "run_checks"]
