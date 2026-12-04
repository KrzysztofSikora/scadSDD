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
    "pole_outer_diameter", "segment_length", "pot_top_diameter", "pot_height", "max_part_size",
    "pole_wall", "thread_pitch", "thread_depth", "thread_flank_angle_deg", "thread_apex_width",
    "thread_clearance", "thread_engagement", "window_size", "windows_per_row", "window_row_pitch",
    "window_margin", "reservoir_length", "drip_hole_diameter", "drip_hole_count",
    "vent_hole_diameter", "lid_thickness", "pot_bottom_diameter", "pot_wall", "pot_floor",
    "drain_hole_diameter", "drain_hole_count", "drain_hole_radius", "socket_wall",
    "saucer_outer_diameter", "saucer_rim_height", "saucer_wall", "saucer_rib_height",
    "saucer_rib_count", "segment_count", "max_overhang_angle_deg",
}

#: Geometric conventions of the joint (not engineering values): 45° shoulders
#: between the spigot and the tube, 1 mm lead-in, 1 mm axial slack below the
#: spigot, drip holes on r = 5 mm, rib width 3 mm.
SHOULDER_DEG = 45.0
LEAD_IN_MM = 1.0
AXIAL_SLACK_MM = 1.0
DRIP_RING_RADIUS_MM = 5.0
RIB_WIDTH_MM = 3.0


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
    pot_top_r_mm: float
    pot_bottom_r_mm: float
    pot_height_mm: float
    pot_wall_mm: float
    pot_floor_mm: float
    drain_hole_d_mm: float
    drain_hole_count: int
    drain_hole_r_mm: float
    socket_outer_r_mm: float
    socket_height_mm: float                  # above the pot floor
    saucer_r_mm: float
    saucer_rim_height_mm: float
    saucer_wall_mm: float
    saucer_rib_height_mm: float
    saucer_rib_count: int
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
    pot_top_r, pot_bot_r = value("pot_top_diameter") / 2, value("pot_bottom_diameter") / 2
    H = value("pot_height")
    if pot_bot_r > pot_top_r:
        raise SpecificationError("pot_bottom_diameter > pot_top_diameter: walls would overhang.")
    if math.degrees(math.atan2(pot_top_r - pot_bot_r, H)) > value("max_overhang_angle_deg"):
        raise SpecificationError("Pot wall leans more than the allowed overhang.")
    socket_outer = t.female_root_r_mm + value("socket_wall")
    dh_r, dh_d = value("drain_hole_radius"), value("drain_hole_diameter")
    if dh_r - dh_d / 2 < socket_outer + 2:
        raise SpecificationError("Drain holes overlap the pole socket.")
    if dh_r + dh_d / 2 > pot_bot_r - value("pot_wall") - 2:
        raise SpecificationError("Drain holes reach the pot wall.")
    saucer_r = value("saucer_outer_diameter") / 2
    if saucer_r - value("saucer_wall") < pot_bot_r + 2:
        raise SpecificationError("Saucer is not wider than the pot bottom.")
    size = value("max_part_size")
    for name, dim in (("pot", max(2 * pot_top_r, H)), ("saucer", 2 * saucer_r),
                      ("segment", L), ("reservoir", res_L)):
        if dim > size:
            raise SpecificationError(f"{name} ({dim} mm) exceeds max_part_size {size} mm.")
    return Dimensions(
        pole_r_mm=R, pole_inner_r_mm=Ri, wall_mm=w, spigot_bore_r_mm=bore, shoulder_mm=shoulder,
        segment_length_mm=L, reservoir_length_mm=res_L, thread=t,
        window_size_mm=s, windows_per_row=n, window_row_pitch_mm=pitch,
        window_z_range_mm=(z_lo, z_lo + (rows - 1) * pitch), window_rows=rows,
        drip_hole_d_mm=value("drip_hole_diameter"), drip_hole_count=int(value("drip_hole_count")),
        vent_hole_d_mm=value("vent_hole_diameter"), lid_thickness_mm=value("lid_thickness"),
        funnel_apex_z_mm=funnel_apex,
        pot_top_r_mm=pot_top_r, pot_bottom_r_mm=pot_bot_r, pot_height_mm=H,
        pot_wall_mm=value("pot_wall"), pot_floor_mm=value("pot_floor"),
        drain_hole_d_mm=dh_d, drain_hole_count=int(value("drain_hole_count")), drain_hole_r_mm=dh_r,
        socket_outer_r_mm=socket_outer, socket_height_mm=t.female_length_mm + LEAD_IN_MM,
        saucer_r_mm=saucer_r, saucer_rim_height_mm=value("saucer_rim_height"),
        saucer_wall_mm=value("saucer_wall"), saucer_rib_height_mm=value("saucer_rib_height"),
        saucer_rib_count=int(value("saucer_rib_count")), segment_count=int(value("segment_count")),
        max_part_size_mm=size, max_overhang_deg=value("max_overhang_angle_deg"),
    )


def check_engineering_preconditions() -> None:
    derive_dimensions()
