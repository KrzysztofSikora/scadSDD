"""Single source of truth for "Pokrywa akwariowa do wazonu — modułowa, oprawa GU10" — loads specs/aquarium-lid/parameters.yaml.

:func:`derive_dimensions` turns the YAML values into the derived geometry of
the two parts (base on the vase, hood with the GU10 holder on a bayonet) and
refuses (``SpecificationError``) every combination that cannot be built,
printed, fitted to the vase or locked — it never adjusts a value
(spec.md, Reguły). Coordinates: use position, Z = 0 at the glass rim.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from cad_project.parameters import SpecificationError

REPO_ROOT = Path(__file__).resolve().parents[3]
PARAMETERS_YAML_PATH = REPO_ROOT / "specs" / "aquarium-lid" / "parameters.yaml"
SPEC_MD_PATH = REPO_ROOT / "specs" / "aquarium-lid" / "spec.md"

_REQUIRED_PARAMETER_IDS: set[str] = {
    "vase_outer_diameter", "vase_wall_thickness", "plexi_thickness", "flange_width", "base_thickness",
    "collar_depth", "collar_clearance", "collar_wall", "rib_count", "rib_width", "rib_thickness",
    "rib_slot_width", "rib_interference", "vase_radial_tolerance", "rib_contact_flat", "plexi_glue_overlap",
    "plexi_edge_clearance", "top_edge_chamfer", "collar_tip_chamfer", "lug_count", "lug_arc_deg", "lug_radial",
    "lug_flat", "lug_bottom_z", "bayonet_turn_deg", "bayonet_clearance", "hood_wall", "hood_top",
    "skirt_clearance", "skirt_drop", "seat_width", "hood_top_chamfer", "bulb_diameter", "bulb_length",
    "holder_diameter", "holder_height", "holder_hole_spacing", "holder_screw_hole", "holder_boss_diameter",
    "holder_boss_height", "bulb_gap", "bulb_min_clearance", "cable_gland_hole", "cable_gland_radius",
    "vent_count", "vent_width", "vent_length", "tube_diameter", "tube_clearance", "tube_radius",
    "tube_angle_deg", "max_rib_strain", "max_overhang_angle_deg", "max_part_size",
}
#: geometry conventions (not engineering values): margins kept between features
_BUMP_ROOT_MARGIN_MM = 1.0
_MIN_GROOVE_WALL_MM = 1.2
_FEATURE_GAP_MM = 1.0
_SLOT_MARGIN_DEG = 10.0
_LUG_TOP_MARGIN_MM = 0.5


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


def check_engineering_preconditions() -> None:
    derive_dimensions()


@dataclass(frozen=True)
class RibDims:
    count: int
    width_mm: float
    thickness_mm: float
    slot_mm: float
    bump_r_mm: float
    bump_height_mm: float
    contact_flat_mm: float
    lever_mm: float
    deflection_min_mm: float
    deflection_max_mm: float
    strain: float


@dataclass(frozen=True)
class BaseDims:
    R_mm: float                   # = vase outer radius
    vase_inner_r_mm: float
    opening_r_mm: float
    thickness_mm: float           # ring above the rim, Z 0 … thickness
    collar_outer_r_mm: float
    collar_inner_r_mm: float
    collar_depth_mm: float        # collar Z −depth … 0
    top_chamfer_mm: float
    tip_chamfer_mm: float
    plexi_thickness_mm: float
    plexi_min_d_mm: float
    plexi_max_d_mm: float
    plexi_recommended_d_mm: float
    rib: RibDims


@dataclass(frozen=True)
class BayonetDims:
    count: int
    angles_deg: tuple[float, ...]     # lug centres on the base (= locked hood frame)
    arc_deg: float
    radial_mm: float
    flat_mm: float
    bottom_z_mm: float
    top_z_mm: float
    turn_deg: float
    clearance_mm: float
    groove_r_mm: float                # outer radius of the hood groove
    axial_play_mm: float              # lift before the 45° faces touch = c·√2


@dataclass(frozen=True)
class HoodDims:
    skirt_inner_r_mm: float
    outer_r_mm: float
    wall_mm: float
    top_mm: float
    bottom_z_mm: float                # skirt rim (below the glass rim)
    seat_z_mm: float                  # = base top
    seat_inner_r_mm: float
    interior_top_z_mm: float
    top_z_mm: float
    top_chamfer_mm: float
    bulb_r_mm: float
    bulb_face_z_mm: float
    bulb_top_z_mm: float
    holder_r_mm: float
    holder_bottom_z_mm: float
    holder_top_z_mm: float
    holder_hole_spacing_mm: float
    holder_screw_hole_mm: float
    boss_r_mm: float
    gland_r_mm: float                 # hole radius
    gland_pos_mm: float               # distance from the axis
    vent_count: int
    vent_width_mm: float
    vent_length_mm: float
    vent_low_z_mm: float              # centre of the lower row
    vent_high_z_mm: float             # centre of the upper row
    bulb_min_clearance_mm: float


@dataclass(frozen=True)
class TubeDims:
    hole_r_mm: float                  # tube radius + clearance
    base_pos_mm: float                # base hole axis from the lid axis
    angle_deg: float
    hood_z_mm: float                  # axis of the radial hole in the hood


@dataclass(frozen=True)
class Dimensions:
    base: BaseDims
    bayonet: BayonetDims
    hood: HoodDims
    tube: TubeDims
    max_overhang_deg: float
    max_part_size_mm: float


def derive_dimensions(**overrides: float) -> Dimensions:
    """Derived geometry; ``overrides`` (parameter id → value) exist to test the refusal rules."""
    unknown = set(overrides) - set(PARAMETERS)
    if unknown:
        raise SpecificationError(f"Unknown parameter id(s) {sorted(unknown)}.")

    def value(pid: str) -> float:
        return float(overrides.get(pid, PARAMETERS[pid]["value"]))

    # --- base ----------------------------------------------------------------
    R = value("vase_outer_diameter") / 2
    r_in = R - value("vase_wall_thickness")
    r_open = R - value("flange_width")
    Tb = value("base_thickness")
    r_co = r_in - value("collar_clearance")
    r_ci = r_co - value("collar_wall")
    depth = value("collar_depth")
    plexi_t = value("plexi_thickness")
    if r_open >= r_ci:
        raise SpecificationError(
            f"Flange too narrow: flange_width {value('flange_width')} mm must exceed vase wall + collar_clearance "
            f"+ collar_wall = {R - r_ci:.2f} mm.")
    if depth < plexi_t:
        raise SpecificationError(f"Collar too shallow for the plexi: collar_depth {depth} < plexi_thickness {plexi_t}.")
    d_min = 2 * (r_open + value("plexi_glue_overlap"))
    d_max = 2 * (r_ci - value("plexi_edge_clearance"))
    if d_max < d_min:
        raise SpecificationError(f"No room for the plexi: largest disc Ø{d_max:.1f} < smallest glued disc Ø{d_min:.1f}.")
    n = int(value("rib_count"))
    w, t, slot = value("rib_width"), value("rib_thickness"), value("rib_slot_width")
    if t >= value("collar_wall") or n * (w + 2 * slot) >= 2 * math.pi * r_ci or n < 3:
        raise SpecificationError("Ribs do not fit: need 3 ≤ rib_count, rib_thickness < collar_wall and the ribs "
                                 "+ slots shorter than the collar circumference.")
    interf, vtol = value("rib_interference"), value("vase_radial_tolerance")
    if interf <= vtol:
        raise SpecificationError(f"Ribs lose grip: rib_interference {interf} must exceed vase_radial_tolerance {vtol}.")
    bump_r = r_in + interf
    bump_h = bump_r - r_co
    flat = value("rib_contact_flat")
    if 2 * bump_h + flat > depth - _BUMP_ROOT_MARGIN_MM:
        raise SpecificationError(f"Rib bump does not fit: {2 * bump_h + flat:.2f} mm > collar_depth − "
                                 f"{_BUMP_ROOT_MARGIN_MM} mm.")
    lever = depth - bump_h - flat / 2
    strain = 1.5 * t * (interf + vtol) / lever ** 2
    if strain > value("max_rib_strain"):
        raise SpecificationError(f"Rib strain {100 * strain:.2f} % > max_rib_strain {100 * value('max_rib_strain'):.1f} %.")
    rib = RibDims(n, w, t, slot, bump_r, bump_h, flat, lever, interf - vtol, interf + vtol, strain)
    base = BaseDims(R, r_in, r_open, Tb, r_co, r_ci, depth, value("top_edge_chamfer"), value("collar_tip_chamfer"),
                    plexi_t, d_min, d_max, math.floor(d_max) - 1.0, rib)
    # --- bayonet ---------------------------------------------------------------
    nl = int(value("lug_count"))
    arc, turn = value("lug_arc_deg"), value("bayonet_turn_deg")
    lr, lf, lz, c = value("lug_radial"), value("lug_flat"), value("lug_bottom_z"), value("bayonet_clearance")
    lug_top = lz + 2 * lr + lf
    if lz <= 0 or lug_top > Tb - _LUG_TOP_MARGIN_MM:
        raise SpecificationError(
            f"Bayonet lug does not fit in the base: lug Z {lz:.2f} … {lug_top:.2f} mm must lie inside 0 … "
            f"base_thickness − {_LUG_TOP_MARGIN_MM} = {Tb - _LUG_TOP_MARGIN_MM:.2f} mm.")
    if nl < 2 or nl * (arc + turn + 2 * math.degrees(c / R)) + nl * _SLOT_MARGIN_DEG > 360:
        raise SpecificationError(
            f"Bayonet slots overlap: {nl} × (lug_arc {arc}° + turn {turn}° + margin) > 360°.")
    r_skirt = R + value("skirt_clearance")
    groove_r = R + lr + c
    hood_wall = value("hood_wall")
    if r_skirt + hood_wall - groove_r < _MIN_GROOVE_WALL_MM:
        raise SpecificationError(
            f"Hood wall too thin for the bayonet groove: {r_skirt + hood_wall - groove_r:.2f} mm left "
            f"< {_MIN_GROOVE_WALL_MM} mm.")
    bayonet = BayonetDims(nl, tuple(360.0 * k / nl for k in range(nl)), arc, lr, lf, lz, lug_top, turn, c,
                          groove_r, c * math.sqrt(2))
    # --- hood --------------------------------------------------------------------
    seat_w = value("seat_width")
    bulb_r = value("bulb_diameter") / 2
    face_z = Tb + value("bulb_gap")
    bulb_top = face_z + value("bulb_length")
    holder_top = bulb_top + value("holder_height")
    interior_top = holder_top + value("holder_boss_height")
    top_z = interior_top + value("hood_top")
    clr = value("bulb_min_clearance")
    if bulb_r + clr > r_skirt - seat_w or face_z < clr:
        raise SpecificationError(
            f"Bulb too close to plastic: needs {clr} mm to the hood wall and to the plexi "
            f"(bulb face {face_z:.1f} mm above it).")
    if value("holder_diameter") > value("bulb_diameter"):
        raise SpecificationError("GU10 holder wider than the bulb envelope — check the purchased holder.")
    hs, bd = value("holder_hole_spacing"), value("holder_boss_diameter")
    if hs < bd or value("holder_screw_hole") >= bd - 2 * 1.2:
        raise SpecificationError("Holder bosses do not fit: hole spacing < boss diameter or boss wall < 1.2 mm.")
    gland_r, gland_pos = value("cable_gland_hole") / 2, value("cable_gland_radius")
    if gland_pos - gland_r < hs / 2 + bd / 2 + _FEATURE_GAP_MM or gland_pos + gland_r > r_skirt - seat_w:
        raise SpecificationError("Cable gland hole does not fit between the holder bosses and the hood wall.")
    # --- tube ----------------------------------------------------------------------
    tube_r = value("tube_diameter") / 2 + value("tube_clearance")
    tube_pos = value("tube_radius")
    tube_z = Tb + seat_w + _FEATURE_GAP_MM / 2 + tube_r
    if tube_pos + tube_r > r_ci - _FEATURE_GAP_MM / 2 or tube_pos - tube_r < 0:
        raise SpecificationError(f"Tube hole does not fit in the base: outer edge {tube_pos + tube_r:.2f} mm must stay "
                                 f"inside the collar ({r_ci:.2f} mm − margin).")
    # --- vents ---------------------------------------------------------------------
    vl = value("vent_length")
    v_low = tube_z + tube_r + _FEATURE_GAP_MM + vl / 2 + value("vent_width") / 2
    v_high = interior_top - _FEATURE_GAP_MM - vl / 2 - value("vent_width") / 2
    nv = int(value("vent_count"))
    if v_high - v_low < vl + value("vent_width") or nv * value("vent_width") * 2 > 2 * math.pi * r_skirt:
        raise SpecificationError("Vents do not fit: rows overlap or slots too dense for the hood wall.")
    hood = HoodDims(r_skirt, r_skirt + hood_wall, hood_wall, value("hood_top"), -value("skirt_drop"), Tb,
                    r_skirt - seat_w, interior_top, top_z, value("hood_top_chamfer"), bulb_r, face_z, bulb_top,
                    value("holder_diameter") / 2, bulb_top, holder_top, hs, value("holder_screw_hole"), bd / 2,
                    gland_r, gland_pos, nv, value("vent_width"), vl, v_low, v_high, clr)
    if 2 * hood.outer_r_mm > value("max_part_size") or top_z - hood.bottom_z_mm > value("max_part_size"):
        raise SpecificationError(f"Hood larger than max_part_size {value('max_part_size')} mm.")
    tube = TubeDims(tube_r, tube_pos, value("tube_angle_deg"), tube_z)
    return Dimensions(base, bayonet, hood, tube, value("max_overhang_angle_deg"), value("max_part_size"))


__all__ = ["MODEL_ID", "PARAMETERS", "SPEC_VERSION", "BaseDims", "BayonetDims", "Dimensions", "HoodDims", "RibDims",
           "TubeDims", "check_engineering_preconditions", "derive_dimensions", "tolerance", "value"]
