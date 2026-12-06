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
    "latch_nose_overlap", "latch_nose_height", "latch_angle_deg", "latch_tongue_width", "latch_tongue_length",
    "latch_slit_width", "latch_hook_overlap", "max_snap_strain",
    "slot_width", "slot_pitch", "slot_margin", "slot_field_half_angle_deg",
    "intake_count", "intake_width", "intake_height", "outlet_direction_deg",
    "spout_bore", "spout_wall", "spout_angle_deg", "spout_lid_gap",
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
    outlet_z_mm: tuple[float, float]          # spout bore at the riser axis (lowest) … mouth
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
class SpoutDims:
    bore_r_mm: float
    outer_r_mm: float
    angle_deg: float              # axis above horizontal
    z0_mm: float                  # axis crosses the riser axis here
    mouth_z_mm: float             # mouth cut horizontally (= chimney top)
    reach_mm: float               # lowest outer line at the mouth, horizontal distance from the riser axis
    area_mm2: float
    flow_share: float             # spout bore / riser bore


@dataclass(frozen=True)
class LatchDims:
    nose_overlap_mm: float        # nose over the chamfered lid end (−Y), in plan at the rim
    nose_height_mm: float         # nose above the rim
    nose_k_mm: float              # nose underside plane: y − z = k (part coordinates)
    lid_end_y_mm: float           # −Y extreme of the lid
    angle_deg: float              # tongue centre on the back arc (+Y side)
    tongue_width_mm: float
    tongue_length_mm: float
    tongue_thickness_mm: float    # back wall below the seat
    slit_width_mm: float
    hook_overlap_mm: float
    hook_tip_z_mm: float          # arrowhead tip height (part Z)
    strain: float                 # 1.5·t·y/L²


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
    spout: SpoutDims
    grip_length_mm: float
    grip_height_mm: float
    latch: LatchDims
    template_mm: float
    sponge_oversize_mm: float
    footprint_share: float
    max_overhang_deg: float
    max_part_size_mm: float
    min_bed_contact_mm2: float


def _lens_half_width(rb: float, cf: float, rf: float, rc: float) -> float:
    """Half width (|y| max) of a lens = circle(rb) ∩ circle(rf at cf) with corners filleted by ``rc``."""
    # fillet centre: distance rb − rc from the origin and rf − rc from (cf, 0)
    a, b = rb - rc, rf - rc
    xc = (a ** 2 - b ** 2 + cf ** 2) / (2 * cf)
    yc = math.sqrt(max(a ** 2 - xc ** 2, 0.0))
    return yc + rc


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
    # spout (REQ-011): Ø spout_bore at spout_angle_deg towards outlet_direction_deg, mouth cut at the chimney top
    sp_ri = value("spout_bore") / 2
    sp_ro = sp_ri + value("spout_wall")
    alpha = value("spout_angle_deg")
    if not 90.0 - value("max_overhang_angle_deg") <= alpha < 90.0:
        raise SpecificationError(
            f"Spout ceiling too flat: spout_angle_deg {alpha} < 90° − max_overhang_angle_deg (or ≥ 90°).")
    if sp_ri >= bore_r:
        raise SpecificationError(f"Spout wider than the riser: spout_bore {2 * sp_ri} ≥ riser_bore {2 * bore_r}.")
    if sp_ro > ro:
        raise SpecificationError(f"Spout wider than the chimney: outer Ø {2 * sp_ro:.1f} > {2 * ro:.1f}.")
    sa, ca = math.sin(math.radians(alpha)), math.cos(math.radians(alpha))
    t_exit = (ro - sp_ro * sa) / ca                  # lower outer line leaves the chimney
    z0 = H + value("spout_lid_gap") + sp_ro * ca - t_exit * sa
    if z0 + sp_ri / ca > H_tot:
        raise SpecificationError("Chimney too low for the spout: its bore would break through above the chimney top.")
    t_mouth = (H_tot - z0 + sp_ro * ca) / sa
    reach = t_mouth * ca + sp_ro * sa
    if reach > W / 2 - rc:
        raise SpecificationError(f"Spout reaches past the body: {reach:.1f} mm > body_width/2 − corner_radius.")
    sp_area = math.pi * sp_ri ** 2
    spout = SpoutDims(sp_ri, sp_ro, alpha, z0, H_tot, reach, sp_area, sp_area / (math.pi * bore_r ** 2))
    o_lo, o_hi = z0 - sp_ri / ca, H_tot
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

    # --- lid latch (REQ-010): nose at the −Y end, snap tongue in the back wall --------------
    lid_r = rc - (t - seat) - lid_c                   # lid end corner radius
    if lid_r <= 0:
        raise SpecificationError("Lid corner vanishes: corner_radius must exceed wall − lid_seat + lid_clearance.")
    ab = math.asin(W / 2 / Rb)
    # lid end: the lid outline is the lens offset inwards by (t − seat + lid_c); its −Y extreme
    off = t - seat + lid_c
    y_end = -_lens_half_width(Rb - off, xf + rho, rho - off, rc - off)
    n_ov, n_h = value("latch_nose_overlap"), value("latch_nose_height")
    if n_ov + lid_c * math.sqrt(2) >= lid_t:
        raise SpecificationError(
            f"Nose overlap too deep: latch_nose_overlap + chamfer clearance ≥ lid_thickness {lid_t} (lid end vanishes).")
    if n_h > ch_h - 1.0:
        raise SpecificationError("Nose taller than the chimney.")
    nose_k = y_end + n_ov - H                            # underside plane y − z = k passes (y_end + overlap, H)
    la, tw, tl = value("latch_angle_deg"), value("latch_tongue_width"), value("latch_tongue_length")
    sw_l, hov = value("latch_slit_width"), value("latch_hook_overlap")
    half_t = math.degrees((tw / 2 + sw_l + rc) / Rb)
    if la - half_t < 0 or la + half_t > math.degrees(ab) - math.degrees(rc / Rb):
        raise SpecificationError(
            f"Latch tongue does not fit the back arc: {la}° ± {half_t:.1f}° outside 0 … "
            f"{math.degrees(ab) - math.degrees(rc / Rb):.1f}°.")
    if tl > cav_h - 5.0:
        raise SpecificationError("Latch tongue longer than the sponge space.")
    strain = 1.5 * t * hov / tl ** 2
    if strain > value("max_snap_strain"):
        raise SpecificationError(
            f"Latch tongue overstrained: ε = {100 * strain:.2f} % > max_snap_strain "
            f"{100 * value('max_snap_strain'):.1f} % (longer tongue or smaller hook).")
    if not 0 < hov < value("lid_slot_margin"):
        raise SpecificationError("Latch hook overlap must be positive and stay on the solid lid margin.")
    hook_tip_z = H + hov + 0.1                         # arrowhead underside clears the lid top by 0.1
    if hook_tip_z + hov + lid_c - H > ch_h - 1.0:
        raise SpecificationError("Latch hook taller than the chimney.")
    latch = LatchDims(n_ov, n_h, nose_k, y_end, la, tw, tl, t, sw_l, hov, hook_tip_z, strain)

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
        intake_count=nin, intake_width_mm=iw, intake_height_mm=ih, spout=spout,
        grip_length_mm=value("grip_length"), grip_height_mm=value("grip_height"), latch=latch,
        template_mm=value("template_thickness"), sponge_oversize_mm=value("sponge_oversize"),
        footprint_share=share, max_overhang_deg=value("max_overhang_angle_deg"),
        max_part_size_mm=value("max_part_size"), min_bed_contact_mm2=value("min_bed_contact"),
    )


__all__ = ["MODEL_ID", "PARAMETERS", "SPEC_VERSION", "AirliftDims", "BodyDims", "Dimensions", "LatchDims", "SpoutDims", "ProfileDims",
           "SlotDims", "check_engineering_preconditions", "derive_dimensions", "tolerance", "value"]
