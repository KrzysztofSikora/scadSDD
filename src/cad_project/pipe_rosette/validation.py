"""Validation of the pipe rosette against specs/pipe-rosette — measured on the solids.

Every combination of outline (round, hex) and profile (flat, chamfer,
rounded) is built and measured; each check reports one value per
combination. ``actual`` values come from the Build123d solids (bounding
boxes, probes, intersections, distances, printability scan) — the snap
strain is the only computed value (formula on the measured-by-construction
beam dimensions, see decisions.md).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any

from build123d import Align, Cylinder, Part, Pos

from cad_project.measurements import measure
from cad_project.pipe_rosette import parameters as p
from cad_project.pipe_rosette.model import RosetteResult, build_model
from cad_project.printability import analyse

REPORT_PATH = p.REPO_ROOT / "output" / "pipe-rosette" / "reports" / "validation-report.json"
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


def combos() -> list[tuple[str, str]]:
    return [(o, pr) for o in p.OUTLINES for pr in p.PROFILES]


def build_all() -> dict[str, RosetteResult]:
    return {f"{o}-{pr}": build_model(outline=o, profile=pr) for o, pr in combos()}


def _vol(shape: Any) -> float:
    return float(sum(s.volume for s in shape.solids())) if shape is not None and hasattr(shape, "solids") else 0.0


def _per_combo(cid: str, desc: str, results: dict[str, tuple[bool, Any]], expected: Any = True,
               tol: float | None = None) -> Check:
    ok = all(v[0] for v in results.values())
    bad = [k for k, v in results.items() if not v[0]]
    return Check(cid, desc, expected, {k: v[1] for k, v in results.items()}, tol,
                 "passed" if ok else "failed", "" if ok else f"failed for {bad}")


def _assembly(r: RosetteResult) -> Part:
    return r.half + r.other_half


def run_checks(built: dict[str, RosetteResult]) -> list[Check]:
    checks: list[Check] = []
    tol_d = p.tolerance("rosette_diameter")
    # outline size (REQ-002): round Ø in X and Y; hex across flats in Y, across corners in X
    size = {}
    for k, r in built.items():
        d = r.dimensions
        bb = _assembly(r).bounding_box()
        exp_x = 2 * d.split_r_mm
        ok = abs(bb.size.Y - 2 * d.R_mm) <= tol_d and abs(bb.size.X - exp_x) <= tol_d
        size[k] = (ok, {"x": round(bb.size.X, 3), "y": round(bb.size.Y, 3),
                        "expected_x": round(exp_x, 3), "expected_y": round(2 * d.R_mm, 3)})
    checks.append(_per_combo("outline_size", "Obrys złożonej rozety: okrągły Ø = rosette_diameter; "
                             "sześciokąt: między ściankami = rosette_diameter, między wierzchołkami "
                             "= 2/√3 × (bbox złożenia).", size, tol=tol_d))
    # profile heights (REQ-003): max height, height near the edge
    heights = {}
    tol_t = p.tolerance("thickness")
    for k, r in built.items():
        d = r.dimensions
        top = r.half.bounding_box().max.Z
        s_probe = d.R_mm - 2 * d.edge_chamfer_mm          # on the front surface, inside the outline
        probe = Pos(0, s_probe, -1) * Cylinder(_PROBE_MM, d.thickness_mm + 2, align=_BOTTOM)
        hit = r.half & probe
        z_edge = hit.bounding_box().max.Z if _vol(hit) > 0 else float("nan")
        z_exp = p.top_z(d.sections, s_probe)
        ok = abs(top - d.thickness_mm) <= tol_t and abs(z_edge - z_exp) <= tol_t
        heights[k] = (ok, {"max_z": round(top, 3), f"z_at_s={s_probe:.1f}": round(z_edge, 3),
                           "expected": round(z_exp, 3)})
    checks.append(_per_combo("profile_heights", "Profil: wysokość przy otworze = thickness; "
                             "wysokość przodu przy krawędzi = profil (sonda pionowa).", heights, tol=tol_t))
    # pipe hole (REQ-004): a probe of r_hole − δ passes, r_hole + δ hits
    hole = {}
    for k, r in built.items():
        d = r.dimensions
        asm = _assembly(r)
        z0, h = d.bottom_chamfer_mm + 0.1, d.thickness_mm - d.edge_chamfer_mm - d.bottom_chamfer_mm - 0.2
        inner = _vol(asm & (Pos(0, 0, z0) * Cylinder(d.hole_r_mm - _PROBE_MM, h, align=_BOTTOM)))
        outer = _vol(asm & (Pos(0, 0, z0) * Cylinder(d.hole_r_mm + _PROBE_MM, h, align=_BOTTOM)))
        hole[k] = (inner < 1e-6 < outer, {"hole_diameter": round(2 * d.hole_r_mm, 3),
                                          "pipe_diameter": p.value("pipe_diameter")})
    checks.append(_per_combo("pipe_hole_diameter", "Otwór = Ø rury + 2 × hole_clearance (sonda ±0,05 mm "
                             "na złożeniu).", hole))
    # halves identical (REQ-004): one STL; the other half is the same solid turned 180°
    ident = {}
    for k, r in built.items():
        ma, mb = measure(r.half), measure(r.other_half)
        ident[k] = (abs(ma.volume_mm3 - mb.volume_mm3) < 1e-6 and ma.solid_count == 1 and ma.is_valid,
                    {"volume_mm3": round(ma.volume_mm3, 2)})
    checks.append(_per_combo("halves_identical", "Dwie równe połówki: druga = ta sama bryła obrócona "
                             "o 180° (jeden STL drukowany 2×).", ident))
    # interference, seam, snap hold (REQ-005)
    inter, seam, hold = {}, {}, {}
    for k, r in built.items():
        s = r.dimensions.snap
        ov = _vol(r.half & r.other_half)
        inter[k] = (ov < _OVERLAP_LIMIT_MM3, round(ov, 6))
        gap = r.half.distance_to(r.other_half)
        seam[k] = (gap < 1e-6, round(gap, 6))
        pulled = Pos(0, -(s.axial_play_mm + _PROBE_MM), 0) * r.other_half
        free = Pos(0, -(s.axial_play_mm - _PROBE_MM), 0) * r.other_half
        v_pull, v_free = _vol(r.half & pulled), _vol(r.half & free)
        hold[k] = (v_pull > _OVERLAP_LIMIT_MM3 and v_free < _OVERLAP_LIMIT_MM3,
                   {"overlap_at_play+0.05_mm3": round(v_pull, 4), "overlap_at_play-0.05_mm3": round(v_free, 6),
                    "catch_mm": round(s.catch_mm, 3)})
    checks.append(_per_combo("assembly_no_interference", "Zatrzaśnięte połówki nie przenikają się "
                             "(hak w oknie z luzem).", inter))
    checks.append(_per_combo("seam_closes", "Szew zamknięty: płaszczyzny podziału stykają się "
                             "(odległość brył = 0).", seam))
    checks.append(_per_combo("snap_holds_halves", "Zatrzask trzyma: rozsunięcie szwu o luz osiowy "
                             "+ 0,05 mm daje kolizję zęba z zaczepem, o luz − 0,05 mm jeszcze nie.", hold))
    strain = {k: (r.dimensions.snap.strain <= p.value("max_snap_strain"),
                  round(100 * r.dimensions.snap.strain, 3)) for k, r in built.items()}
    checks.append(_per_combo("snap_strain", "Odkształcenie haka przy wejściu zęba ε = 1,5·t·δ/L² "
                             "(%) ≤ max_snap_strain.", strain, expected=100 * p.value("max_snap_strain")))
    # printability (back on the bed)
    printable = {}
    for k, r in built.items():
        d = r.dimensions
        rep = analyse(r.half)
        problems = rep.problems(max_overhang_deg=d.max_overhang_deg, bed_size_mm=d.max_part_size_mm,
                                min_bed_contact_mm2=0.0)
        printable[k] = (not problems, {"max_overhang_deg": round(rep.max_overhang_deg, 2),
                                       "horizontal_ceilings": list(rep.horizontal_ceilings),
                                       "bed_contact_mm2": round(rep.bed_contact_area_mm2, 1),
                                       "problems": problems})
    checks.append(_per_combo("printable_without_supports", "Połówka tyłem na stole: nawisy ≤ limit "
                             "(sklepienie okna 45°), brak poziomych sufitów, mieści się na stole.", printable))
    return checks


def build_report(built: dict[str, RosetteResult], exports: dict[str, Any] | None = None,
                 previews: dict[str, Any] | None = None) -> dict[str, Any]:
    checks = run_checks(built)
    parts = {}
    for k, r in built.items():
        m = measure(r.half)
        parts[k] = {"half": {"volume_mm3": round(m.volume_mm3, 3),
                             "surface_area_mm2": round(m.surface_area_mm2, 3),
                             "bounding_box_mm": {"x": round(m.bounding_box_mm.x_mm, 4),
                                                 "y": round(m.bounding_box_mm.y_mm, 4),
                                                 "z": round(m.bounding_box_mm.z_mm, 4)},
                             "print_count": 2}}
    d0 = next(iter(built.values())).dimensions
    return {
        "status": "passed" if all(c.status == "passed" for c in checks) else "failed",
        "model_id": p.MODEL_ID,
        "spec_version": p.SPEC_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "snap": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in asdict(d0.snap).items()},
        "parts": parts,
        "checks": [asdict(c) for c in checks],
        "exports": exports or {},
        "previews": previews or {},
    }


def error_report(exc: Exception, stage: str) -> dict[str, Any]:
    return {"status": "failed", "model_id": p.MODEL_ID, "spec_version": p.SPEC_VERSION,
            "generated_at": datetime.now(UTC).isoformat(),
            "error": {"stage": stage, "type": type(exc).__name__, "message": str(exc)}, "checks": []}


__all__ = ["REPORT_PATH", "build_all", "build_report", "combos", "error_report", "run_checks"]


