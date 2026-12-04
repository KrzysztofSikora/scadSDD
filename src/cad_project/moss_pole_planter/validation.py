"""Validation of the moss-pole planter against specs/moss-pole-planter — measured on the solids.

Every ``actual`` value is measured on the built Build123d parts (bounding
boxes, probes, intersections, distances, printability scan), never copied
from the specification.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any

from build123d import Align, Box, Cylinder, Part, Pos

from cad_project.measurements import measure
from cad_project.moss_pole_planter import parameters as p
from cad_project.moss_pole_planter.model import (
    PlanterResult,
    drain_positions,
    drip_positions,
    lid_print_oriented,
)
from cad_project.printability import analyse

REPORT_PATH = p.REPO_ROOT / "output" / "moss-pole-planter" / "reports" / "validation-report.json"
_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)
_PROBE_MARGIN_MM = 0.1   # probe radius = hole radius − margin
_OVERLAP_LIMIT_MM3 = 1e-3


@dataclass(frozen=True)
class Check:
    id: str
    description: str
    expected: Any
    actual: Any
    tolerance: float | None
    status: str
    message: str = ""


def _near(cid: str, desc: str, expected: float, actual: float, tol: float) -> Check:
    ok = abs(actual - expected) <= tol + 1e-6
    return Check(cid, desc, expected, round(actual, 4), tol, "passed" if ok else "failed",
                 "" if ok else f"|{actual:.4f} - {expected}| > {tol}")


def _flag(cid: str, desc: str, ok: bool, actual: Any, message: str = "") -> Check:
    return Check(cid, desc, True, actual, None, "passed" if ok else "failed", "" if ok else message)


def _volume(shape: Any) -> float:
    if shape is None:
        return 0.0
    return float(sum(s.volume for s in shape.solids())) if hasattr(shape, "solids") else 0.0


def print_oriented_parts(result: PlanterResult) -> dict[str, Part]:
    """Every distinct printed part, resting on Z = 0 as it is printed."""
    return {"pot": result.pot.part, "saucer": result.saucer.part, "segment": result.segment.part,
            "reservoir": result.reservoir.part, "lid": lid_print_oriented(result.lid.part)}


def _open_holes(part: Part, positions: list[tuple[float, float]], d: float,
                z0: float, height: float) -> int:
    """Number of positions where a probe Ø(d − 2·margin) passes without hitting material."""
    r = d / 2 - _PROBE_MARGIN_MM
    return sum(
        1 for x, y in positions
        if _volume(part & (Pos(x, y, z0) * Cylinder(r, height, align=_BOTTOM))) < 1e-6
    )


def _water_cavity_ml(result: PlanterResult) -> float:
    """Closed volume above the funnel floor up to the start of the lid thread."""
    d = result.dimensions
    res = result.reservoir.part
    plugs = [Pos(x, y, 0) * Cylinder(d.drip_hole_d_mm / 2 + 0.05, d.reservoir_length_mm,
                                     align=_BOTTOM) for x, y in drip_positions(d)]
    filled = res.fuse(*plugs)  # plug the drip holes so the water cavity separates
    top = d.reservoir_length_mm - d.thread.female_length_mm
    region = Cylinder(d.pole_inner_r_mm - 0.01, top, align=_BOTTOM)
    cavity = region - filled
    solids = sorted(cavity.solids(), key=lambda s: s.bounding_box().max.Z)
    return solids[-1].volume / 1000.0 if solids else 0.0


def run_checks(result: PlanterResult) -> list[Check]:  # noqa: PLR0915 - flat list of checks
    d = result.dimensions
    t = d.thread
    seg, pot, saucer = result.segment.part, result.pot.part, result.saucer.part
    seg_bb, pot_bb = seg.bounding_box(), pot.bounding_box()
    checks = [
        _near("pole_outer_diameter", "Średnica zewnętrzna segmentu (obrys X/Y).",
              p.value("pole_outer_diameter"), max(seg_bb.size.X, seg_bb.size.Y),
              p.tolerance("pole_outer_diameter")),
        _near("segment_length", "Wysokość segmentu (obrys Z, z przewężeniem).",
              p.value("segment_length"), seg_bb.size.Z, p.tolerance("segment_length")),
        _near("pot_top_diameter", "Średnica doniczki przy krawędzi (obrys X/Y).",
              p.value("pot_top_diameter"), max(pot_bb.size.X, pot_bb.size.Y),
              p.tolerance("pot_top_diameter")),
        _near("pot_height", "Wysokość doniczki (obrys Z).",
              p.value("pot_height"), pot_bb.size.Z, p.tolerance("pot_height")),
    ]
    printed = print_oriented_parts(result)
    sizes = {n: round(max(b.size.X, b.size.Y, b.size.Z), 3)
             for n, b in ((n, part.bounding_box()) for n, part in printed.items())}
    biggest = max(sizes.values())
    checks.append(_flag("parts_fit_with_margin",
                        f"Największy wymiar każdej części ≤ max_part_size {d.max_part_size_mm} mm "
                        "(zapas do stołu P1S).",
                        biggest <= d.max_part_size_mm + 1e-6, sizes,
                        f"largest part {biggest} mm > {d.max_part_size_mm} mm"))

    # --- water: closed reservoir + open drip holes ------------------------------------
    drips = drip_positions(d)
    n_drip = _open_holes(result.reservoir.part, drips, d.drip_hole_d_mm, 0.0,
                         d.funnel_apex_z_mm + d.pole_inner_r_mm)
    checks.append(_flag("drip_holes_open",
                        "Każdy otworek kroplujący w lejkowym dnie zbiornika jest przelotowy (sonda).",
                        n_drip == len(drips) == d.drip_hole_count,
                        {"open": n_drip, "declared": d.drip_hole_count},
                        f"{n_drip}/{d.drip_hole_count} drip holes open"))
    water = _water_cavity_ml(result)
    checks.append(_flag("reservoir_water_volume",
                        "Zbiornik ma zamkniętą komorę na wodę nad lejkiem (objętość zmierzona, ml).",
                        water > 0, {"volume_ml": round(water, 1)}, "no closed water cavity"))

    # --- pot: drain holes, socket, saucer ---------------------------------------------
    drains = drain_positions(d)
    n_drain = _open_holes(pot, drains, d.drain_hole_d_mm, -1.0, d.pot_floor_mm + 2.0)
    checks.append(_flag("pot_drain_holes_open",
                        "Otwory odpływowe w dnie doniczki są przelotowe (sonda, z otworem w osi gniazda).",
                        n_drain == len(drains), {"open": n_drain, "declared": len(drains)},
                        f"{n_drain}/{len(drains)} drain holes open"))
    placed = dict(result.assembled())
    pot_seg = _volume(placed["pot"] & placed["segment-1"])
    lifted = Pos(0, 0, t.pitch_mm / 2) * placed["segment-1"]
    caught = _volume(placed["pot"] & lifted)
    checks.append(_flag("pot_socket_thread_fits",
                        "Segment wkręcony w gniazdo doniczki: brak kolizji, a wyciągnięty bez obrotu "
                        "o pół skoku zahacza gwintem (gwint w zazębieniu).",
                        pot_seg < _OVERLAP_LIMIT_MM3 and caught > 1.0,
                        {"overlap_mm3": round(pot_seg, 6), "pulled_half_pitch_overlap_mm3": round(caught, 2)},
                        "socket thread collides or does not engage"))
    ring = saucer & (Pos(0, 0, d.saucer_rim_height_mm - 1.0) * Box(3 * d.saucer_r_mm, 0.2, 0.2))
    saucer_inner = min(b.bounding_box().min.X for b in ring.solids() if b.bounding_box().min.X > 0)
    foot = placed["pot"] & (Pos(0, 0, placed["pot"].bounding_box().min.Z)
                            * Cylinder(d.pot_top_r_mm + 5, 0.5, align=_BOTTOM))
    foot_r = foot.bounding_box().size.X / 2
    drain_reach = max(math.hypot(x, y) for x, y in drains) + d.drain_hole_d_mm / 2
    pot_saucer = _volume(placed["pot"] & placed["saucer"])
    checks.append(_flag("saucer_catches_pot",
                        "Dno doniczki i wszystkie otwory odpływowe mieszczą się w podstawce; "
                        "doniczka stoi na żeberkach bez kolizji.",
                        foot_r < saucer_inner and drain_reach < saucer_inner
                        and pot_saucer < _OVERLAP_LIMIT_MM3,
                        {"pot_foot_r": round(foot_r, 2), "saucer_inner_r": round(saucer_inner, 2),
                         "drain_reach_r": round(drain_reach, 2), "overlap_mm3": round(pot_saucer, 6)},
                        "pot foot/drain holes outside the saucer or colliding"))

    # --- joints -----------------------------------------------------------------------
    names = [n for n, _ in result.assembled()]
    overlaps = {f"{a}/{b}": round(_volume(placed[a] & placed[b]), 6)
                for a, b in zip(names[1:], names[2:], strict=False)}
    overlaps["saucer/pot"] = round(pot_saucer, 6)
    checks.append(_flag("assembly_no_interference",
                        "Złożenie (podstawka, doniczka, segmenty, zbiornik, pokrywka): sąsiednie "
                        "części nie przenikają się.",
                        all(v < _OVERLAP_LIMIT_MM3 for v in overlaps.values()), overlaps,
                        "parts overlap in the assembly"))
    gap = placed["segment-1"].distance_to(placed["segment-2"])
    expected_gap = t.normal_clearance_mm
    tol = p.tolerance("thread_clearance") * math.sin(math.radians(t.flank_angle_deg))
    checks.append(_near("thread_fit_clearance",
                        "Najmniejsza szczelina w złączu segment/segment = luz × sin(kąt flanki) "
                        "(zmierzona odległość brył).", round(expected_gap, 4), gap, round(tol, 4)))

    # --- printability -----------------------------------------------------------------
    reports, problems = {}, []
    for name, part in printed.items():
        rep = analyse(part)
        reports[name] = {"max_overhang_deg": round(rep.max_overhang_deg, 2),
                         "horizontal_ceilings": list(rep.horizontal_ceilings),
                         "bed_contact_mm2": round(rep.bed_contact_area_mm2, 1)}
        problems += [f"{name}: {m}" for m in rep.problems(
            max_overhang_deg=d.max_overhang_deg, bed_size_mm=d.max_part_size_mm,
            min_bed_contact_mm2=0.0)]
    checks.append(_flag("all_parts_printable_without_supports",
                        "Każda część w orientacji druku: nawisy ≤ limit, brak poziomych sufitów.",
                        not problems, reports, "; ".join(problems)))
    bad = {n: {"solids": m.solid_count, "valid": m.is_valid}
           for n, m in ((n, measure(part)) for n, part in printed.items())
           if not (m.solid_count == 1 and m.is_valid)}
    checks.append(_flag("parts_single_valid_solid", "Każda część to jedna poprawna bryła.",
                        not bad, bad or "all ok", f"invalid parts: {bad}"))
    return checks


def build_report(result: PlanterResult, exports: dict[str, Any] | None = None,
                 previews: dict[str, Any] | None = None) -> dict[str, Any]:
    checks = run_checks(result)
    counts = {"pot": 1, "saucer": 1, "segment": result.dimensions.segment_count, "reservoir": 1,
              "lid": 1}
    parts = {}
    for name, part in print_oriented_parts(result).items():
        m = measure(part)
        parts[name] = {"model": {
            "volume_mm3": round(m.volume_mm3, 3),
            "surface_area_mm2": round(m.surface_area_mm2, 3),
            "bounding_box_mm": {"x": round(m.bounding_box_mm.x_mm, 4),
                                "y": round(m.bounding_box_mm.y_mm, 4),
                                "z": round(m.bounding_box_mm.z_mm, 4)},
            "print_count": counts[name],
        }}
    overall = "passed" if all(c.status == "passed" for c in checks) else "failed"
    feats = {n: asdict(getattr(result, n).features) for n in counts}
    return {
        "status": overall,
        "model_id": p.MODEL_ID,
        "spec_version": p.SPEC_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "dimensions": {k: (round(v, 4) if isinstance(v, float) else v)
                       for k, v in asdict(result.dimensions).items()},
        "features": feats,
        "assembly": [asdict(pl) for pl in result.placements],
        "parts": parts,
        "checks": [asdict(c) for c in checks],
        "exports": exports or {},
        "previews": previews or {},
    }


def error_report(exc: Exception, stage: str) -> dict[str, Any]:
    return {
        "status": "failed",
        "model_id": p.MODEL_ID,
        "spec_version": p.SPEC_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "error": {"stage": stage, "type": type(exc).__name__, "message": str(exc)},
        "checks": [],
    }
