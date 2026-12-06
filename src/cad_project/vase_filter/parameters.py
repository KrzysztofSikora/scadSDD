"""Single source of truth for "Mini filtr powietrzny do wazonu" — loads specs/vase-filter/parameters.yaml.

:func:`derive_dimensions` turns the YAML values into the derived geometry and
refuses (``SpecificationError``) every combination that cannot be built,
printed or placed in the vase — it never adjusts a value (spec.md, Reguły).

Plan view: vase axis at the origin, the filter on +X. The profile is a lens —
the back arc concentric with the glass, the front a convex arc. Part Z = 0
is under the body floor; in the vase the filter stands on the substrate.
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
    "vase_outer_diameter", "vase_wall_thickness", "vase_radial_tolerance",
    "substrate_depth", "water_level", "min_water_cover",
    "body_width", "body_depth", "total_height",
    "back_gap", "corner_radius", "wall_thickness", "floor_thickness", "chimney_height", "top_thickness",
    "riser_bore", "riser_wall", "min_riser_flow_area", "air_channel_diameter", "air_channel_wall",
    "air_port_width", "air_port_height",
    "airline_inner_diameter", "barb_ridge_diameter", "barb_shaft_diameter", "barb_length", "barb_ridges",
    "lid_thickness", "lid_seat", "lid_clearance", "lid_slot_width", "lid_slot_pitch", "lid_slot_margin",
    "grip_length", "grip_height",
    "slot_width", "slot_pitch", "slot_margin", "slot_field_half_angle_deg",
    "intake_count", "intake_width", "intake_height", "outlet_width", "outlet_height", "outlet_direction_deg",
    "template_thickness", "sponge_oversize",
    "max_footprint_share", "max_overhang_angle_deg", "max_part_size", "min_bed_contact",
}
#: margin of the slot field from the riser bridge (each side) — geometry convention, not an engineering value
_SLOT_RISER_MARGIN_MM = 1.5
#: barb collar (flat ring at the chimney top) and tip — geometry convention
_BARB_COLLAR_MM = 1.0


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
    back_r_mm: float              # back arc radius (concentric with the glass)
    front_x_mm: float             # innermost point of the front arc
    front_centre_x_mm: float
    front_r_mm: float
    width_mm: float
    depth_mm: float
    corner_r_mm: float
    wall_mm: float


@dataclass(frozen=True)
class AirliftDims:
    riser_x_mm: float             # riser axis
    bore_r_mm: float
    outer_r_mm: float
    flow_area_mm2: float
    channel_x_mm: float           # air channel axis (in the bridge, in front of the bore)
    channel_r_mm: float
    channel_wall_mm: float
    port_width_mm: float
    port_height_mm: float
    cone_z_mm: float              # top of the bore cylinder (45° cone above)
    barb_ridge_r_mm: float
    barb_shaft_r_mm: float
    barb_length_mm: float
    barb_ridges: int
    barb_interference_mm: float   # per side, ridge vs hose bore


@dataclass(frozen=True)
class BodyDims:
    floor_mm: float
    body_mm: float                # wall height (lid flush with the rim)
    total_mm: float               # chimney top
    top_mm: float
    lid_mm: float
    lid_seat_mm: float
    lid_clearance_mm: float
    cavity_height_mm: float       # floor top → lid underside (sponge height)
    outlet_z_mm: tuple[float, float]
    outlet_dir_deg: float


@dataclass(frozen=True)
class SlotDims:
    width_mm: float
    pitch_mm: float
    margin_mm: float
    z_mm: tuple[float, float]               # slot tips (part Z)
    angles_deg: tuple[float, ...]           # around the front-arc centre, 180° = facing the vase axis
    per_body: int
    lid_width_mm: float
    lid_pitch_mm: float
    lid_margin_mm: float


@dataclass(frozen=True)
class Dimensions:
    vase_inner_r_mm: float
    vase_radial_tol_mm: float
    substrate_mm: float
    water_level_mm: float
    min_cover_mm: float
    profile: ProfileDims
    airlift: AirliftDims
    body: BodyDims
    slots: SlotDims
    intake_count: int
    intake_width_mm: float
    intake_height_mm: float
    outlet_width_mm: float
    outlet_height_mm: float
    grip_length_mm: float
    grip_height_mm: float
    template_mm: float
    sponge_oversize_mm: float
    footprint_share: float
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

    # --- profile -------------------------------------------------------------------
    r_in = value("vase_outer_diameter") / 2 - value("vase_wall_thickness")
    tol, gap = value("vase_radial_tolerance"), value("back_gap")
    if gap <= tol:
        raise SpecificationError(f"Filter touches the glass: back_gap {gap} must exceed vase_radial_tolerance {tol}.")
    Rb = r_in - gap
    W, D, rc, t = value("body_width"), value("body_depth"), value("corner_radius"), value("wall_thickness")
    if rc <= t:
        raise SpecificationError(f"Corner radius {rc} must exceed wall_thickness {t} (inner offset keeps its shape).")
    if Rb <= W / 2 or 2 * t >= D:
        raise SpecificationError(f"Profile does not fit: body_width/2 < {Rb:.1f} and body_depth > 2 × wall needed.")
    xc = math.sqrt(Rb ** 2 - (W / 2) ** 2)
    xf = Rb - D
    if xc <= xf:
        raise SpecificationError(f"Profile too shallow for its width: body_depth {D} ≤ arc sagitta {Rb - xc:.2f}.")
    rho = ((xc - xf) ** 2 + (W / 2) ** 2) / (2 * (xc - xf))
    profile = ProfileDims(Rb, xf, xf + rho, rho, W, D, rc, t)

    # --- airlift: channel against the inner front wall, bore behind it -------------
    xi = xf + t
    ch_r = value("air_channel_diameter") / 2
    cw = value("air_channel_wall")
    bore_r = value("riser_bore") / 2
    ro = bore_r + value("riser_wall")
    x_ch = xi + ch_r
    x_r = x_ch + ch_r + cw + bore_r
    if x_r + ro > Rb - t - 3.0:
        raise SpecificationError(
            f"Riser does not fit the depth: riser back at {x_r + ro:.1f} mm leaves < 3 mm of sponge before the back "
            f"wall ({Rb - t:.1f} mm).")
    flow = math.pi * bore_r ** 2
    if flow < value("min_riser_flow_area"):
        raise SpecificationError(f"Riser too narrow: {flow:.1f} mm² < min_riser_flow_area {value('min_riser_flow_area')}.")
    if ch_r * 2 >= 2 * ro:
        raise SpecificationError("Air channel wider than the riser bridge.")

    # --- heights ----------------------------------------------------------------------
    floor, H_tot, ch_h, top = (value("floor_thickness"), value("total_height"), value("chimney_height"),
                               value("top_thickness"))
    lid_t, seat, lid_c = value("lid_thickness"), value("lid_seat"), value("lid_clearance")
    H = H_tot - ch_h
    if seat >= t:
        raise SpecificationError(f"Lid seat {seat} must be narrower than the wall {t}.")
    cav_h = H - lid_t - floor
    ih = value("intake_height")
    if cav_h < ih + 10.0:
        raise SpecificationError(f"Body too low: sponge height {cav_h:.1f} mm < intake_height + 10 mm.")
    cone_z = H_tot - top - bore_r
    ow, oh = value("outlet_width"), value("outlet_height")
    o_lo = H + 1.0                                   # 1 mm above the lid
    o_hi = o_lo + oh
    if o_hi > H_tot - top:
        raise SpecificationError(
            f"Outlet does not fit the chimney: top {o_hi:.1f} mm > chimney top − top_thickness {H_tot - top:.1f} mm.")
    if cone_z <= o_lo + ow / 2:
        raise SpecificationError("Chimney too low: the bore cone closes before the outlet opens.")
    if ow >= 2 * bore_r:
        raise SpecificationError(f"Outlet wider than the bore: outlet_width {ow} ≥ riser_bore.")
    pw, ph = value("air_port_width"), value("air_port_height")
    if pw > 2 * ch_r or floor + 1.0 + ph > floor + ih:
        raise SpecificationError("Air port must fit the channel and lie within the intake height.")
    body = BodyDims(floor, H, H_tot, top, lid_t, seat, lid_c, cav_h, (o_lo, o_hi), value("outlet_direction_deg"))

    # --- barb (purchased 4/6 hose) ------------------------------------------------------
    hose_r = value("airline_inner_diameter") / 2
    rr, rs = value("barb_ridge_diameter") / 2, value("barb_shaft_diameter") / 2
    nb, bl = int(value("barb_ridges")), value("barb_length")
    if not ch_r < rs < hose_r < rr:
        raise SpecificationError(
            f"Barb does not seal: need air channel r {ch_r} < shaft r {rs} < hose r {hose_r} < ridge r {rr}.")
    if rr - hose_r > 0.6:
        raise SpecificationError(f"Barb too tight: ridge interference {rr - hose_r:.2f} mm/side > 0.6 mm.")
    if nb < 1 or bl < _BARB_COLLAR_MM + nb * 2 * (rr - rs) + 1.0:
        raise SpecificationError("Barb too short for its ridges.")
    if rr + 0.5 > ro:
        raise SpecificationError("Barb wider than the chimney.")
    airlift = AirliftDims(x_r, bore_r, ro, flow, x_ch, ch_r, cw, pw, ph, cone_z, rr, rs, bl, nb, rr - hose_r)

    # --- placement ------------------------------------------------------------------------
    wl, cover, sub = value("water_level"), value("min_water_cover"), value("substrate_depth")
    if sub + H_tot + bl > wl - cover:
        raise SpecificationError(
            f"Filter not submerged: top of the barb {sub + H_tot + bl:.1f} mm > water_level − min_water_cover "
            f"{wl - cover:.1f} mm.")

    # --- slots --------------------------------------------------------------------------
    sw, pitch, margin = value("slot_width"), value("slot_pitch"), value("slot_margin")
    if pitch < 2 * sw:
        raise SpecificationError(f"Slots too dense: slot_pitch {pitch} < 2 × slot_width.")
    z0, z1 = floor + margin, H - lid_t - margin
    if z1 - z0 < 3 * sw:
        raise SpecificationError("No room for slots between the floor and the lid seat.")
    half = math.radians(value("slot_field_half_angle_deg"))
    a_corner = math.atan2(W / 2, (xf + rho) - xc)
    if half >= a_corner - math.radians(5):
        raise SpecificationError(
            f"Slot field reaches the corners: half angle {math.degrees(half):.1f}° ≥ {math.degrees(a_corner) - 5:.1f}°.")
    skip = (ro + sw / 2 + _SLOT_RISER_MARGIN_MM) / rho
    step = pitch / rho
    angles: list[float] = []
    k = 0
    while skip + k * step <= half:
        a = math.degrees(skip + k * step)
        angles += [180.0 - a, 180.0 + a]
        k += 1
    if not angles:
        raise SpecificationError("Slot field is empty (riser bridge covers it).")
    lsw, lsp = value("lid_slot_width"), value("lid_slot_pitch")
    if lsp < 2 * lsw:
        raise SpecificationError("Lid slots too dense: lid_slot_pitch < 2 × lid_slot_width.")
    slots = SlotDims(sw, pitch, margin, (z0, z1), tuple(sorted(angles)), len(angles), lsw, lsp,
                     value("lid_slot_margin"))

    nin, iw = int(value("intake_count")), value("intake_width")
    if not 1 <= nin <= 3 or iw >= 2 * bore_r:
        raise SpecificationError("Intakes: 1 ≤ intake_count ≤ 3 (back and sides of the riser), intake_width < bore.")

    a_back = Rb ** 2 * math.asin(W / 2 / Rb) - (W / 2) * xc
    dc = (xf + rho) - xc
    a_front = (rho ** 2 * math.acos(dc / rho) - dc * (W / 2) if dc >= 0
               else rho ** 2 * (math.pi - math.acos(-dc / rho)) - dc * (W / 2))
    share = (a_back + a_front) / (math.pi * r_in ** 2)
    if share > value("max_footprint_share"):
        raise SpecificationError(
            f"Filter too bulky: {100 * share:.1f} % of the vase cross-section > max_footprint_share "
            f"{100 * value('max_footprint_share'):.1f} %.")
    return Dimensions(
        vase_inner_r_mm=r_in, vase_radial_tol_mm=tol, substrate_mm=sub, water_level_mm=wl, min_cover_mm=cover,
        profile=profile, airlift=airlift, body=body, slots=slots,
        intake_count=nin, intake_width_mm=iw, intake_height_mm=ih, outlet_width_mm=ow, outlet_height_mm=oh,
        grip_length_mm=value("grip_length"), grip_height_mm=value("grip_height"),
        template_mm=value("template_thickness"), sponge_oversize_mm=value("sponge_oversize"),
        footprint_share=share, max_overhang_deg=value("max_overhang_angle_deg"),
        max_part_size_mm=value("max_part_size"), min_bed_contact_mm2=value("min_bed_contact"),
    )


__all__ = ["MODEL_ID", "PARAMETERS", "SPEC_VERSION", "AirliftDims", "BodyDims", "Dimensions", "ProfileDims",
           "SlotDims", "check_engineering_preconditions", "derive_dimensions", "tolerance", "value"]
