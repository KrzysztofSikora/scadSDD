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

from build123d import Align, Box, Cylinder, Part, Plane, Pos, Rot

from cad_project.geom_utils import as_part, revolve_profile
from cad_project.measurements import measure
from cad_project.moss_pole_planter import parameters as p
from cad_project.moss_pole_planter.model import (
    PlanterResult,
    below_soil_cone,
    bottom_slot_offsets,
    drip_positions,
    floor_slot_angles,
    insert_print_oriented,
    lid_print_oriented,
    segment_window_positions,
    stem_outer_profile,
)
from cad_project.printability import analyse, overhang_faces

REPORT_PATH = p.REPO_ROOT / "output" / "moss-pole-planter" / "reports" / "validation-report.json"
_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)
_PROBE_MARGIN_MM = 0.1   # probe radius = hole radius − margin
_PROBE_R_MM = 0.1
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
    return {"cover": result.cover.part, "insert": insert_print_oriented(result.insert.part),
            "stem": result.stem.part, "sieve": result.sieve.part,
            "segment": result.segment.part, "reservoir": result.reservoir.part,
            "lid": lid_print_oriented(result.lid.part)}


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


def _top_of_material(part: Part, x: float, y: float, z0: float, z1: float) -> float | None:
    """Highest Z of material in a thin vertical probe at (x, y) within [z0, z1]."""
    hit = part & (Pos(x, y, z0) * Cylinder(_PROBE_R_MM, z1 - z0, align=_BOTTOM))
    solids = hit.solids() if hit is not None and hit._wrapped is not None else []  # noqa: SLF001
    return max(s.bounding_box().max.Z for s in solids) if solids else None


def _bottom_of_material(part: Part, x: float, y: float, z0: float, z1: float) -> float | None:
    hit = part & (Pos(x, y, z0) * Cylinder(_PROBE_R_MM, z1 - z0, align=_BOTTOM))
    solids = hit.solids() if hit is not None and hit._wrapped is not None else []  # noqa: SLF001
    return min(s.bounding_box().min.Z for s in solids) if solids else None


def _polar(r: float, deg: float) -> tuple[float, float]:
    return r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))


def cover_fit_core(result: PlanterResult) -> Part:
    """The real cover clipped 0.05 mm inside its twist valleys.

    Keeps the cover's actual interior, seat, floor and rim (everything the insert
    and the water touch) but drops the lofted B-spline twist skin, which makes
    OCCT booleans/distances against the whole cover ~10× slower. The twist only
    adds material outside the plain wall (REQ-019), so fit checks on this core
    are equivalent; the skin itself is measured by ``_twist_checks``.
    """
    c = result.dimensions.cover
    h = c.height_mm
    clip = revolve_profile([(0.0, -1.0), (c.bottom_r_mm - c.lean - 0.05, -1.0),
                            (c.bottom_r_mm + c.lean * (h + 1) - 0.05, h + 1),
                            (0.0, h + 1)])
    return as_part(result.cover.part & clip)


def _cover_insert_checks(result: PlanterResult, placed: dict[str, Part],
                         cover: Part) -> list[Check]:
    d = result.dimensions
    c, t = d.cover, d.thread
    insert = result.insert.part
    out: list[Check] = []
    # seat: insert hangs on the cover seat, clearance below it, collar proud of the rim
    overlap = _volume(cover & insert)
    seat_gap = insert.distance_to(cover)
    below = insert & (Pos(0, 0, -1) * Cylinder(c.seat_r_mm + 5, c.seat_start_z_mm - 1, align=_BOTTOM))
    side_gap = below.distance_to(cover)
    proud = insert.bounding_box().max.Z - cover.bounding_box().max.Z
    expected_side = c.clearance_mm * math.cos(math.atan(c.lean))
    ok = (overlap < _OVERLAP_LIMIT_MM3 and seat_gap < 0.01
          and side_gap >= expected_side - p.tolerance("fit_clearance")
          and abs(proud - c.rim_height_mm) <= p.tolerance("insert_rim_height") + 1e-6)
    out.append(_flag("insert_seated_in_cover",
                     "Wkład wisi na gnieździe 45° osłonki (styk, bez kolizji), poniżej gniazda luz "
                     "≥ fit_clearance, kołnierz wystaje o insert_rim_height.", ok,
                     {"overlap_mm3": round(overlap, 6), "seat_gap_mm": round(seat_gap, 4),
                      "clearance_below_seat_mm": round(side_gap, 4),
                      "expected_clearance_mm": round(expected_side, 4), "rim_proud_mm": round(proud, 3)},
                     "insert does not sit on the seat with the declared clearance"))
    # funnel slope, both sides, measured half-way between two slots
    a_free = 180.0 / c.floor_slot_count
    r1, r2 = c.column_r_mm + 20.0, c.column_r_mm + 45.0
    z1 = _top_of_material(insert, *_polar(r1, a_free), c.column_bottom_z_mm, c.seat_start_z_mm - 20)
    z2 = _top_of_material(insert, *_polar(r2, a_free), c.column_bottom_z_mm, c.seat_start_z_mm - 20)
    slope = math.degrees(math.atan2((z2 or 0) - (z1 or 0), r2 - r1))
    out.append(_near("funnel_soil_side_slope", "Spadek gładkiego lejka od strony ziemi (sondy na r1, r2).",
                     c.soil_slope_deg, slope, p.tolerance("funnel_soil_slope_deg")))
    b1 = _bottom_of_material(insert, *_polar(r1, a_free), c.column_bottom_z_mm + 0.5, c.seat_start_z_mm)
    b2 = _bottom_of_material(insert, *_polar(r2, a_free), c.column_bottom_z_mm + 0.5, c.seat_start_z_mm)
    under_deg = math.degrees(math.atan2((b2 or 0) - (b1 or 0), r2 - r1))
    thick = [round((z or 0) - (b or 0), 3) for z, b in ((z1, b1), (z2, b2))]
    # a probe of radius ρ on a slope reads 2·ρ·tan(slope) more (top max, bottom min)
    t_expected = (c.insert_wall_mm / math.cos(math.radians(c.soil_slope_deg))
                  + 2 * _PROBE_R_MM * math.tan(math.radians(c.soil_slope_deg)))
    ok = (abs(under_deg - c.soil_slope_deg) <= p.tolerance("funnel_soil_slope_deg") + 1e-6
          and all(abs(x - t_expected) < 0.05 for x in thick))
    out.append(_flag("funnel_smooth_underside",
                     "Spód lejka gładki (jak v5.1.0): ten sam spadek co strona ziemi, stała grubość "
                     "(sondy od dołu i od góry na r1, r2).", ok,
                     {"underside_slope_deg": round(under_deg, 3), "vertical_thickness_mm": thick,
                      "expected_thickness_mm": round(t_expected, 3)},
                     "funnel underside is not a smooth cone parallel to the soil side"))
    # water level = funnel underside next to the column
    cup = _bottom_of_material(insert, *_polar(c.column_r_mm + 1.0, a_free),
                              c.column_bottom_z_mm + 0.5, c.seat_start_z_mm)
    level = cup if cup is not None else 0.0
    col_bottom = insert.bounding_box().min.Z
    stem_part = placed["stem"]
    stem_bottom = stem_part.bounding_box().min.Z
    sieve_bottom = placed["sieve"].bounding_box().min.Z
    axis = Pos(0, 0, stem_bottom - 1) * Cylinder(3.0, sieve_bottom - stem_bottom + 0.5, align=_BOTTOM)
    bore_blocked = _volume(stem_part & axis)
    slots = bottom_slot_offsets(d)
    n_bottom = _open_holes(insert, [(0.0, y) for y in slots], c.bottom_slot_width_mm + 2 * _PROBE_MARGIN_MM
                           - 0.4, col_bottom - 1, c.bottom_thickness_mm + 2)
    cavity = Cylinder(c.cover_inner_r(level), level, align=_BOTTOM) & (
        Pos(0, 0, c.floor_mm) * Cylinder(c.top_r_mm, level - c.floor_mm, align=_BOTTOM))
    water = _volume(cavity - cover - insert) / 1000.0
    ok = bore_blocked < 1e-6 and n_bottom == len(slots) and water > 0
    out.append(_flag("pole_drains_to_cover",
                     "Odpływ tyczki (REQ-024): spod sitka otwór trzonu przelotowy w osi aż do kolumny, "
                     "szczeliny dna kolumny przelotowe — nadmiar wody z mchu trafia do osłonki "
                     "(pojemność do spodu lejka, ml).", ok,
                     {"stem_bore_blocked_mm3": round(bore_blocked, 6),
                      "bottom_slots_open": f"{n_bottom}/{len(slots)}",
                      "water_level_z_mm": round(level, 2), "column_bottom_z_mm": round(col_bottom, 2),
                      "cover_water_ml": round(water, 1)},
                     "the pole does not drain into the cover"))
    # drainage: funnel slots open into the cover, cover floor closed (no saucer)
    r_mid = c.column_r_mm + c.floor_slot_inner_offset_mm + c.floor_slot_length_mm / 2
    angles = floor_slot_angles(d)
    n_open = _open_holes(insert, [_polar(r_mid, a) for a in angles],
                         c.floor_slot_width_mm + 2 * _PROBE_MARGIN_MM - 0.4,
                         c.column_bottom_z_mm, c.seat_start_z_mm - c.column_bottom_z_mm - 30)
    under = [(0.0, 0.0)] + [_polar(r_mid, a) for a in angles]  # below the column and each slot
    floor_hits = sum(1 for x, y in under
                     if _volume(cover & (Pos(x, y, -1) * Cylinder(0.5, c.floor_mm + 1.5,
                                                                    align=_BOTTOM))) > 1e-6)
    ok = n_open == len(angles) == c.floor_slot_count and floor_hits == len(angles) + 1
    out.append(_flag("cover_holds_drainage",
                     "Nadmiar wody spływa szczelinami lejka do osłonki, a jej pełne dno ją zatrzymuje "
                     "(bez podstawki).", ok,
                     {"funnel_slots_open": f"{n_open}/{c.floor_slot_count}",
                      "cover_floor_closed_probes": f"{floor_hits}/{len(angles) + 1}"},
                     "funnel slots blocked or cover floor open"))
    # pole socket in the insert (the underground stem screws in)
    seg = placed["stem"]
    ov = _volume(placed["insert"] & seg)
    caught = _volume(placed["insert"] & (Pos(0, 0, t.pitch_mm / 2) * seg))
    out.append(_flag("insert_socket_thread_fits",
                     "Trzon wkręcony w gniazdo wkładu: brak kolizji, a wyciągnięty bez obrotu o pół "
                     "skoku zahacza gwintem (gwint w zazębieniu).",
                     ov < _OVERLAP_LIMIT_MM3 and caught > 1.0,
                     {"overlap_mm3": round(ov, 6), "pulled_half_pitch_overlap_mm3": round(caught, 2)},
                     "socket thread collides or does not engage"))
    fill = c.height_mm - 10.0  # soil up to 10 mm below the rim
    z0 = c.column_bottom_z_mm
    region = revolve_profile([(0, z0), (c.insert_inner_r(z0), z0),
                              (c.insert_inner_r(fill), fill), (0, fill)])
    stem_pl = next(pl for pl in result.placements if pl.name == "stem")
    stem_env = Pos(0, 0, stem_pl.z_mm) * revolve_profile(stem_outer_profile(d))
    soil = _volume(region - below_soil_cone(d) - insert - stem_env) / 1e6
    out.append(_flag("soil_volume",
                     "Objętość ziemi we wkładzie (do 10 mm pod krawędzią, na zewnątrz trzonu; "
                     "podłoże w trzonie nie wliczone).",
                     soil > 0, {"soil_l": round(soil, 3)}, "no soil space"))
    return out


def _insert_supports_check(result: PlanterResult, oriented: Part) -> Check:
    """REQ-017: the only insert faces steeper than the limit are the smooth
    funnel underside (slicer supports, as planter v5.1.0) — measured on the solid."""
    d = result.dimensions
    c = d.cover
    shift = oriented.bounding_box().min.Z - result.insert.part.bounding_box().min.Z
    m = math.tan(math.radians(c.soil_slope_deg))
    z_lo = c.cup_z_mm + shift - 0.01
    z_hi = c.cup_z_mm + m * (c.insert_outer_r(c.seat_start_z_mm) - c.column_r_mm) + shift + 0.01
    underside, offending = 0.0, []
    for angle, face in overhang_faces(oriented, d.max_overhang_deg):
        bb = face.bounding_box()
        if z_lo <= bb.min.Z and z_hi >= bb.max.Z and abs(angle - (90.0 - c.soil_slope_deg)) <= 0.5:
            underside += face.area
        else:
            offending.append((round(angle, 1), round(bb.min.Z, 2)))
    rep = analyse(oriented)
    ok = not offending and not rep.horizontal_ceilings and underside > 0
    return _flag("insert_supports_only_under_funnel",
                 "Wkład: jedyne nawisy > limitu to gładki spód lejka (podpory w slicerze, jak v5.1.0); "
                 "poza nim nawisy ≤ limit, brak poziomych sufitów.", ok,
                 {"funnel_underside_area_mm2": round(underside, 1), "other_overhangs": offending,
                  "horizontal_ceilings": list(rep.horizontal_ceilings),
                  "bed_contact_mm2": round(rep.bed_contact_area_mm2, 1)},
                 f"unexpected overhangs (angle, z): {offending}")


_TWIST_BIN_DEG = 2.0
_TWIST_SAMPLES_PER_EDGE = 3600

_Samples = list[tuple[float, float]]          # (θ deg, r mm)


def _twist_section(result: PlanterResult, z: float) -> tuple[_Samples, _Samples]:
    """Outer and inner contour samples (θ, r) of the cover's horizontal section at z.

    One planar section (BRepAlgo) per height, its edges sampled densely; samples
    are split into outer skin / inner wall by a radius threshold halfway through
    the plain wall (the twist only adds material outside it).
    """
    c = result.dimensions.cover
    split_r = c.cover_inner_r(z) + c.wall_mm / 2
    section = result.cover.part.intersect(Plane.XY.offset(z))
    outer: _Samples = []
    inner: _Samples = []
    for e in section.edges() if section is not None else []:
        for i in range(_TWIST_SAMPLES_PER_EDGE):
            v = e.position_at(i / _TWIST_SAMPLES_PER_EDGE)
            r = math.hypot(v.X, v.Y)
            (outer if r > split_r else inner).append((math.degrees(math.atan2(v.Y, v.X)) % 360.0, r))
    return outer, inner


def _binned(samples: _Samples, pick: Any) -> dict[int, float]:
    bins: dict[int, list[float]] = {}
    for th, r in samples:
        bins.setdefault(int(th // _TWIST_BIN_DEG), []).append(r)
    return {k: pick(rs) for k, rs in bins.items()}


def _crest_phase_deg(samples: _Samples, n_ribs: int) -> float:
    """Angle of a crest from the N-th Fourier component of r(θ) (2° bin means)."""
    prof = _binned(samples, lambda rs: sum(rs) / len(rs))
    re = sum(r * math.cos(n_ribs * math.radians((k + 0.5) * _TWIST_BIN_DEG)) for k, r in prof.items())
    im = sum(r * math.sin(n_ribs * math.radians((k + 0.5) * _TWIST_BIN_DEG)) for k, r in prof.items())
    return math.degrees(math.atan2(im, re)) / n_ribs


def _twist_checks(result: PlanterResult) -> list[Check]:
    c = result.dimensions.cover
    z1, z2 = 0.1 * c.height_mm, 0.9 * c.height_mm
    (out1, in1), (out2, in2) = _twist_section(result, z1), _twist_section(result, z2)
    prof = _binned(out1, lambda rs: sum(rs) / len(rs))
    n_bins = int(round(360.0 / _TWIST_BIN_DEG))
    rs1 = [prof[k] for k in range(n_bins) if k in prof]
    crests = sum(1 for i in range(len(rs1)) if rs1[i] > rs1[i - 1] and rs1[i] >= rs1[(i + 1) % len(rs1)])
    height = max(r for _, r in out1) - min(r for _, r in out1)
    period = 360.0 / c.twist_rib_count
    turn = (_crest_phase_deg(out2, c.twist_rib_count) - _crest_phase_deg(out1, c.twist_rib_count))
    turn = (turn + period / 2) % period - period / 2          # crest shift, modulo one rib
    expected_turn = c.twist_angle_deg * (z2 - z1) / c.height_mm
    expected_turn_mod = (expected_turn + period / 2) % period - period / 2
    ok = (crests == c.twist_rib_count
          and abs(height - c.twist_rib_height_mm) <= p.tolerance("twist_rib_height") + 1e-6
          and abs(turn - expected_turn_mod) <= p.tolerance("twist_angle_deg") + 1e-6)
    out = [_flag("cover_twist_ribs",
                 "Osłonka twist: liczba grzbietów, ich wysokość (max − min promienia obrysu) i skręt "
                 "między 10% a 90% wysokości (przekrój poziomy; skręt modulo podziałka grzbietów).", ok,
                 {"crests": crests, "rib_height_mm": round(height, 3),
                  "crest_turn_deg_mod_pitch": round(turn, 2),
                  "expected_turn_deg_mod_pitch": round(expected_turn_mod, 2),
                  "expected_turn_deg": round(expected_turn, 2)},
                 "twist ribs differ from the specification")]
    walls = []
    for o, i in ((out1, in1), (out2, in2)):
        omin, imax = _binned(o, min), _binned(i, max)
        walls += [omin[k] - imax[k] for k in omin if k in imax]   # conservative per 2° bin
    out.append(_flag("cover_min_wall",
                     "Najcieńsza ścianka osłonki (w dolinie twistu) ≥ cover_wall − tolerancja; wnętrze "
                     "bez zmian (pozioma grubość z przekroju, w koszykach 2° zachowawczo min − max).",
                     min(walls) >= c.wall_mm - p.tolerance("cover_wall") - 1e-6,
                     {"min_wall_mm": round(min(walls), 3), "max_wall_mm": round(max(walls), 3)},
                     f"wall {min(walls):.3f} mm < {c.wall_mm} mm"))
    return out


def _radial_open(part: Part, angle_deg: float, z: float, r0: float, r1: float, half: float) -> bool:
    """A radial probe (square ``2·half``) through the wall at (angle, z) meets no material."""
    probe = Rot(0, 0, angle_deg) * Pos((r0 + r1) / 2, 0, z) * Box(r1 - r0, 2 * half, 2 * half)
    return _volume(part & probe) < 1e-6


def _segment_windows_check(result: PlanterResult) -> Check:
    """REQ-023: every declared leaf window is open (radial probe at its centre), the
    tip + tilt overhang is within the limit (measured on the window faces)."""
    d = result.dimensions
    seg = result.segment.part
    pos = segment_window_positions(d)
    n_open = sum(1 for a, z in pos
                 if _radial_open(seg, a, z, d.pole_inner_r_mm - 1, d.pole_r_mm + 1, 1.0))
    # window side faces lie in the pole wall: steepest overhang among faces inside the window band
    z_lo, z_hi = d.window_z_range_mm
    z_lo, z_hi = z_lo - d.window_half_height_mm, z_hi + d.window_half_height_mm
    worst = 0.0
    for angle, face in overhang_faces(seg, 0.0):
        c = face.center()
        if z_lo <= c.Z <= z_hi and d.pole_inner_r_mm - 0.1 < math.hypot(c.X, c.Y) < d.pole_r_mm + 0.1:
            worst = max(worst, angle)
    expected = p.leaf_tip_overhang_deg(d.window_length_mm, d.window_width_mm, d.window_tilt_deg)
    ok = (n_open == len(pos) == result.segment.features.window_count
          and worst <= d.max_overhang_deg + 1e-6)
    return _flag("segment_leaf_windows",
                 "Okna-liście w segmencie: każde przelotowe (sonda w środku), najbardziej stromy nawis "
                 "ścianek okien ≤ max_overhang_angle_deg (zmierzony na ściankach okien).", ok,
                 {"open": f"{n_open}/{len(pos)}", "max_window_overhang_deg": round(worst, 2),
                  "design_tip_plus_tilt_deg": round(expected, 2)},
                 "leaf windows blocked or overhang too steep")


def _stem_checks(result: PlanterResult, placed: dict[str, Part]) -> list[Check]:
    """REQ-021 / REQ-022: narrow stem in the soil, moss only above the soil surface."""
    d = result.dimensions
    t, st, c = d.thread, d.stem, d.cover
    stem, sieve, seg1 = placed["stem"], placed["sieve"], placed["segment-1"]
    stem_z = next(pl.z_mm for pl in result.placements if pl.name == "stem")
    out: list[Check] = []
    # stem diameter, measured on a 1 mm slice half-way along the narrow part
    z_mid = stem_z + (st.narrow_end_z_mm + st.widen_start_z_mm) / 2
    sl = stem & (Pos(0, 0, z_mid - 0.5) * Cylinder(d.pole_r_mm + 5, 1.0, align=_BOTTOM))
    dia = max(sl.bounding_box().size.X, sl.bounding_box().size.Y) if sl.solids() else 0.0
    out.append(_near("stem_outer_diameter",
                     "Średnica zwężonego trzonu w ziemi (przekrój w połowie zwężenia, obrys X/Y).",
                     p.value("stem_outer_diameter"), dia, p.tolerance("stem_outer_diameter")))
    # segment 1 in the stem socket
    ov = _volume(stem & seg1)
    caught = _volume(stem & (Pos(0, 0, t.pitch_mm / 2) * seg1))
    out.append(_flag("stem_socket_thread_fits",
                     "Segment 1 wkręcony w gniazdo trzonu: brak kolizji, a wyciągnięty bez obrotu o pół "
                     "skoku zahacza gwintem.", ov < _OVERLAP_LIMIT_MM3 and caught > 1.0,
                     {"overlap_mm3": round(ov, 6), "pulled_half_pitch_overlap_mm3": round(caught, 2)},
                     "stem socket thread collides or does not engage"))
    # moss starts on the sieve, at the soil surface, far above the water
    sieve_top = sieve.bounding_box().max.Z
    water = c.cup_z_mm
    seg_bottom = seg1.bounding_box().min.Z
    tol = p.tolerance("soil_surface_below_rim")
    ok = abs(sieve_top - st.soil_z_mm) <= tol + 1e-6 and seg_bottom > sieve_top and sieve_top > water
    out.append(_flag("moss_above_soil",
                     "Mech zaczyna się na sitku na poziomie ziemi (± tolerancja), segment 1 nad sitkiem, "
                     "całość wysoko nad wodą; poniżej sitka tylko trzon z podłożem.", ok,
                     {"sieve_top_z_mm": round(sieve_top, 3), "soil_surface_z_mm": round(st.soil_z_mm, 3),
                      "segment1_bottom_z_mm": round(seg_bottom, 3), "water_level_z_mm": round(water, 2),
                      "moss_above_water_mm": round(sieve_top - water, 1)},
                     "moss would reach below the soil surface"))
    # sieve: passes the socket thread tips, rests on the seat cone, held by the segment
    sieve_d = max(sieve.bounding_box().size.X, sieve.bounding_box().size.Y)
    rest_gap = sieve.distance_to(stem)
    lift = seg_bottom - sieve_top
    ov_s = _volume(sieve & stem) + _volume(sieve & seg1)
    ok = (sieve_d / 2 < t.female_bore_r_mm - p.tolerance("fit_clearance")
          and rest_gap < 0.01 and ov_s < _OVERLAP_LIMIT_MM3
          and 0 < lift <= st.sieve_thickness_mm + p.AXIAL_SLACK_MM + 1e-6)
    out.append(_flag("sieve_fits_and_retained",
                     "Sitko przechodzi przez gwint gniazda trzonu (luz fit_clearance), leży na stożku "
                     "(styk, bez kolizji), a spód segmentu 1 nie pozwala mu się podnieść o więcej niż "
                     "grubość + luz osiowy.", ok,
                     {"sieve_diameter_mm": round(sieve_d, 3),
                      "thread_tip_diameter_mm": round(2 * t.female_bore_r_mm, 3),
                      "rest_gap_mm": round(rest_gap, 4), "overlap_mm3": round(ov_s, 6),
                      "max_lift_mm": round(lift, 3)},
                     "sieve does not fit, does not rest on the seat or is not retained"))
    sv = result.sieve.part
    n_open = _open_holes(sv, list(st.sieve_holes), st.sieve_hole_d_mm, -1.0, st.sieve_thickness_mm + 2)
    over_bore = sum(1 for x, y in st.sieve_holes if math.hypot(x, y) + st.sieve_hole_d_mm / 2 < st.inner_r_mm)
    out.append(_flag("sieve_holes_open",
                     "Każdy otwór sitka przelotowy (sonda); część otworów nad otworem trzonu — "
                     "odpływ wody z mchu do knota i osłonki.",
                     n_open == len(st.sieve_holes) == result.sieve.features.sieve_hole_count and over_bore > 0,
                     {"open": n_open, "declared": len(st.sieve_holes), "over_stem_bore": over_bore},
                     "sieve holes blocked"))
    # REQ-024: the stem wall in the soil is solid — radial probes all round the narrow part
    probes = [(a, stem_z + z) for a in range(0, 360, 15)
              for z in (st.narrow_end_z_mm + 2, (st.narrow_end_z_mm + st.widen_start_z_mm) / 2,
                        st.widen_start_z_mm - 2)]
    hits = sum(1 for a, z in probes
               if not _radial_open(stem, a, z, st.inner_r_mm - 0.5, st.outer_r_mm + 0.5, 1.0))
    ok = hits == len(probes) and result.stem.features.window_count == 0
    out.append(_flag("stem_solid_wall",
                     "Trzon w ziemi bez otworów: radialne sondy co 15° na trzech wysokościach zwężenia "
                     "trafiają w ściankę; zadeklarowane okna = 0.", ok,
                     {"probes_hitting_wall": f"{hits}/{len(probes)}",
                      "declared_windows": result.stem.features.window_count},
                     "the stem wall has openings"))
    return out


def run_checks(result: PlanterResult) -> list[Check]:  # noqa: PLR0915 - flat list of checks
    d = result.dimensions
    t = d.thread
    seg, cover = result.segment.part, result.cover.part
    seg_bb, cover_bb = seg.bounding_box(), cover.bounding_box()
    checks = [
        _near("pole_outer_diameter", "Średnica zewnętrzna segmentu (obrys X/Y).",
              p.value("pole_outer_diameter"), max(seg_bb.size.X, seg_bb.size.Y),
              p.tolerance("pole_outer_diameter")),
        _near("segment_length", "Wysokość segmentu (obrys Z, z przewężeniem).",
              p.value("segment_length"), seg_bb.size.Z, p.tolerance("segment_length")),
        _segment_windows_check(result),
        _near("cover_outline_diameter",
              "Obrys osłonki twist (X/Y) = cover_top_diameter + 2 × twist_rib_height.",
              p.value("cover_top_diameter") + 2 * p.value("twist_rib_height"),
              max(cover_bb.size.X, cover_bb.size.Y), p.tolerance("cover_top_diameter")),
        _near("cover_height", "Wysokość osłonki (obrys Z).",
              p.value("cover_height"), cover_bb.size.Z, p.tolerance("cover_height")),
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

    # --- cover + insert ------------------------------------------------------------
    checks += _twist_checks(result)
    placed = dict(result.assembled())
    core = cover_fit_core(result)                 # interior of the real cover, no twist skin
    cover_pl = next(pl for pl in result.placements if pl.name == "cover")
    placed["cover"] = as_part(Pos(0, 0, cover_pl.z_mm) * Rot(0, 0, cover_pl.angle_deg) * core)
    checks += _cover_insert_checks(result, placed, core)
    checks += _stem_checks(result, placed)

    # --- joints -----------------------------------------------------------------------
    names = [n for n, _ in result.assembled() if n != "sieve"]
    pairs = list(zip(names, names[1:], strict=False)) + [
        ("stem", "sieve"), ("sieve", "segment-1"), ("insert", "sieve"), ("cover", "stem")]
    overlaps = {f"{a}/{b}": round(_volume(placed[a] & placed[b]), 6) for a, b in pairs}
    checks.append(_flag("assembly_no_interference",
                        "Złożenie (osłonka, wkład, trzon, sitko, segmenty, zbiornik, pokrywka): "
                        "sąsiednie części nie przenikają się.",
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
        if name == "insert":
            continue  # the smooth funnel underside is supported: insert_supports_only_under_funnel
        rep = analyse(part)
        reports[name] = {"max_overhang_deg": round(rep.max_overhang_deg, 2),
                         "horizontal_ceilings": list(rep.horizontal_ceilings),
                         "bed_contact_mm2": round(rep.bed_contact_area_mm2, 1)}
        problems += [f"{name}: {m}" for m in rep.problems(
            max_overhang_deg=d.max_overhang_deg, bed_size_mm=d.max_part_size_mm,
            min_bed_contact_mm2=0.0)]
    checks.append(_flag("all_parts_printable_without_supports",
                        "Osłonka, trzon, sitko, segment, zbiornik, pokrywka w orientacji druku: nawisy ≤ limit, "
                        "brak poziomych sufitów (bez podpór).",
                        not problems, reports, "; ".join(problems)))
    checks.append(_insert_supports_check(result, printed["insert"]))
    bad = {n: {"solids": m.solid_count, "valid": m.is_valid}
           for n, m in ((n, measure(part)) for n, part in printed.items())
           if not (m.solid_count == 1 and m.is_valid)}
    checks.append(_flag("parts_single_valid_solid", "Każda część to jedna poprawna bryła.",
                        not bad, bad or "all ok", f"invalid parts: {bad}"))
    return checks


def build_report(result: PlanterResult, exports: dict[str, Any] | None = None,
                 previews: dict[str, Any] | None = None) -> dict[str, Any]:
    checks = run_checks(result)
    counts = {"cover": 1, "insert": 1, "stem": 1, "sieve": 1,
              "segment": result.dimensions.segment_count,
              "reservoir": 1, "lid": 1}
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
