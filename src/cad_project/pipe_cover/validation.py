"""Validation of the pipe cover against specs/pipe-cover — measured on the built solids.

Every ``actual`` value is measured on the Build123d parts (probes,
distances, printability scan), never copied from the specification.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any

from build123d import Align, Box, Cylinder, Part, Pos

from cad_project.measurements import measure
from cad_project.pipe_cover import parameters as p
from cad_project.pipe_cover.model import PipeCoverResult
from cad_project.printability import analyse

REPORT_PATH = p.REPO_ROOT / "output" / "pipe-cover" / "reports" / "validation-report.json"
_PROBE = 0.2  # mm, cross-section of measuring probes
_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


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


def _at_least(cid: str, desc: str, minimum: float, actual: float, tol: float = 0.0) -> Check:
    ok = actual >= minimum - tol - 1e-6
    return Check(cid, desc, f">= {minimum}", round(actual, 4), tol, "passed" if ok else "failed",
                 "" if ok else f"{actual:.4f} < {minimum}")


def _flag(cid: str, desc: str, ok: bool, actual: Any, message: str = "") -> Check:
    return Check(cid, desc, True, actual, None, "passed" if ok else "failed", "" if ok else message)


def _volume(shape: Any) -> float:
    return 0.0 if shape is None else float(shape.volume)


def _height_at_radius(part: Part, r: float, probe: float = _PROBE) -> float:
    """Top Z of material in a thin vertical probe at (r, 0)."""
    hit = part & (Pos(r, 0, -1) * Cylinder(probe / 2, 100, align=_BOTTOM))
    return 0.0 if hit is None or not hit.solids() else hit.bounding_box().max.Z


def _hole_across_flats(assembly: Part, z: float) -> float:
    """Free span through the axis along X at height z (= hex across flats)."""
    hit = assembly & (Pos(0, 0, z) * Box(200, _PROBE, _PROBE))
    xs = [s.bounding_box() for s in hit.solids()]
    right = min(b.min.X for b in xs if b.min.X > -1e-6)
    left = max(b.max.X for b in xs if b.max.X < 1e-6)
    return right - left


def run_checks(result: PipeCoverResult) -> list[Check]:
    d = result.dimensions
    half, other = result.half, result.other_half
    assembly = half + other
    bb = assembly.bounding_box()
    checks = [
        _near("outer_diameter", "Średnica złożonej rozety (obrys X i Y).",
              p.value("outer_diameter"), max(bb.size.X, bb.size.Y), p.tolerance("outer_diameter")),
        _near("height_at_hole",
              "Wysokość przy otworze (sonda na płaskim czole między ścianką a narożnikiem).",
              p.value("height_at_hole"),
              _height_at_radius(assembly, (d.hole_across_flats_mm / 2 + d.hole_circumradius_mm) / 2),
              p.tolerance("height_at_hole")),
        _near("height_at_edge", "Wysokość krawędzi zewnętrznej (sonda Ø0,02 mm na obwodzie).",
              p.value("height_at_edge"),
              _height_at_radius(assembly, d.outer_radius_mm - 0.011, probe=0.02),
              p.tolerance("height_at_edge")),
        _near("hex_hole_across_flats",
              "Otwór sześciokątny między ściankami = pomiar zaworu + 2 × luz (sonda wzdłuż X).",
              p.value("hex_across_flats") + 2 * p.value("hex_clearance"),
              _hole_across_flats(assembly, 1.0), 2 * p.tolerance("hex_clearance")),
    ]
    split_y = sorted(
        round(abs(v.Y), 3) for v in half.vertices() if abs(v.X) < 1e-6 and abs(v.Z) < 1e-6
    )
    checks.append(_flag(
        "two_halves_split_through_corners",
        "Podział płaszczyzną X=0 przechodzi przez narożniki otworu (wierzchołki na osi Y).",
        any(abs(y - d.hole_circumradius_mm) < 1e-3 for y in split_y),
        {"split_vertices_abs_y": split_y[:6], "hole_corner_radius": round(d.hole_circumradius_mm, 4)},
        "no vertex of the half at the hex corner on the split plane",
    ))
    inter = _volume(half & other)
    checks.append(_flag("assembly_no_interference", "Złożone połówki nie przenikają się.",
                        inter < 1e-3, round(inter, 6), f"overlap {inter:.4f} mm^3"))
    gap = result.tongue.distance_to(half)
    checks.append(_at_least("snap_engaged_with_clearance",
                            "Języczek drugiej połówki w gnieździe z luzem (odległość brył).",
                            d.snap_clearance_mm, gap, p.tolerance("snap_clearance")))
    pulled = Pos(-(d.snap_clearance_mm + 0.5), 0, 0) * result.tongue
    caught = _volume(pulled & half)
    checks.append(_flag("snap_hook_retains",
                        "Wysunięty o luz + 0,5 mm języczek zahacza o ściankę wycięcia (trzyma).",
                        caught > 1e-3, round(caught, 4), "hook does not catch the notch wall"))
    rep = analyse(half)
    problems = rep.problems(max_overhang_deg=d.max_overhang_deg, bed_size_mm=d.bed_size_mm,
                            min_bed_contact_mm2=0.0)
    checks.append(_flag("half_printable_without_supports",
                        "Połówka w orientacji druku: nawisy ≤ limit, brak poziomych sufitów.",
                        not problems, {"max_overhang_deg": round(rep.max_overhang_deg, 2),
                                       "horizontal_ceilings": list(rep.horizontal_ceilings)},
                        "; ".join(problems)))
    checks.append(_at_least("fits_printer_bed", "Połówka mieści się na stole (zapas do krawędzi).",
                            0.0, d.bed_size_mm - rep.footprint_mm))
    m = measure(half)
    checks.append(_flag("half_single_valid_solid", "Połówka to jedna poprawna bryła.",
                        m.solid_count == 1 and m.is_valid,
                        {"solid_count": m.solid_count, "is_valid": m.is_valid}))
    return checks


def build_report(result: PipeCoverResult, exports: dict[str, Any] | None = None,
                 previews: dict[str, Any] | None = None) -> dict[str, Any]:
    checks = run_checks(result)
    m = measure(result.half)
    overall = "passed" if all(c.status == "passed" for c in checks) else "failed"
    return {
        "status": overall,
        "model_id": p.MODEL_ID,
        "spec_version": p.SPEC_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "dimensions": {k: (round(v, 4) if isinstance(v, float) else v)
                       for k, v in asdict(result.dimensions).items()},
        "features": asdict(result.features),
        "parts": {"half": {"model": {
            "volume_mm3": round(m.volume_mm3, 3),
            "surface_area_mm2": round(m.surface_area_mm2, 3),
            "bounding_box_mm": {"x": round(m.bounding_box_mm.x_mm, 4),
                                "y": round(m.bounding_box_mm.y_mm, 4),
                                "z": round(m.bounding_box_mm.z_mm, 4)},
            "print_count": 2,
        }}},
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
