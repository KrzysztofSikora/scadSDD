"""Validation of the modular aquarium lid against specs/aquarium-lid — measured on the solids.

``actual`` values come from the Build123d solids (bounding boxes, probes,
intersections with a vase-rim model and purchased-part envelopes, distances,
the bayonet moved along its path, printability scan of the print-oriented
parts); the rib strain is the only computed value (beam formula).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any

from build123d import Align, Cylinder, Pos, Rot

from cad_project.aquarium_lid import parameters as p
from cad_project.aquarium_lid.model import (
    AquariumLidResult,
    build_model,
    bulb_envelope,
    holder_envelope,
    hood_at,
    plexi_disc,
    print_orientation,
    vase_ring,
)
from cad_project.measurements import measure
from cad_project.printability import analyse

REPORT_PATH = p.REPO_ROOT / "output" / "aquarium-lid" / "reports" / "validation-report.json"
_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)
_OVERLAP_LIMIT_MM3 = 1e-4
_PROBE_MM = 0.05
_PATH_STEPS = 6
_UNLOCKED_LIFTS_MM = (2.0, 5.0, 10.0, 15.0)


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


def _polar(r: float, angle_deg: float) -> tuple[float, float]:
    a = math.radians(angle_deg)
    return r * math.cos(a), r * math.sin(a)


def run_checks(res: AquariumLidResult) -> list[Check]:
    d, base, hood = res.dimensions, res.base, res.hood
    b, k, h, t = d.base, d.bayonet, d.hood, d.tube
    checks: list[Check] = []
    mb, mh = measure(base), measure(hood)
    checks.append(_check("parts_valid", "Dwie części drukowane, każda jedną poprawną bryłą (REQ-001).",
                         mb.solid_count == 1 and mb.is_valid and mh.solid_count == 1 and mh.is_valid,
                         {"base": 1, "hood": 1}, {"base": [mb.solid_count, mb.is_valid],
                                                  "hood": [mh.solid_count, mh.is_valid]}, msg="invalid part"))
    # base on the vase (REQ-002) — measured below the lugs (Y size is lug free at the lug angles 0/120/240)
    # probe band between the lug tops and the top chamfer (outer wall is vertical there)
    z_probe = (k.top_z_mm + b.thickness_mm - b.top_chamfer_mm) / 2
    probe_ring = Pos(0, 0, z_probe - 0.1) * Cylinder(b.R_mm + 0.5, 0.2, align=_BOTTOM)
    ring_bb = (base & probe_ring).bounding_box()
    exp_d = p.value("vase_outer_diameter")
    tol_d = p.tolerance("vase_outer_diameter")
    checks.append(_check("base_outer_diameter", "Średnica bazy (nad występami bagnetu) = Ø zewnętrzna szkła.",
                         abs(ring_bb.size.X - exp_d) <= tol_d and abs(ring_bb.size.Y - exp_d) <= tol_d, exp_d,
                         {"x": round(ring_bb.size.X, 3), "y": round(ring_bb.size.Y, 3)}, tol_d, "base diameter off"))
    free_glass = vase_ring(d, b.rib.bump_r_mm + 0.01)
    ov, gap = _vol(base & free_glass), base.distance_to(free_glass)
    checks.append(_check("base_rests_on_rim", "Baza leży na krawędzi szkła (odległość 0), bez kolizji poza "
                         "żeberkami.", ov < _OVERLAP_LIMIT_MM3 and gap < 1e-6, {"overlap_mm3": 0, "distance_mm": 0},
                         {"overlap_mm3": round(ov, 6), "distance_mm": round(gap, 6)}, msg="base does not rest on rim"))
    tol_r = p.value("vase_radial_tolerance")
    grip: dict[str, Any] = {}
    ok_grip = True
    for label, ri in (("smallest", b.vase_inner_r_mm - tol_r), ("nominal", b.vase_inner_r_mm),
                      ("largest", b.vase_inner_r_mm + tol_r)):
        inter = base & vase_ring(d, ri)
        sol = inter.solids() if inter else []
        grip[label] = {"vase_inner_diameter": round(2 * ri, 2), "contacts": len(sol),
                       "overlap_mm3": round(sum(s.volume for s in sol), 4)}
        ok_grip &= len(sol) == b.rib.count and all(s.volume > _OVERLAP_LIMIT_MM3 for s in sol)
    checks.append(_check("ribs_grip_vase", "Każde żeberko dociska szkło w całym zakresie wnętrza "
                         "± vase_radial_tolerance.", ok_grip, {"contacts": b.rib.count}, grip, msg="a rib loses contact"))
    checks.append(_check("rib_strain", "Odkształcenie języczka ε = 1,5·t·δ/a² (%) ≤ max_rib_strain.",
                         b.rib.strain <= p.value("max_rib_strain"), 100 * p.value("max_rib_strain"),
                         {"strain_pct": round(100 * b.rib.strain, 3), "lever_mm": round(b.rib.lever_mm, 3)},
                         msg="rib strain too high"))
    v_big = _vol(base & plexi_disc(d, b.plexi_max_d_mm))
    v_small = _vol(base & plexi_disc(d, b.plexi_min_d_mm, z_shift=_PROBE_MM))
    checks.append(_check("plexi_pocket", "Plexi od spodu: krążek Ø max mieści się, Ø min opiera się na "
                         "pierścieniu (pod klej).", v_big < _OVERLAP_LIMIT_MM3 and v_small > _OVERLAP_LIMIT_MM3,
                         {"plexi_d_range": [b.plexi_min_d_mm, b.plexi_max_d_mm]},
                         {"recommended_d": b.plexi_recommended_d_mm, "max_disc_overlap_mm3": round(v_big, 6),
                          "min_disc_support_mm3": round(v_small, 4)}, msg="plexi pocket wrong"))
    # hood on the base, bayonet (REQ-003)
    ov, gap = _vol(base & hood), base.distance_to(hood)
    checks.append(_check("hood_seats_on_base", "Osłona (zablokowana) leży półką na wierzchu bazy bez kolizji.",
                         ov < _OVERLAP_LIMIT_MM3 and gap < 1e-6, {"overlap_mm3": 0, "distance_mm": 0},
                         {"overlap_mm3": round(ov, 6), "distance_mm": round(gap, 6)}, msg="hood does not seat"))
    play = k.axial_play_mm
    v_free = _vol(base & hood_at(hood, 0.0, play - _PROBE_MM))
    v_lock = _vol(base & hood_at(hood, 0.0, play + _PROBE_MM))
    checks.append(_check("bayonet_locks", "Zablokowana osłona nie daje się zdjąć: uniesienie o luz osiowy "
                         "+ 0,05 mm = kolizja występów z rowkiem, − 0,05 mm jeszcze nie.",
                         v_free < _OVERLAP_LIMIT_MM3 and v_lock > _OVERLAP_LIMIT_MM3, {"axial_play_mm": round(play, 3)},
                         {"overlap_at_play-0.05_mm3": round(v_free, 6), "overlap_at_play+0.05_mm3": round(v_lock, 4)},
                         msg="bayonet does not lock"))
    path = {f"{-k.turn_deg * i / _PATH_STEPS:.1f}deg": round(_vol(base & hood_at(hood, -k.turn_deg * i / _PATH_STEPS)), 6)
            for i in range(_PATH_STEPS + 1)}
    lifts = {f"lift_{z:g}mm": round(_vol(base & hood_at(hood, -k.turn_deg, z)), 6) for z in _UNLOCKED_LIFTS_MM}
    checks.append(_check("bayonet_path_free", "Obrót od wejścia do blokady bez kolizji; w położeniu wejścia "
                         "osłona unosi się swobodnie.",
                         all(v < _OVERLAP_LIMIT_MM3 for v in [*path.values(), *lifts.values()]), 0.0,
                         {"turn": path, "unlocked": lifts}, msg="bayonet path blocked"))
    # light (REQ-001, REQ-005)
    bulb, holder = bulb_envelope(d), holder_envelope(d)
    v_bulb = _vol(bulb & hood) + _vol(bulb & base)
    v_hold = _vol(holder & hood)
    touch = holder.distance_to(hood)
    checks.append(_check("bulb_envelope_fits", "Obrys żarówki GU10 i oprawki mieści się w kloszu; oprawka "
                         "dotyka słupków (montaż).", v_bulb < _OVERLAP_LIMIT_MM3 and v_hold < _OVERLAP_LIMIT_MM3
                         and touch < 1e-6, {"overlap_mm3": 0, "holder_to_bosses_mm": 0},
                         {"bulb_overlap_mm3": round(v_bulb, 6), "holder_overlap_mm3": round(v_hold, 6),
                          "holder_to_bosses_mm": round(touch, 6)}, msg="bulb/holder envelope collides"))
    dist = {"hood": round(bulb.distance_to(hood), 3), "base": round(bulb.distance_to(base), 3),
            "plexi": round(bulb.distance_to(plexi_disc(d)), 3)}
    checks.append(_check("bulb_clearance", "Odstęp korpusu żarówki od tworzyw (osłona, baza, plexi) "
                         "≥ bulb_min_clearance.", min(dist.values()) >= h.bulb_min_clearance_mm,
                         h.bulb_min_clearance_mm, dist, msg="bulb too close to plastic"))
    # aquarium features (REQ-004)
    open_vents = 0
    for a in res.vent_angles_deg:
        for zc in (h.vent_low_z_mm, h.vent_high_z_mm):
            x, y = _polar(h.skirt_inner_r_mm - 0.5, a)
            probe = Pos(x, y, zc) * (Rot(0, 0, a) * (Rot(0, 90, 0) * Cylinder(0.5, h.wall_mm + 1.0, align=_BOTTOM)))
            open_vents += _vol(hood & probe) < 1e-6
    area = 2 * h.vent_count * (h.vent_width_mm * (h.vent_length_mm - h.vent_width_mm) + h.vent_width_mm ** 2 / 2)
    checks.append(_check("vents_open", "Dwa rzędy szczelin wentylacyjnych przelotowe (ciąg kominowy).",
                         open_vents == 2 * h.vent_count, 2 * h.vent_count,
                         {"open_slots": open_vents, "open_area_mm2": round(area, 1)}, msg="vent blocked"))
    tr = t.hole_r_mm - p.value("tube_clearance")
    bx, by = _polar(t.base_pos_mm, t.angle_deg)
    tube_v = Pos(bx, by, -5.0) * Cylinder(tr, b.thickness_mm + 10.0, align=_BOTTOM)
    hx, hy = _polar(h.seat_inner_r_mm - 2.0, t.angle_deg)
    tube_h = Pos(hx, hy, t.hood_z_mm) * (Rot(0, 0, t.angle_deg) * (Rot(0, 90, 0) * Cylinder(tr, 15.0, align=_BOTTOM)))
    v_tb, v_th = _vol(base & tube_v), _vol(hood & tube_h)
    checks.append(_check("tube_passage", "Rurka powietrza przechodzi przez bazę (wycięcie przy otworze) i przez "
                         "osłonę w położeniu zablokowanym.", v_tb < 1e-6 and v_th < 1e-6, 0.0,
                         {"tube_diameter": round(2 * tr, 2), "base_overlap_mm3": round(v_tb, 6),
                          "hood_overlap_mm3": round(v_th, 6)}, msg="tube blocked"))
    gx, gy = _polar(h.gland_pos_mm, 180.0)
    gland = Pos(gx, gy, h.interior_top_z_mm - 1) * Cylinder(h.gland_r_mm - _PROBE_MM, h.top_mm + 2, align=_BOTTOM)
    v_g = _vol(hood & gland)
    checks.append(_check("cable_gland_hole", "Otwór dławika kabla lampy w dachu przelotowy.", v_g < 1e-6,
                         2 * h.gland_r_mm, {"probe_overlap_mm3": round(v_g, 6)}, msg="gland hole blocked"))
    # printability (REQ-005)
    pr: dict[str, Any] = {}
    ok_pr = True
    for name, part in (("base", base), ("hood", hood)):
        rep = analyse(print_orientation(part))
        problems = rep.problems(max_overhang_deg=d.max_overhang_deg, bed_size_mm=d.max_part_size_mm,
                                min_bed_contact_mm2=0.0)
        ok_pr &= not problems
        pr[name] = {"max_overhang_deg": round(rep.max_overhang_deg, 2),
                    "horizontal_ceilings": list(rep.horizontal_ceilings),
                    "bed_contact_mm2": round(rep.bed_contact_area_mm2, 1), "problems": problems}
    checks.append(_check("printable_without_supports", "Obie części do góry nogami: nawisy ≤ 45° (skosy "
                         "bagnetu, garby, końce szczelin, łza rurki), brak poziomych sufitów, mieszczą się na stole.",
                         ok_pr, [], pr, msg="printability problem"))
    return checks


def build_report(res: AquariumLidResult, exports: dict[str, Any] | None = None,
                 previews: dict[str, Any] | None = None) -> dict[str, Any]:
    checks = run_checks(res)
    parts = {}
    for name, part in (("base", res.base), ("hood", res.hood)):
        m = measure(part)
        parts[name] = {"volume_mm3": round(m.volume_mm3, 3), "surface_area_mm2": round(m.surface_area_mm2, 3),
                       "bounding_box_mm": {"x": round(m.bounding_box_mm.x_mm, 4), "y": round(m.bounding_box_mm.y_mm, 4),
                                           "z": round(m.bounding_box_mm.z_mm, 4)}, "print_count": 1}
    d = res.dimensions
    return {
        "status": "passed" if all(c.status == "passed" for c in checks) else "failed",
        "model_id": p.MODEL_ID,
        "spec_version": p.SPEC_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "derived": {"plexi_diameter_range": [d.base.plexi_min_d_mm, d.base.plexi_max_d_mm],
                    "plexi_recommended_diameter": d.base.plexi_recommended_d_mm,
                    "hood_outer_diameter": round(2 * d.hood.outer_r_mm, 3),
                    "hood_height_above_rim": round(d.hood.top_z_mm, 3),
                    "bayonet": {kk: (round(v, 4) if isinstance(v, float) else v) for kk, v in asdict(d.bayonet).items()}},
        "parts": parts,
        "checks": [asdict(c) for c in checks],
        "exports": exports or {},
        "previews": previews or {},
    }


def error_report(exc: Exception, stage: str) -> dict[str, Any]:
    return {"status": "failed", "model_id": p.MODEL_ID, "spec_version": p.SPEC_VERSION,
            "generated_at": datetime.now(UTC).isoformat(),
            "error": {"stage": stage, "type": type(exc).__name__, "message": str(exc)}, "checks": []}


__all__ = ["REPORT_PATH", "build_model", "build_report", "error_report", "run_checks"]
