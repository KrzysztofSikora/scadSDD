"""Single source of truth for "Mini filtr powietrzny do wazonu — kolumna przyścienna" — loads specs/vase-filter/parameters.yaml.

:func:`derive_dimensions` turns the YAML values into the derived geometry and
refuses (``SpecificationError``) every combination that cannot be built,
printed or fitted into the vase — it never adjusts a value (spec.md, Reguły).

Coordinates (in use): Z = 0 on the inner glass bottom, origin on the vase
axis, the column on +X. The column profile is a lens: the back is an arc
concentric with the glass, the front a convex arc.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from cad_project.parameters import SpecificationError

REPO_ROOT = Path(__file__).resolve().parents[3]
PARAMETERS_YAML_PATH = REPO_ROOT / "specs" / "vase-filter" / "parameters.yaml"
SPEC_MD_PATH = REPO_ROOT / "specs" / "vase-filter" / "spec.md"

_REQUIRED_PARAMETER_IDS: set[str] = {
    "vase_outer_diameter", "vase_wall_thickness", "vase_radial_tolerance", "lid_collar_depth",
    "vase_height", "water_level", "substrate_depth", "top_clearance",
    "airline_diameter", "airline_clearance",
    "back_gap", "body_width", "body_depth", "corner_radius", "wall_thickness", "seat_flat",
    "riser_bore", "riser_wall", "riser_joint_gap", "min_riser_flow_area",
    "foot_height", "floor_thickness", "module_height", "module_count", "head_height", "cap_thickness",
    "top_chamfer",
    "slot_width", "slot_pitch", "slot_margin", "slot_field_half_angle_deg",
    "intake_count", "intake_width", "intake_height", "outlet_width", "outlet_height",
    "max_footprint_share", "max_overhang_angle_deg", "max_part_size", "min_bed_contact",
}
#: margin of the slot field from the riser bridge (each side) — geometry convention, not an engineering value
_SLOT_RISER_MARGIN_MM = 1.5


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
class ProfileDims:
    """Lens profile of the column (plan view, vase coordinates)."""
    back_r_mm: float              # back arc radius (concentric with the glass)
    front_x_mm: float             # innermost point of the front arc
    front_centre_x_mm: float      # centre of the front arc (on +X)
    front_r_mm: float
    width_mm: float
    depth_mm: float
    corner_r_mm: float
    wall_mm: float
    seat_flat_mm: float
    bevel_mm: float               # wall − seat_flat = height of the 45° seat bevel


@dataclass(frozen=True)
class RiserDims:
    centre_x_mm: float            # riser axis (touches the inner front wall)
    bore_r_mm: float
    outer_r_mm: float
    joint_gap_mm: float
    airline_d_mm: float
    airline_hole_d_mm: float
    flow_area_mm2: float          # bore − airline


@dataclass(frozen=True)
class StackDims:
    foot_mm: float
    floor_mm: float
    module_mm: float
    module_count: int
    head_mm: float
    cap_mm: float
    top_chamfer_mm: float
    seat_z_mm: tuple[float, ...]  # seat planes: foot/module…, last module/head
    top_z_mm: float
    outlet_z_mm: tuple[float, float]       # window bottom/top tip (vase Z)
    water_range_mm: tuple[float, float]    # vertical part of the outlet window
    intake_top_z_mm: float


@dataclass(frozen=True)
class SlotDims:
    width_mm: float
    pitch_mm: float
    margin_mm: float
    angles_deg: tuple[float, ...]          # around the front-arc centre, 180° = facing the vase axis
    per_module: int


@dataclass(frozen=True)
class Dimensions:
    vase_inner_r_mm: float
    vase_radial_tol_mm: float
    vase_height_mm: float
    lid_collar_mm: float
    top_clearance_mm: float
    water_level_mm: float
    substrate_mm: float
    profile: ProfileDims
    riser: RiserDims
    stack: StackDims
    slots: SlotDims
    intake_count: int
    intake_width_mm: float
    intake_height_mm: float
    outlet_width_mm: float
    outlet_height_mm: float
    footprint_share: float
    footprint_area_mm2: float
    max_overhang_deg: float
    max_part_size_mm: float
    min_bed_contact_mm2: float


def derive_dimensions(**overrides: float) -> Dimensions:
    """Derived geometry; ``overrides`` (parameter id → value) exist to test the refusal rules."""
    unknown = set(overrides) - set(PARAMETERS)
    if unknown:
        raise SpecificationError(f"Unknown parameter id(s) {sorted(unknown)}.")

    def value(pid: str) -> float:
        return float(overrides.get(pid, PARAMETERS[pid]["value"]))

    r_in = value("vase_outer_diameter") / 2 - value("vase_wall_thickness")
    tol = value("vase_radial_tolerance")
    gap = value("back_gap")
    if gap <= tol:
        raise SpecificationError(
            f"Column touches the glass: back_gap {gap} must exceed vase_radial_tolerance {tol}.")
    Rb = r_in - gap
    W, D, rc = value("body_width"), value("body_depth"), value("corner_radius")
    t, flat = value("wall_thickness"), value("seat_flat")
    if not 0 < flat < t:
        raise SpecificationError(f"Seat does not fit: need 0 < seat_flat {flat} < wall_thickness {t}.")
    if rc <= t:
        raise SpecificationError(f"Corner radius {rc} must exceed wall_thickness {t} (inner offset keeps its shape).")
    if Rb <= W / 2 or 2 * t >= D:
        raise SpecificationError(f"Profile does not fit: body_width/2 < {Rb:.1f} and body_depth > 2 × wall needed.")
    xc = math.sqrt(Rb ** 2 - (W / 2) ** 2)          # corner (before rounding) on the back arc
    xf = Rb - D
    if xc <= xf:
        raise SpecificationError(f"Profile too shallow for its width: body_depth {D} ≤ arc sagitta {Rb - xc:.2f}.")
    rho = ((xc - xf) ** 2 + (W / 2) ** 2) / (2 * (xc - xf))
    profile = ProfileDims(Rb, xf, xf + rho, rho, W, D, rc, t, flat, t - flat)

    bore_r = value("riser_bore") / 2
    ro = bore_r + value("riser_wall")
    x_r = xf + t + ro
    if x_r + ro > Rb - t:
        raise SpecificationError(
            f"Riser does not fit the profile depth: needs {2 * ro + 2 * t:.1f} mm, body_depth {D} mm.")
    air_d = value("airline_diameter")
    flow = math.pi * (bore_r ** 2 - (air_d / 2) ** 2)
    if flow < value("min_riser_flow_area"):
        raise SpecificationError(
            f"Riser too narrow: flow area {flow:.1f} mm² (bore − airline) < min_riser_flow_area "
            f"{value('min_riser_flow_area')} mm².")
    riser = RiserDims(x_r, bore_r, ro, value("riser_joint_gap"), air_d, air_d + 2 * value("airline_clearance"), flow)

    foot, mod, head = value("foot_height"), value("module_height"), value("head_height")
    n = int(value("module_count"))
    if n < 1:
        raise SpecificationError("module_count must be ≥ 1.")
    seats = tuple([foot + k * mod for k in range(n + 1)])
    top = seats[-1] + head
    limit = value("vase_height") - value("lid_collar_depth") - value("top_clearance")
    if top > limit:
        raise SpecificationError(
            f"Column too tall: top {top:.1f} mm > vase_height − lid_collar_depth − top_clearance = {limit:.1f} mm.")
    sub = value("substrate_depth")
    margin = value("slot_margin")
    if seats[0] + margin < sub:
        raise SpecificationError(
            f"Slots would be buried: the first slot at {seats[0] + margin:.1f} mm < substrate_depth {sub} mm "
            "(raise foot_height).")
    floor = value("floor_thickness")
    ih = value("intake_height")
    if floor + ih >= seats[0]:
        raise SpecificationError(f"Intakes do not fit in the foot: floor + intake_height ≥ foot_height {foot}.")
    wl = value("water_level")
    ow, oh = value("outlet_width"), value("outlet_height")
    o_lo, o_hi = wl - oh / 2, wl + oh / 2
    cap, ch = value("cap_thickness"), value("top_chamfer")
    if o_lo < seats[-1] + t or o_hi > top - cap - t:
        raise SpecificationError(
            f"Water level {wl} mm does not fit the head: outlet window {o_lo:.1f}…{o_hi:.1f} mm must lie between "
            f"{seats[-1] + t:.1f} and {top - cap - t:.1f} mm (change module_count/head_height).")
    if ow >= 2 * ro:
        raise SpecificationError(f"Outlet wider than the riser: outlet_width {ow} ≥ {2 * ro:.1f} mm.")
    water = (o_lo + ow / 2, o_hi - ow / 2)
    stack = StackDims(foot, floor, mod, n, head, cap, ch, seats, top, (o_lo, o_hi), water, floor + ih)

    sw, pitch = value("slot_width"), value("slot_pitch")
    if pitch < 2 * sw:
        raise SpecificationError(f"Slots too dense: slot_pitch {pitch} < 2 × slot_width (ribs thinner than slots).")
    if mod - 2 * margin < 3 * sw:
        raise SpecificationError("No room for slots: module_height − 2 × slot_margin < 3 × slot_width.")
    half = math.radians(value("slot_field_half_angle_deg"))
    a_corner = math.atan2(W / 2, (xf + rho) - xc)                 # corner angle seen from the front centre
    if half >= a_corner - math.radians(5):
        raise SpecificationError(
            f"Slot field reaches the corners: half angle {math.degrees(half):.1f}° ≥ "
            f"{math.degrees(a_corner) - 5:.1f}°.")
    skip = (ro + sw / 2 + _SLOT_RISER_MARGIN_MM) / rho             # keep clear of the riser bridge
    step = pitch / rho
    angles: list[float] = []
    k = 0
    while True:
        a = skip + k * step
        if a > half:
            break
        angles += [180.0 - math.degrees(a), 180.0 + math.degrees(a)]
        k += 1
    if not angles:
        raise SpecificationError("Slot field is empty (riser bridge covers it).")
    slots = SlotDims(sw, pitch, margin, tuple(sorted(angles)), len(angles))

    nin = int(value("intake_count"))
    iw = value("intake_width")
    if not 1 <= nin <= 3 or iw >= 2 * bore_r:
        raise SpecificationError("Intakes: 1 ≤ intake_count ≤ 3 (back and sides of the riser), "
                                 "intake_width < riser bore.")
    # area of the sharp-cornered lens (≥ the rounded one — conservative; the model measures the real face)
    a_back = Rb ** 2 * math.asin(W / 2 / Rb) - (W / 2) * xc
    dc = (xf + rho) - xc                             # front-arc centre beyond the corner chord?
    a_front = (rho ** 2 * math.acos(dc / rho) - dc * (W / 2) if dc >= 0
               else rho ** 2 * (math.pi - math.acos(-dc / rho)) - dc * (W / 2))
    area = a_back + a_front
    share = area / (math.pi * r_in ** 2)
    if share > value("max_footprint_share"):
        raise SpecificationError(
            f"Column too bulky: {100 * share:.1f} % of the vase cross-section > max_footprint_share "
            f"{100 * value('max_footprint_share'):.1f} %.")
    return Dimensions(
        vase_inner_r_mm=r_in, vase_radial_tol_mm=tol, vase_height_mm=value("vase_height"),
        lid_collar_mm=value("lid_collar_depth"), top_clearance_mm=value("top_clearance"), water_level_mm=wl,
        substrate_mm=sub, profile=profile, riser=riser, stack=stack, slots=slots,
        intake_count=nin, intake_width_mm=iw, intake_height_mm=ih, outlet_width_mm=ow, outlet_height_mm=oh,
        footprint_share=share, footprint_area_mm2=area,
        max_overhang_deg=value("max_overhang_angle_deg"), max_part_size_mm=value("max_part_size"),
        min_bed_contact_mm2=value("min_bed_contact"),
    )


__all__ = ["MODEL_ID", "PARAMETERS", "SPEC_VERSION", "Dimensions", "ProfileDims", "RiserDims", "SlotDims",
           "StackDims", "check_engineering_preconditions", "derive_dimensions", "tolerance", "value"]
