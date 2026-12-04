"""Single source of truth for "Doniczka z tyczką mchową" — loads specs/moss-pole-planter/parameters.yaml.

:func:`derive_dimensions` turns the YAML values into the derived geometry
and refuses (``SpecificationError``) every combination that cannot be built
or printed — it never adjusts a value.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from cad_project.parameters import SpecificationError

REPO_ROOT = Path(__file__).resolve().parents[3]
PARAMETERS_YAML_PATH = REPO_ROOT / "specs" / "moss-pole-planter" / "parameters.yaml"
SPEC_MD_PATH = REPO_ROOT / "specs" / "moss-pole-planter" / "spec.md"

_REQUIRED_PARAMETER_IDS: set[str] = {
    "pole_outer_diameter", "segment_length", "cover_top_diameter", "cover_height", "max_part_size",
    "pole_wall", "thread_pitch", "thread_depth", "thread_flank_angle_deg", "thread_apex_width",
    "thread_clearance", "thread_engagement", "window_size", "windows_per_row", "window_row_pitch",
    "window_margin", "reservoir_length", "drip_hole_diameter", "drip_hole_count",
    "vent_hole_diameter", "lid_thickness", "cover_bottom_diameter", "cover_wall", "cover_floor",
    "fit_clearance", "insert_wall", "insert_rim_height", "socket_wall", "wick_column_floor_gap",
    "wick_column_height", "wick_bottom_thickness", "wick_bottom_slot_width",
    "wick_bottom_slot_pitch", "wick_slot_width", "wick_slot_height", "wick_slot_count",
    "funnel_soil_slope_deg", "funnel_pleat_count", "floor_slot_count", "floor_slot_width",
    "floor_slot_length", "floor_slot_inner_offset", "grip_notch_width", "grip_notch_depth",
    "segment_count", "max_overhang_angle_deg",
}

#: Geometric conventions of the joint (not engineering values): 45° shoulders
#: between the spigot and the tube, 1 mm lead-in, 1 mm axial slack below the
#: spigot, drip holes on r = 5 mm.
SHOULDER_DEG = 45.0
LEAD_IN_MM = 1.0
AXIAL_SLACK_MM = 1.0
DRIP_RING_RADIUS_MM = 5.0


def load_parameters_yaml(path: Path = PARAMETERS_YAML_PATH) -> dict[str, Any]:
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    ids = {p["id"] for p in doc.get("parameters") or []}
    missing = _REQUIRED_PARAMETER_IDS - ids
    if missing:
        raise SpecificationError(
            f"{path}: missing required parameter id(s) {sorted(missing)}. "
            "Refusing to guess values for missing engineering parameters."
        )
    return doc


_DOCUMENT = load_parameters_yaml()
MODEL_ID: str = _DOCUMENT["project"]["model_id"]
SPEC_VERSION: str = _DOCUMENT["project"]["spec_version"]
PARAMETERS: dict[str, dict[str, Any]] = {p["id"]: p for p in _DOCUMENT["parameters"]}


def value(pid: str) -> float:
    return float(PARAMETERS[pid]["value"])


def tolerance(pid: str) -> float:
    return float(PARAMETERS[pid].get("tolerance", 0.0))


@dataclass(frozen=True)
class ThreadDims:
    pitch_mm: float
    depth_mm: float
    apex_width_mm: float
    root_width_mm: float
    clearance_mm: float
    flank_angle_deg: float
    male_apex_r_mm: float      # outer tip of the external thread
    male_root_r_mm: float      # spigot surface
    female_bore_r_mm: float    # tips of the internal thread (= male root + clearance)
    female_root_r_mm: float    # bottom of the internal groove (= male apex + clearance)
    engagement_mm: float       # spigot (external thread) length
    female_length_mm: float    # internal thread zone length
    insertion_mm: float        # how deep a spigot enters a socket (to the shoulder stop)

    @property
    def normal_clearance_mm(self) -> float:
        """Gap perpendicular to the flanks for the radial offset ``clearance``."""
        return self.clearance_mm * math.sin(math.radians(self.flank_angle_deg))


@dataclass(frozen=True)
class CoverInsertDims:
    """Cover + hanging insert (assembly coordinates, Z = 0 under the cover)."""
    top_r_mm: float              # cover outside at the rim
    bottom_r_mm: float           # cover outside at the bed
    height_mm: float             # cover height (seat at the top)
    wall_mm: float
    floor_mm: float
    clearance_mm: float
    insert_wall_mm: float
    rim_height_mm: float
    seat_r_mm: float             # where the 45° seat meets the rim (= insert collar radius)
    seat_start_z_mm: float       # insert outer wall turns into the 45° seat cone
    column_r_mm: float           # wick column = pole socket, outer radius
    column_bottom_z_mm: float
    valley_z_mm: float           # pleat valleys at the column = nominal water level
    socket_top_z_mm: float       # = soil-side funnel surface at the column
    soil_slope_deg: float
    valley_slope_deg: float
    pleat_count: int
    pleat_k_per_mm: float        # ridge rise above the valley per mm of radius
    bottom_thickness_mm: float
    bottom_slot_width_mm: float
    bottom_slot_pitch_mm: float
    wick_slot_width_mm: float
    wick_slot_height_mm: float
    wick_slot_count: int
    floor_slot_count: int
    floor_slot_width_mm: float
    floor_slot_length_mm: float
    floor_slot_inner_offset_mm: float
    grip_notch_width_mm: float
    grip_notch_depth_mm: float

    @property
    def lean(self) -> float:
        return (self.top_r_mm - self.bottom_r_mm) / self.height_mm

    def cover_inner_r(self, z: float) -> float:
        return self.bottom_r_mm - self.wall_mm + self.lean * z

    def insert_outer_r(self, z: float) -> float:
        return self.cover_inner_r(z) - self.clearance_mm

    def insert_inner_r(self, z: float) -> float:
        return self.insert_outer_r(z) - self.insert_wall_mm


@dataclass(frozen=True)
class Dimensions:
    pole_r_mm: float
    pole_inner_r_mm: float
    wall_mm: float
    spigot_bore_r_mm: float
    shoulder_mm: float
    segment_length_mm: float
    reservoir_length_mm: float
    thread: ThreadDims
    window_size_mm: float
    windows_per_row: int
    window_row_pitch_mm: float
    window_z_range_mm: tuple[float, float]   # window centres, segment-local
    window_rows: int
    drip_hole_d_mm: float
    drip_hole_count: int
    vent_hole_d_mm: float
    lid_thickness_mm: float
    funnel_apex_z_mm: float                  # reservoir-local, lower surface of the funnel apex
    cover: CoverInsertDims
    segment_count: int
    max_part_size_mm: float
    max_overhang_deg: float


def _thread() -> ThreadDims:
    P, d, a = value("thread_pitch"), value("thread_depth"), value("thread_apex_width")
    ang, c, E = value("thread_flank_angle_deg"), value("thread_clearance"), value("thread_engagement")
    # flank rises tan(ang)·d axially over the radial depth d (ang from horizontal)
    root_w = a + 2 * d * math.tan(math.radians(ang))
    if not 0 < ang < 90:
        raise SpecificationError(f"thread_flank_angle_deg {ang} must be in (0, 90).")
    if root_w >= P:
        raise SpecificationError(
            f"Thread tooth at root ({root_w:.2f} mm) does not fit in the pitch {P} mm."
        )
    if 90 - ang > value("max_overhang_angle_deg"):
        raise SpecificationError(
            f"Thread flank overhang {90 - ang:.1f}° exceeds max_overhang_angle_deg."
        )
    R = value("pole_outer_diameter") / 2
    female_root = R - value("pole_wall")             # groove bottom = tube bore
    male_apex = female_root - c
    male_root = male_apex - d
    female_bore = male_root + c
    if male_root - value("pole_wall") <= 0:
        raise SpecificationError("Thread too deep for the pole diameter.")
    # the 45° outer shoulder touches the socket rim where it crosses female_bore
    insertion = E + (female_bore - male_root)
    female_len = insertion + AXIAL_SLACK_MM
    return ThreadDims(P, d, a, root_w, c, ang, male_apex, male_root, female_bore, female_root,
                      E, female_len, insertion)


def _facet_angle_deg(n: int, valley_slope: float, k: float) -> float:
    """Inclination from horizontal of one planar pleat facet (triangle through
    the apex on the axis: valley ray at angle 0, ridge ray at π/n rising k·r
    more) — independent of the radius (as planter v4)."""
    phi = math.pi / n
    vx, vy, vz = 1.0, 0.0, valley_slope
    rx, ry, rz = math.cos(phi), math.sin(phi), valley_slope + k
    nx, ny, nz = vy * rz - vz * ry, vz * rx - vx * rz, vx * ry - vy * rx
    return math.degrees(math.acos(abs(nz) / math.sqrt(nx * nx + ny * ny + nz * nz)))


def pleat_valley_slope(n: int, ridge_slope_deg: float, facet_deg: float) -> float:
    """Valley slope (tan) such that facets between the valleys and ridges rising
    at ``ridge_slope_deg`` are inclined exactly ``facet_deg`` — bisection."""
    ridge = math.tan(math.radians(ridge_slope_deg))
    if _facet_angle_deg(n, ridge, 0.0) >= facet_deg:
        return ridge
    lo, hi = -1.0, ridge  # lower valleys = steeper facets
    for _ in range(80):
        mid = (lo + hi) / 2
        if _facet_angle_deg(n, mid, ridge - mid) < facet_deg:
            hi = mid
        else:
            lo = mid
    return lo


def _cover_insert(t: ThreadDims) -> CoverInsertDims:
    top_r, bot_r = value("cover_top_diameter") / 2, value("cover_bottom_diameter") / 2
    H, wc, fc = value("cover_height"), value("cover_wall"), value("cover_floor")
    clr, wi, rim = value("fit_clearance"), value("insert_wall"), value("insert_rim_height")
    max_ovh = value("max_overhang_angle_deg")
    if bot_r > top_r:
        raise SpecificationError("cover_bottom_diameter > cover_top_diameter: walls would overhang.")
    lean = (top_r - bot_r) / H
    if math.degrees(math.atan(lean)) > max_ovh:
        raise SpecificationError("Cover wall leans more than the allowed overhang.")
    seat_r = top_r - wc + wc / 2
    seat_start = H - (wc / 2 + clr) / (1 - lean)
    col_r = t.female_root_r_mm + value("socket_wall")
    z_cb = fc + value("wick_column_floor_gap")
    valley_z = z_cb + value("wick_column_height")
    soil_deg = value("funnel_soil_slope_deg")
    n = int(value("funnel_pleat_count"))
    if not 0 < soil_deg < max_ovh:
        raise SpecificationError(f"funnel_soil_slope_deg {soil_deg} must be in (0, {max_ovh}).")
    valley = pleat_valley_slope(n, soil_deg, 90 - max_ovh)
    if valley <= 0:
        raise SpecificationError(
            f"{n} pleats cannot give {90 - max_ovh}° facets under a {soil_deg}° funnel: "
            "the valleys would not fall towards the column (more pleats needed)."
        )
    k = math.tan(math.radians(soil_deg)) - valley
    # soil-side cone parallel to the ridges, normal thickness insert_wall above them
    socket_top = valley_z + k * col_r + wi / math.cos(math.radians(soil_deg))
    thread_bottom = socket_top - t.female_length_mm - (t.female_root_r_mm - t.female_bore_r_mm)
    slot_top = z_cb + value("wick_bottom_thickness") + 1.0 + value("wick_slot_height")
    if slot_top > min(thread_bottom, valley_z) - 1.0:
        raise SpecificationError("Wick slots do not fit below the socket thread / water level.")
    r_ii_low = bot_r - wc + lean * valley_z - clr - wi
    if col_r + value("floor_slot_inner_offset") + value("floor_slot_length") > r_ii_low - wi:
        raise SpecificationError("Funnel slots reach the insert wall.")
    if value("grip_notch_depth") >= rim:
        raise SpecificationError("grip_notch_depth must be < insert_rim_height.")
    funnel_top_at_wall = socket_top + math.tan(math.radians(soil_deg)) * (r_ii_low - col_r)
    if seat_start < funnel_top_at_wall + 40.0:
        raise SpecificationError("Cover too low: less than 40 mm of soil above the funnel at the wall.")
    return CoverInsertDims(
        top_r_mm=top_r, bottom_r_mm=bot_r, height_mm=H, wall_mm=wc, floor_mm=fc,
        clearance_mm=clr, insert_wall_mm=wi, rim_height_mm=rim, seat_r_mm=seat_r,
        seat_start_z_mm=seat_start, column_r_mm=col_r, column_bottom_z_mm=z_cb,
        valley_z_mm=valley_z, socket_top_z_mm=socket_top, soil_slope_deg=soil_deg,
        valley_slope_deg=math.degrees(math.atan(valley)), pleat_count=n, pleat_k_per_mm=k,
        bottom_thickness_mm=value("wick_bottom_thickness"),
        bottom_slot_width_mm=value("wick_bottom_slot_width"),
        bottom_slot_pitch_mm=value("wick_bottom_slot_pitch"),
        wick_slot_width_mm=value("wick_slot_width"), wick_slot_height_mm=value("wick_slot_height"),
        wick_slot_count=int(value("wick_slot_count")),
        floor_slot_count=int(value("floor_slot_count")),
        floor_slot_width_mm=value("floor_slot_width"),
        floor_slot_length_mm=value("floor_slot_length"),
        floor_slot_inner_offset_mm=value("floor_slot_inner_offset"),
        grip_notch_width_mm=value("grip_notch_width"), grip_notch_depth_mm=value("grip_notch_depth"),
    )


def derive_dimensions() -> Dimensions:
    t = _thread()
    R = value("pole_outer_diameter") / 2
    w = value("pole_wall")
    Ri = R - w
    bore = t.male_root_r_mm - w
    if bore <= 0:
        raise SpecificationError("Spigot bore would be closed: pole too thin for the thread.")
    shoulder = R - t.male_root_r_mm
    L = value("segment_length")
    # window band between the lower shoulder and the internal-thread zone
    female_start = L - t.female_length_mm - (Ri - t.female_bore_r_mm)  # incl. 45° inner ramp
    s, m = value("window_size"), value("window_margin")
    z_lo = t.engagement_mm + shoulder + m + s / 2
    z_hi = female_start - m - s / 2
    pitch = value("window_row_pitch")
    if z_hi < z_lo:
        raise SpecificationError("Segment too short for even one row of windows.")
    rows = int(math.floor((z_hi - z_lo) / pitch)) + 1
    n = int(value("windows_per_row"))
    web = 2 * math.pi * R / n - s
    if web < 2 * w:
        raise SpecificationError(
            f"Web between windows {web:.1f} mm < 2 × wall: too many/too large windows."
        )
    if 2 * pitch < s + 2 * w:
        raise SpecificationError("Window rows too dense: vertical web below 2 × wall.")
    res_L = value("reservoir_length")
    funnel_apex = t.engagement_mm + shoulder
    funnel_top = funnel_apex + w * math.sqrt(2) + Ri
    if funnel_top + 20 > res_L - t.female_length_mm:
        raise SpecificationError("Reservoir too short for the funnel floor and the lid thread.")
    cover = _cover_insert(t)
    size = value("max_part_size")
    insert_h = cover.height_mm + cover.rim_height_mm - cover.column_bottom_z_mm
    for name, dim in (("cover", max(2 * cover.top_r_mm, cover.height_mm)),
                      ("insert", max(2 * cover.seat_r_mm, insert_h)),
                      ("segment", L), ("reservoir", res_L)):
        if dim > size:
            raise SpecificationError(f"{name} ({dim:.1f} mm) exceeds max_part_size {size} mm.")
    return Dimensions(
        pole_r_mm=R, pole_inner_r_mm=Ri, wall_mm=w, spigot_bore_r_mm=bore, shoulder_mm=shoulder,
        segment_length_mm=L, reservoir_length_mm=res_L, thread=t,
        window_size_mm=s, windows_per_row=n, window_row_pitch_mm=pitch,
        window_z_range_mm=(z_lo, z_lo + (rows - 1) * pitch), window_rows=rows,
        drip_hole_d_mm=value("drip_hole_diameter"), drip_hole_count=int(value("drip_hole_count")),
        vent_hole_d_mm=value("vent_hole_diameter"), lid_thickness_mm=value("lid_thickness"),
        funnel_apex_z_mm=funnel_apex,
        cover=cover, segment_count=int(value("segment_count")),
        max_part_size_mm=size, max_overhang_deg=value("max_overhang_angle_deg"),
    )


def check_engineering_preconditions() -> None:
    derive_dimensions()
