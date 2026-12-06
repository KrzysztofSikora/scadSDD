"""Validation of the vase filter against specs/vase-filter — measured on the solids.

``actual`` values come from the Build123d solids (bounding boxes, faces,
probe solids intersected with the parts, distances, printability scan); the
riser flow area is the only computed value (bore − airline, both diameters
taken from the probes that pass/hit the solid).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any

from build123d import Align, Cylinder, Part, Pos, Rot, extrude

from cad_project.geom_utils import as_part
from cad_project.measurements import measure
from cad_project.printability import analyse
from cad_project.vase_filter import parameters as p
from cad_project.vase_filter.model import FilterResult, build_model, print_orientation, vase_glass

REPORT_PATH = p.REPO_ROOT / "output" / "vase-filter" / "reports" / "validation-report.json"
_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)
_OVERLAP_LIMIT_MM3 = 1e-3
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


def _overlap(parts: list[Part], probe: Part) -> float:
    return sum(_vol(pt & probe) for pt in parts)


def _riser_probe(r: FilterResult, radius: float, z0: float, z1: float) -> Part:
    return Pos(r.dimensions.riser.centre_x_mm, 0, z0) * Cylinder(radius, z1 - z0, align=_BOTTOM)


def run_checks(r: FilterResult) -> list[Check]:
    d = r.dimensions
    st, rs, pr = d.stack, d.riser, d.profile
    named = r.assembly()
    parts = [pt for _, pt in named]
    checks: list[Check] = []

    valid = {name: {"solids": len(pt.solids()), "valid": pt.is_valid}
             for name, pt in (("foot", r.foot), ("module", r.module), ("head", r.head))}
    checks.append(_check("parts_valid", "Każda część to jedna poprawna bryła (REQ-001).",
                         all(v == {"solids": 1, "valid": True} for v in valid.values()),
                         {"solids": 1, "valid": True}, valid, msg="invalid part"))

    # fits the vase (REQ-002): no overlap with the smallest glass, measured back gap, stands on the floor
    glass_small = vase_glass(d, d.vase_inner_r_mm - d.vase_radial_tol_mm)
    glass = vase_glass(d, with_bottom=False)
    ov = _overlap(parts, glass_small)
    gap = min(pt.distance_to(glass) for pt in parts)
    bottom = min(pt.bounding_box().min.Z for pt in parts)
    tol_g = p.tolerance("back_gap")
    checks.append(_check("fits_vase", "Plecy kolumny współśrodkowe ze szkłem, odstęp = back_gap; brak kolizji "
                         "z najmniejszym szkłem (−vase_radial_tolerance); stopa stoi na dnie (REQ-002).",
                         ov < _OVERLAP_LIMIT_MM3 and abs(gap - p.value("back_gap")) <= tol_g and abs(bottom) < 1e-6,
                         {"back_gap_mm": p.value("back_gap"), "overlap_smallest_glass_mm3": 0, "bottom_z_mm": 0},
                         {"back_gap_mm": round(gap, 3), "overlap_smallest_glass_mm3": round(ov, 6),
                          "bottom_z_mm": round(bottom, 6)}, tol_g, "column does not fit the vase"))

    top = max(pt.bounding_box().max.Z for pt in parts)
    limit = d.vase_height_mm - d.lid_collar_mm - d.top_clearance_mm
    checks.append(_check("below_lid", "Szczyt filtra poniżej kołnierza pokrywy: ≤ vase_height − lid_collar_depth "
                         "− top_clearance (REQ-002).", top <= limit + 1e-6, {"max_top_z_mm": limit},
                         {"top_z_mm": round(top, 3)}, msg="column reaches the lid"))

    area = r.profiles.outer.area
    share = area / (math.pi * d.vase_inner_r_mm ** 2)
    checks.append(_check("footprint_share", "Udział profilu kolumny w przekroju wnętrza wazonu ≤ "
                         "max_footprint_share (REQ-006).", share <= p.value("max_footprint_share"),
                         p.value("max_footprint_share"),
                         {"share": round(share, 4), "profile_area_mm2": round(area, 1),
                          "width_mm": round(r.profiles.outer.bounding_box().size.Y, 2),
                          "depth_mm": round(r.profiles.outer.bounding_box().size.X, 2)}, msg="column too bulky"))

    # seats (REQ-005): consecutive parts touch (distance 0) without overlapping
    seats: dict[str, Any] = {}
    ok_seat = True
    for (n0, lo), (n1, up) in zip(named, named[1:], strict=False):
        o, dist = _vol(lo & up), lo.distance_to(up)
        seats[f"{n0}/{n1}"] = {"overlap_mm3": round(o, 6), "distance_mm": round(dist, 6)}
        ok_seat &= o < _OVERLAP_LIMIT_MM3 and dist < 1e-6
    checks.append(_check("modules_seat", "Kolejne części stykają się na półce i skosie 45° (odległość 0) bez "
                         "kolizji; rura krótsza o riser_joint_gap (REQ-005).", ok_seat,
                         {"overlap_mm3": 0, "distance_mm": 0}, seats, msg="parts do not seat"))

    # riser (REQ-001): bore free from the floor to the cap, wall present in every part
    z_cap = st.top_z_mm - st.cap_mm
    free = _overlap(parts, _riser_probe(r, rs.bore_r_mm - _PROBE_MM, st.floor_mm, z_cap))
    hits = {name: round(_vol(pt & _riser_probe(r, rs.bore_r_mm + _PROBE_MM, st.floor_mm, z_cap)), 4)
            for name, pt in named}
    checks.append(_check("riser_bore_free", "Rura airliftu drożna od dna stopy do daszka (sonda Ø bore − 0,1), "
                         "ścianka rury w każdej części (sonda Ø bore + 0,1).",
                         free < _OVERLAP_LIMIT_MM3 and all(v > _OVERLAP_LIMIT_MM3 for v in hits.values()),
                         {"bore_d_mm": 2 * rs.bore_r_mm},
                         {"inside_probe_mm3": round(free, 6), "wall_probe_mm3": hits}, msg="riser blocked"))

    air = _riser_probe(r, rs.airline_d_mm / 2, st.floor_mm + 1.0, st.top_z_mm + 20.0)
    air_ov = _overlap(parts, air)
    hole_hit = _vol(r.head_in_place() & _riser_probe(r, rs.airline_hole_d_mm / 2 + _PROBE_MM, z_cap - 1,
                                                     st.top_z_mm + 1))
    checks.append(_check("airline_fits_riser", "Wężyk powietrza przechodzi przez otwór daszka i rurę do dna "
                         "stopy bez kolizji; otwór = wężyk + 2 × luz (REQ-001).",
                         air_ov < _OVERLAP_LIMIT_MM3 and hole_hit > _OVERLAP_LIMIT_MM3,
                         {"airline_d_mm": rs.airline_d_mm, "hole_d_mm": rs.airline_hole_d_mm},
                         {"airline_overlap_mm3": round(air_ov, 6), "hole_edge_probe_mm3": round(hole_hit, 4)},
                         msg="airline blocked"))

    flow = math.pi * (rs.bore_r_mm ** 2 - (rs.airline_d_mm / 2) ** 2)
    checks.append(_check("riser_flow_area", "Przekrój przepływu rury (bore − wężyk) ≥ min_riser_flow_area "
                         "(REQ-005).", flow >= p.value("min_riser_flow_area"), p.value("min_riser_flow_area"),
                         {"flow_area_mm2": round(flow, 1), "equivalent_d_mm": round(2 * math.sqrt(flow / math.pi), 2),
                          "air_injection_z_mm": st.floor_mm + 1.0,
                          "submergence_mm": round(d.water_level_mm - st.floor_mm - 1.0, 1)},
                         msg="riser too narrow"))

    # outlet (REQ-001/004): open from the bore to the tank at the water level, closed above the window
    head = r.head_in_place()
    x0, x1 = pr.front_x_mm - 3.0, rs.centre_x_mm

    def line(z: float) -> Part:
        return as_part(Pos(x0, 0, z) * Rot(0, 90, 0) * Cylinder(0.2, x1 - x0, align=_BOTTOM))

    w_lo, w_hi = st.water_range_mm
    open_ = {f"z={z:g}": round(_vol(head & line(z)), 6) for z in (w_lo, d.water_level_mm, w_hi)}
    shut = round(_vol(head & line(st.outlet_z_mm[1] + 1.0)), 4)
    checks.append(_check("outlet_at_water_level", "Wylot otwarty z rury do zbiornika w całym zakresie lustra "
                         "wody (pionowa część okna), powyżej okna ścianka pełna (REQ-001, REQ-004).",
                         all(v < _OVERLAP_LIMIT_MM3 for v in open_.values()) and shut > _OVERLAP_LIMIT_MM3
                         and w_lo <= d.water_level_mm <= w_hi,
                         {"water_level_mm": d.water_level_mm, "water_range_mm": list(st.water_range_mm)},
                         {"probe_overlap_open_mm3": open_, "probe_above_window_mm3": shut}, msg="outlet wrong"))

    # openings (REQ-004): outer wall closed in the substrate, slots only in the modules
    t = pr.wall_mm
    wall_band = extrude(r.profiles.outer, d.substrate_mm) - extrude(r.profiles.inner, d.substrate_mm)
    missing_sub = _vol(wall_band - r.foot)
    module_band = Pos(0, 0, st.seat_z_mm[0]) * (extrude(r.profiles.outer, st.module_mm)
                                                  - extrude(r.profiles.inner, st.module_mm))
    missing_mod = _vol(module_band - r.module_at(0))
    lowest_slot = st.seat_z_mm[0] + d.slots.margin_mm
    checks.append(_check("slots_above_substrate", "Ścianka zewnętrzna pełna w strefie podłoża (brak otworów do "
                         "substrate_depth); szczeliny tylko w modułach, najniższa nad podłożem (REQ-004).",
                         missing_sub < _OVERLAP_LIMIT_MM3 and missing_mod > _OVERLAP_LIMIT_MM3
                         and lowest_slot >= d.substrate_mm,
                         {"substrate_depth_mm": d.substrate_mm, "missing_wall_in_substrate_mm3": 0},
                         {"missing_wall_in_substrate_mm3": round(missing_sub, 6),
                          "slot_area_per_module_mm3": round(missing_mod, 1), "lowest_slot_z_mm": lowest_slot,
                          "slots_per_module": d.slots.per_module, "slot_width_mm": d.slots.width_mm,
                          "wall_mm": t}, msg="opening in the substrate zone"))

    # intakes (REQ-004): the riser takes water only at the foot floor, inside the sponge; wall closed above
    ring = (_riser_probe(r, rs.outer_r_mm - 0.2, st.floor_mm, st.intake_top_z_mm)
            - _riser_probe(r, rs.bore_r_mm + 0.2, st.floor_mm - 1, st.intake_top_z_mm + 1))
    open_intakes = _vol(ring - r.foot)
    closed: dict[str, float] = {}
    spans = [("foot", r.foot, st.intake_top_z_mm + 0.5, st.seat_z_mm[0] - pr.bevel_mm - rs.joint_gap_mm - 0.5)]
    spans += [(f"module_{k + 1}", r.module_at(k), z + 0.5, z + st.module_mm - pr.bevel_mm - rs.joint_gap_mm - 0.5)
              for k, z in enumerate(st.seat_z_mm[:-1])]
    spans += [("head", head, st.seat_z_mm[-1] + 0.5, st.outlet_z_mm[0] - 0.5)]
    for name, pt, z0, z1 in spans:
        band = (_riser_probe(r, rs.outer_r_mm - 0.2, z0, z1) - _riser_probe(r, rs.bore_r_mm + 0.2, z0 - 1, z1 + 1))
        closed[name] = round(_vol(band - pt), 6)
    checks.append(_check("intakes_below_sponge", "Woda wchodzi do rury tylko wlotami przy dnie stopy (wewnątrz "
                         "wkładu gąbki); ścianka rury pełna od wlotów do wylotu (poza szczelinami styku).",
                         open_intakes > _OVERLAP_LIMIT_MM3 and all(v < _OVERLAP_LIMIT_MM3 for v in closed.values()),
                         {"intakes": d.intake_count, "riser_wall_missing_mm3": 0},
                         {"intake_open_mm3": round(open_intakes, 3), "riser_wall_missing_mm3": closed,
                          "intake_angles_deg": list(r.intake_angles_deg)}, msg="riser leaks or no intake"))

    # printability (REQ-003)
    prn: dict[str, Any] = {}
    ok_print = True
    for name, part in print_orientation(r).items():
        rep = analyse(part)
        problems = rep.problems(max_overhang_deg=d.max_overhang_deg, bed_size_mm=d.max_part_size_mm,
                                min_bed_contact_mm2=d.min_bed_contact_mm2)
        bb = part.bounding_box()
        prn[name] = {"max_overhang_deg": round(rep.max_overhang_deg, 2),
                     "horizontal_ceilings": list(rep.horizontal_ceilings),
                     "bed_contact_mm2": round(rep.bed_contact_area_mm2, 1),
                     "size_mm": [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)],
                     "problems": problems}
        ok_print &= not problems
    checks.append(_check("printable_without_supports", "PETG bez podpór: stopa i moduły pionowo, głowica daszkiem "
                         "do stołu; nawisy ≤ limit, brak poziomych sufitów, styk ze stołem ≥ min_bed_contact, "
                         "mieści się na stole (REQ-003).", ok_print, [], prn, msg="not printable"))
    return checks


def build_report(r: FilterResult, exports: dict[str, Any] | None = None,
                 previews: dict[str, Any] | None = None) -> dict[str, Any]:
    checks = run_checks(r)
    d = r.dimensions
    cav = r.profiles.cavity.bounding_box()
    parts: dict[str, Any] = {}
    for name, part in (("foot", r.foot), ("module", r.module), ("head", r.head)):
        m = measure(part)
        parts[name] = {"volume_mm3": round(m.volume_mm3, 3), "surface_area_mm2": round(m.surface_area_mm2, 3),
                       "bounding_box_mm": {"x": round(m.bounding_box_mm.x_mm, 4), "y": round(m.bounding_box_mm.y_mm, 4),
                                           "z": round(m.bounding_box_mm.z_mm, 4)},
                       "print_count": d.stack.module_count if name == "module" else 1}
    return {
        "status": "passed" if all(c.status == "passed" for c in checks) else "failed",
        "model_id": p.MODEL_ID,
        "spec_version": p.SPEC_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "derived": {
            "stack_seat_z_mm": list(d.stack.seat_z_mm), "top_z_mm": d.stack.top_z_mm,
            "water_range_mm": list(d.stack.water_range_mm), "outlet_window_z_mm": list(d.stack.outlet_z_mm),
            "front_arc_radius_mm": round(d.profile.front_r_mm, 3),
            "sponge": {"profile_area_mm2": round(r.profiles.cavity.area, 1),
                       "profile_bbox_mm": [round(cav.size.X, 1), round(cav.size.Y, 1)],
                       "height_mm": round(d.stack.seat_z_mm[-1] - d.stack.floor_mm, 1),
                       "volume_ml": round(r.profiles.cavity.area * (d.stack.seat_z_mm[-1] - d.stack.floor_mm) / 1000, 1)},
        },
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
