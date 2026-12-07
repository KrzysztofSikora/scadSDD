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
    "barb_channel_diameter", "barb_foot_diameter", "barb_foot_height", "barb_lead_in_deg", "barb_tip_diameter",
    "lid_thickness", "lid_seat", "lid_clearance", "lid_slot_width", "lid_slot_pitch", "lid_slot_margin",
    "grip_length", "grip_height",
    "latch_nose_overlap", "latch_nose_height", "latch_angle_deg", "latch_tab_width", "latch_tab_length",
    "latch_tab_slot", "latch_lip_length", "latch_hook_overlap", "max_snap_strain",
    "slot_width", "slot_pitch", "slot_length", "slot_rib", "slot_angle_deg", "slot_margin",
    "slot_field_half_angle_deg",
    "intake_count", "intake_width", "intake_height", "outlet_direction_deg",
    "spout_bore", "spout_wall", "spout_angle_deg", "spout_lid_gap", "spout_mouth_rise", "outlet_tail_height",
    "outlet_bar_length", "outlet_bar_width", "outlet_bar_direction_deg", "outlet_bar_offset", "outlet_hole_width",
    "outlet_hole_length", "outlet_hole_pitch", "min_outlet_open_share", "airline_outer_diameter",
    "suction_cup_diameter", "suction_cup_height", "suction_neck_diameter", "suction_neck_length",
    "suction_head_diameter", "suction_clearance", "suction_neck_z", "suction_slot_travel", "suction_ear_rim",
    "template_thickness", "sponge_oversize",
    "max_footprint_share", "max_overhang_angle_deg", "max_part_size", "min_bed_contact",
}
#: margin of the slot field from the riser bridge (each side) — geometry convention, not an engineering value
_SLOT_RISER_MARGIN_MM = 1.5
#: suction cup envelope ↔ body corner, in plan — geometry convention
_CUP_MARGIN_MM = 1.0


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


#: thinnest wall at the very end of the barb nose (2 perimeters of a 0.4 mm nozzle; proposed, REQ-023)
_MIN_TIP_WALL_MM = 0.7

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
    barb_channel_r_mm: float      # narrowed air channel in the barb and its foot (REQ-022)
    barb_foot_r_mm: float         # conical foot at the chimney top (REQ-022)
    barb_foot_h_mm: float
    barb_neck_z_mm: float         # top of the 45° channel transition (below: air_channel_diameter)
    barb_ridge_h_mm: float        # one ridge: 45° flare + lead-in taper at barb_lead_in_deg (REQ-023)
    barb_tip_r_mm: float          # nose end radius (REQ-023)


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
    width_mm: float                         # vertical gap of a horizontal slot
    pitch_mm: float                         # row pitch
    margin_mm: float
    z_mm: tuple[float, float]               # slot field: lowest inner bottom … highest outer top (part Z)
    angles_deg: tuple[float, ...]           # column centres around the front-arc centre, 180° = vase axis
    per_body: int                           # slots in the front
    length_mm: float                        # along the arc
    rib_mm: float                           # vertical connectors between columns
    angle_deg: float                        # slope through the wall (above horizontal)
    rise_mm: float                          # rise across the wall
    rows_z_mm: tuple[float, ...]            # inner bottom edge of each row
    lid_width_mm: float
    lid_pitch_mm: float
    lid_margin_mm: float


@dataclass(frozen=True)
class SpoutDims:
    bore_r_mm: float
    outer_r_mm: float
    angle_deg: float              # axis above horizontal
    z0_mm: float                  # axis crosses the riser axis here
    mouth_z_mm: float             # top of the outlet bar (chimney top + spout_mouth_rise)
    reach_mm: float               # farthest point of the outlet from the riser axis, in plan
    area_mm2: float
    flow_share: float             # spout bore / riser bore
    tail_base_z_mm: float         # the tilted spout ends here; vertical transition up into the bar
    tail_base_xy_mm: tuple[float, float]      # spout axis at the tail base (plan)
    bar_centre_xy_mm: tuple[float, float]     # REQ-019: outlet bar centre (plan)
    bar_dir_deg: float            # bar length direction in plan
    bar_length_mm: float          # chamber length under the roof
    bar_width_mm: float           # chamber width at the roof base
    roof_z_mm: float              # roof base (45° gable above, ridge at + width/2)
    hole_offsets_mm: tuple[float, ...]        # hole centres along the bar from its centre
    hole_width_mm: float          # along the bar
    hole_length_mm: float         # across the ridge
    holes_area_mm2: float         # opening into the chamber (width × min(length, chamber width))
    tail_flare_deg: float         # steepest tail wall from vertical (must stay ≤ max overhang)


@dataclass(frozen=True)
class LatchDims:
    nose_overlap_mm: float        # nose over the chamfered lid end (−Y), in plan at the rim
    nose_height_mm: float         # nose above the rim
    nose_k_mm: float              # nose underside plane: y − z = k (part coordinates)
    lid_end_y_mm: float           # −Y extreme of the lid
    angle_deg: float              # spring tabs centred at ± this angle (from +X around the vase axis)
    tab_width_mm: float           # radial (bending direction)
    tab_length_mm: float          # along the lid edge
    tab_slot_mm: float            # cut around the tab (arc slot + radial cut at the free end)
    tab_r_out_mm: float           # tab outer edge = lid back edge
    free_end_deg: float           # free end (towards +X), fixed end at the larger angle
    fixed_end_deg: float
    lip_length_mm: float          # body lip over the free end of each tab
    lip_end_deg: float            # lip spans free_end … lip_end (inside the tab)
    hook_overlap_mm: float        # lip tip over the tab edge (= tab deflection while snapping)
    hook_tip_z_mm: float          # lip tip height (part Z)
    lip_top_z_mm: float
    rim_half_angle_deg: float     # REQ-015: back wall raised to lip_top over ± this angle (straight back arc)
    strain: float                 # 1.5·w·y/a², a = tab length − lip length (worst point under the lip)


@dataclass(frozen=True)
class SuctionDims:
    """REQ-016: two purchased suction cups on the glass, necks in keyhole ears of the body (±angle)."""
    angle_deg: float              # cup axis (radial) around the vase axis, ± (both corners)
    glass_r_mm: float             # cup face on the glass
    cup_r_mm: float
    cup_height_mm: float          # glass → neck start
    ear_r_mm: float               # ear plate centre radius
    ear_thickness_mm: float       # neck length − clearance
    head_hole_mm: float           # square head hole (width = height)
    neck_slot_mm: float           # slot width
    z_head_mm: tuple[float, float]            # head hole bottom … top (part Z)
    z_slot_mm: tuple[float, float]            # straight neck slot bottom … top (neck rests at the top)
    ear_top_mm: float
    ear_s_mm: tuple[float, float]             # plate along the tangent: from the cup axis (−) towards the body (+)
    rim_mm: float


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
    suction: SuctionDims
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
    # REQ-019: the tilted spout ends at the tail base; a vertical transition widens it into an outlet bar along
    # outlet_bar_direction_deg with a 45° gable roof; a row of holes is cut vertically through the ridge
    mouth = H_tot + value("spout_mouth_rise")
    tail_h = value("outlet_tail_height")
    bl, bw = value("outlet_bar_length"), value("outlet_bar_width")
    b_off, b_dir = value("outlet_bar_offset"), value("outlet_bar_direction_deg")
    hw, hl, hp = value("outlet_hole_width"), value("outlet_hole_length"), value("outlet_hole_pitch")
    wt = value("spout_wall")
    z_a = mouth - tail_h
    if z_a < H_tot or tail_h <= 0:
        raise SpecificationError("Outlet transition starts inside the chimney: spout_mouth_rise must exceed "
                                 "outlet_tail_height.")
    # roof: inner ridge bw/2 above the roof base; outer roof parallel (wall·√2 higher), flat top 2·wall/√2... wide
    top_half = wt * (math.sqrt(2) - 1)                # outer flat top half width where the outer roof meets z = mouth
    z_r = mouth - (bw / 2 + wt * math.sqrt(2) - top_half)
    if z_r - z_a < 2.0:
        raise SpecificationError("Outlet transition too short under the roof (< 2 mm).")
    if bw >= 2 * sp_ri:
        raise SpecificationError("Outlet bar not flat: outlet_bar_width must be narrower than the spout bore.")
    t_a = (z_a - z0) / sa
    h_a = t_a * ca
    ph_o = math.radians(value("outlet_direction_deg"))
    xa, ya = x_r + h_a * math.cos(ph_o), h_a * math.sin(ph_o)
    xb, yb = xa, b_off                                # centre over the tail base in X, b_off from the symmetry plane
    shift = math.hypot(xb - xa, yb - ya)              # bar centre vs spout axis at the tail base
    grow_far = bl / 2 + wt + shift - sp_ro       # conservative: smallest base semi-axis against the far end
    flare = math.degrees(math.atan2(grow_far, z_r - z_a))
    if flare > value("max_overhang_angle_deg"):
        raise SpecificationError(
            f"Outlet transition flares too fast: wall {flare:.1f}° from vertical > max_overhang_angle_deg (taller "
            f"transition or shorter bar).")
    if hp - hw < 1.0 or hw <= 0 or hl <= 0:
        raise SpecificationError(f"Outlet holes too dense: bridge outlet_hole_pitch − outlet_hole_width "
                                 f"{hp - hw:.2f} < 1.0 mm.")
    if hl > bw + 2 * wt - 1.0:
        raise SpecificationError("Outlet holes cut through the bar sides: outlet_hole_length > bar width + 2 walls − 1.")
    n_holes = int((bl - 2 * wt - hw) // hp) + 1 if bl - 2 * wt >= hw else 0
    if n_holes < 1:
        raise SpecificationError("Outlet bar too short for one hole.")
    offs_h = tuple((k - (n_holes - 1) / 2) * hp for k in range(n_holes))
    holes_area = n_holes * hw * min(hl, bw)
    sp_area = math.pi * sp_ri ** 2
    if holes_area < value("min_outlet_open_share") * sp_area:
        raise SpecificationError(
            f"Outlet holes choke the spout: {holes_area:.1f} mm² < min_outlet_open_share × spout bore "
            f"{value('min_outlet_open_share') * sp_area:.1f} mm².")
    reach = max(bl / 2 + wt + shift + h_a, h_a + sp_ro / sa)
    spout = SpoutDims(sp_ri, sp_ro, alpha, z0, mouth, reach, sp_area, sp_area / (math.pi * bore_r ** 2),
                      z_a, (xa, ya), (xb, yb), b_dir, bl, bw, z_r, offs_h, hw, hl, holes_area, flare)
    o_lo, o_hi = z0 - sp_ri / ca, mouth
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
    bch_r = value("barb_channel_diameter") / 2
    foot_r, foot_h = value("barb_foot_diameter") / 2, value("barb_foot_height")
    if not 0 < bch_r <= ch_r or rs - bch_r < cw:
        raise SpecificationError(
            f"Barb wall too thin: shaft r {rs} − barb channel r {bch_r} = {rs - bch_r:.2f} mm < air_channel_wall {cw} "
            f"(or barb channel wider than the air channel).")
    if foot_h <= 0 or foot_r < rr or (foot_r - rr) / foot_h > 1.0:
        raise SpecificationError("Barb foot must be a cone from barb_foot_diameter down to the ridge, ≤ 45° from "
                                 "vertical.")
    if foot_r > x_ch - xf or foot_r > ro:
        raise SpecificationError(f"Barb foot overhangs the chimney: r {foot_r} > {min(x_ch - xf, ro):.2f} mm to its "
                                 f"edge.")
    lead = value("barb_lead_in_deg")
    tip_r = value("barb_tip_diameter") / 2
    if not 0 < lead <= 45:
        raise SpecificationError("Barb lead-in must be between 0 and 45° from vertical.")
    if not bch_r + _MIN_TIP_WALL_MM <= tip_r <= rs:
        raise SpecificationError(f"Barb tip: barb_tip_diameter must lie between the shaft and the barb channel + "
                                 f"{_MIN_TIP_WALL_MM} mm wall per side.")
    ridge_h = (rr - rs) * (1.0 + 1.0 / math.tan(math.radians(lead)))
    if nb < 1 or bl < foot_h + nb * ridge_h + (rs - tip_r):
        raise SpecificationError(
            f"Barb too short for its ridges: foot + {nb} × {ridge_h:.2f} mm ridges + 45° nose > barb_length {bl}.")
    if rr + 0.5 > ro:
        raise SpecificationError("Barb wider than the chimney.")
    neck_z = H_tot - 1.0                              # 45° transition air channel → barb channel ends here
    airlift = AirliftDims(x_r, bore_r, ro, flow, x_ch, ch_r, cw, pw, ph, cone_z, rr, rs, bl, nb, rr - hose_r,
                          bch_r, foot_r, foot_h, neck_z, ridge_h, tip_r)

    # --- placement ------------------------------------------------------------------------
    wl, cover, sub = value("water_level"), value("min_water_cover"), value("substrate_depth")
    if sub + H_tot + bl > wl - cover:
        raise SpecificationError(
            f"Filter not submerged: top of the barb {sub + H_tot + bl:.1f} mm > water_level − min_water_cover "
            f"{wl - cover:.1f} mm.")

    # --- front slots (REQ-012): horizontal, sloped 45° through the wall, vertical connectors in columns
    sw, pitch, margin = value("slot_width"), value("slot_pitch"), value("slot_margin")
    sl, rib, s_ang = value("slot_length"), value("slot_rib"), value("slot_angle_deg")
    if not 90.0 - value("max_overhang_angle_deg") <= s_ang < 90.0:
        raise SpecificationError(f"Slot ceiling too flat: slot_angle_deg {s_ang} < 90° − max_overhang_angle_deg.")
    rise = t * math.tan(math.radians(s_ang))
    if (pitch - sw) * math.cos(math.radians(s_ang)) < 1.0:
        raise SpecificationError(
            f"Slots too dense: band between rows {(pitch - sw) * math.cos(math.radians(s_ang)):.2f} mm < 1.0 mm.")
    if rib < 1.0 or sl <= sw:
        raise SpecificationError("Slot connectors: slot_rib ≥ 1.0 mm and slot_length > slot_width.")
    z0, z1 = floor + margin, H - lid_t - margin
    n_rows = int((z1 - z0 - sw - rise) // pitch) + 1 if z1 - z0 >= sw + rise else 0
    if n_rows < 1:
        raise SpecificationError("No room for slots between the floor and the lid seat.")
    rows = tuple(z0 + k * pitch for k in range(n_rows))
    half = math.radians(value("slot_field_half_angle_deg"))
    a_corner = math.atan2(W / 2, (xf + rho) - xc)
    if half >= a_corner - math.radians(5):
        raise SpecificationError(
            f"Slot field reaches the corners: half angle {math.degrees(half):.1f}° ≥ {math.degrees(a_corner) - 5:.1f}°.")
    s0 = ro + _SLOT_RISER_MARGIN_MM                  # arc length from the riser axis (the bridge is the first rib)
    field_w = half * rho - s0
    n_cols = int((field_w + rib) // (sl + rib)) if field_w > 0 else 0
    if n_cols < 1:
        raise SpecificationError("Slot field is empty (riser bridge covers it).")
    start = s0 + (field_w - (n_cols * sl + (n_cols - 1) * rib)) / 2
    r_wall_in = rho - t
    sag = r_wall_in - math.sqrt(r_wall_in ** 2 - (sl / 2) ** 2)     # straight slot ends dip into the curved wall
    angles: list[float] = []
    for k in range(n_cols):
        a_c = math.degrees((start + sl / 2 + k * (sl + rib)) / rho)
        angles += [180.0 - a_c, 180.0 + a_c]
    lsw, lsp = value("lid_slot_width"), value("lid_slot_pitch")
    if lsp < 2 * lsw:
        raise SpecificationError("Lid slots too dense: lid_slot_pitch < 2 × lid_slot_width.")
    slots = SlotDims(width_mm=sw, pitch_mm=pitch, margin_mm=margin, z_mm=(rows[0] - sag * rise / t, rows[-1] + sw + rise),
                     angles_deg=tuple(sorted(angles)), per_body=len(angles) * n_rows, length_mm=sl, rib_mm=rib,
                     angle_deg=s_ang, rise_mm=rise, rows_z_mm=rows, lid_width_mm=lsw, lid_pitch_mm=lsp,
                     lid_margin_mm=value("lid_slot_margin"))

    nin, iw = int(value("intake_count")), value("intake_width")
    if not 1 <= nin <= 3 or iw >= 2 * bore_r:
        raise SpecificationError("Intakes: 1 ≤ intake_count ≤ 3 (back and sides of the riser), intake_width < bore.")

    # --- lid latch (REQ-010): nose at the −Y end; spring tabs (REQ-013) ----------------------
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
    # REQ-013: two spring tabs in the lid plane at the back edge (bend along the layers), body lips over their free ends
    la, tw, tl = value("latch_angle_deg"), value("latch_tab_width"), value("latch_tab_length")
    ts, ll, hov = value("latch_tab_slot"), value("latch_lip_length"), value("latch_hook_overlap")
    r_lid = Rb - off                                  # lid back edge
    r_mid = r_lid - tw / 2
    half_t = math.degrees(tl / 2 / r_mid)
    a_free, a_fixed = la - half_t, la + half_t
    a_lim = math.degrees(ab) - math.degrees(rc / Rb)
    if a_free - math.degrees(ts / r_lid) <= 0 or a_fixed > a_lim:
        raise SpecificationError(
            f"Latch tab does not fit the back arc: {la}° ± {half_t:.1f}° (+ cut) outside 0 … {a_lim:.1f}°.")
    if ll >= tl - 2 * tw:
        raise SpecificationError("Latch lip too long for the tab: latch_lip_length ≥ latch_tab_length − 2 × tab width.")
    strain = 1.5 * tw * hov / (tl - ll) ** 2
    if strain > value("max_snap_strain"):
        raise SpecificationError(
            f"Latch tab overstrained: ε = {100 * strain:.2f} % > max_snap_strain "
            f"{100 * value('max_snap_strain'):.1f} % (longer tab, shorter lip or smaller overlap).")
    if not 0 < hov < min(ts, tw):
        raise SpecificationError("Latch lip overlap must be positive and smaller than the tab width and its slot.")
    hook_tip_z = H + hov + 0.1                         # lip underside clears the lid top corner by 0.1
    lip_top = hook_tip_z + (Rb - (r_lid - hov))        # 45° upper face up to the outer wall
    if lip_top - H > ch_h - 1.0:
        raise SpecificationError("Latch lip taller than the chimney.")
    latch = LatchDims(n_ov, n_h, nose_k, y_end, la, tw, tl, ts, r_lid, a_free, a_fixed, ll,
                      a_free + math.degrees(ll / r_lid), hov, hook_tip_z, lip_top, a_lim, strain)

    # --- glass mount (REQ-016): suction cups beside the back corners, necks in keyhole ears ----------
    c_s = value("suction_clearance")
    R_c, h_c = value("suction_cup_diameter") / 2, value("suction_cup_height")
    D_n, L_n, D_h = value("suction_neck_diameter"), value("suction_neck_length"), value("suction_head_diameter")
    z_n, travel, e_rim = value("suction_neck_z"), value("suction_slot_travel"), value("suction_ear_rim")
    if not D_n < D_h < 2 * R_c:
        raise SpecificationError("Suction cup: neck < head < cup diameter.")
    t_ear = L_n - c_s
    if t_ear < 1.2:
        raise SpecificationError(f"Suction ear too thin: neck length − clearance {t_ear:.2f} < 1.2 mm.")
    # cup clear of the body corner fillet (centre at distance Rb − rc, half width from the lens)
    a_f, b_f = Rb - rc, rho - rc
    xcf = (a_f ** 2 - b_f ** 2 + (xf + rho) ** 2) / (2 * (xf + rho))
    ycf = math.sqrt(max(a_f ** 2 - xcf ** 2, 0.0))
    dist_c = math.hypot(xcf, ycf)
    cup_ang = math.degrees(math.atan2(ycf, xcf) + math.asin(min((R_c + _CUP_MARGIN_MM + rc) / dist_c, 1.0)))
    w_h, w_n = D_h + 2 * c_s, D_n + 2 * c_s
    z_s1, z_s0 = z_n, z_n - travel
    z_h1 = z_s0 - (w_h - w_n) / 2
    z_h0 = z_h1 - w_h
    ear_top = z_s1 + w_n / 2 + e_rim
    if z_h0 < 0 or z_n - R_c < 0:
        raise SpecificationError("Suction cup reaches the substrate: raise suction_neck_z or shorten the slot.")
    if ear_top > H - lid_t:
        raise SpecificationError("Suction ear reaches the lid seat.")
    r_ear = r_in - h_c - L_n / 2
    if r_ear - t_ear / 2 - (D_h / 2) < 0 or r_ear + t_ear / 2 > Rb:
        raise SpecificationError("Suction ear does not fit between the glass and the body.")
    suction = SuctionDims(cup_ang, r_in, R_c, h_c, r_ear, t_ear, w_h, w_n, (z_h0, z_h1), (z_s0, z_s1), ear_top,
                          (-(w_h / 2 + e_rim), 16.0), e_rim)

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
        grip_length_mm=value("grip_length"), grip_height_mm=value("grip_height"), latch=latch, suction=suction,
        template_mm=value("template_thickness"), sponge_oversize_mm=value("sponge_oversize"),
        footprint_share=share, max_overhang_deg=value("max_overhang_angle_deg"),
        max_part_size_mm=value("max_part_size"), min_bed_contact_mm2=value("min_bed_contact"),
    )


__all__ = ["MODEL_ID", "PARAMETERS", "SPEC_VERSION", "AirliftDims", "BodyDims", "Dimensions", "LatchDims", "SpoutDims", "ProfileDims",
           "SlotDims", "SuctionDims", "check_engineering_preconditions", "derive_dimensions", "tolerance", "value"]
