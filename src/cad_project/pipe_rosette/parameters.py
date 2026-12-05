"""Single source of truth for "Rozeta dzielona do rur — parametryczna (MakerWorld)" — loads specs/pipe-rosette/parameters.yaml.

:func:`derive_dimensions` turns the YAML values (optionally with look/size
overrides, e.g. another outline or profile) into the derived geometry and
refuses (``SpecificationError``) every combination that cannot be built,
printed or snapped together — it never adjusts a value.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from cad_project.parameters import SpecificationError

REPO_ROOT = Path(__file__).resolve().parents[3]
PARAMETERS_YAML_PATH = REPO_ROOT / "specs" / "pipe-rosette" / "parameters.yaml"
SPEC_MD_PATH = REPO_ROOT / "specs" / "pipe-rosette" / "spec.md"

_REQUIRED_PARAMETER_IDS: set[str] = {
    "pipe_diameter", "rosette_diameter", "thickness", "edge_thickness", "plateau_width", "outline",
    "profile", "hole_clearance", "edge_chamfer", "bottom_chamfer", "snap_beam_thickness",
    "snap_beam_length", "snap_height", "snap_barb_depth", "snap_barb_length", "snap_clearance",
    "snap_z_clearance", "snap_axial_play", "min_wall", "top_skin", "max_snap_strain",
    "max_overhang_angle_deg", "max_part_size",
}

#: Customizer parameters (look and size, REQ-002..REQ-004); everything else is locked.
LOOK_IDS: tuple[str, ...] = ("outline", "profile", "pipe_diameter", "rosette_diameter", "thickness",
                             "edge_thickness", "plateau_width")
OUTLINES: tuple[str, ...] = ("round", "hex")
PROFILES: tuple[str, ...] = ("flat", "chamfer", "rounded")
#: points of the quarter-ellipse of the rounded profile (geometry convention, not an engineering value)
ROUNDED_POINTS = 16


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


def choice(pid: str) -> str:
    return str(PARAMETERS[pid]["value"])


def tolerance(pid: str) -> float:
    return float(PARAMETERS[pid].get("tolerance", 0.0))


@dataclass(frozen=True)
class SnapDims:
    """In-plane cantilever snap (REQ-005). One half: hook on the +X split face
    (protrudes to −Y), window on the −X split face for the other half's hook."""
    x_mm: float                  # hook / window centre distance from the axis
    beam_t_mm: float
    beam_len_mm: float
    height_mm: float
    barb_depth_mm: float
    barb_len_mm: float
    clearance_mm: float
    z_clearance_mm: float
    axial_play_mm: float
    window_half_w_mm: float      # chamber half width = t/2 + barb + clearance
    window_depth_mm: float       # chamber end from the split plane = beam_len + clearance
    shoulder_y_mm: float         # catch shoulder = beam_len − barb_len − play
    roof_apex_z_mm: float        # top of the 45° window roof
    catch_mm: float              # barb overlap with the shoulder = barb − clearance
    deflection_mm: float         # beam deflection while the barb passes the channel
    strain: float                # 1.5·t·δ / L², L = beam_len − barb_len


@dataclass(frozen=True)
class Dimensions:
    outline: str
    profile: str
    R_mm: float                  # round: radius; hex: apothem (across flats / 2)
    split_r_mm: float            # outline extent along the split line (hex: circumradius)
    hole_r_mm: float
    plateau_r_mm: float
    thickness_mm: float
    edge_thickness_mm: float
    edge_chamfer_mm: float
    bottom_chamfer_mm: float
    sections: tuple[tuple[float, float], ...]   # (s, z) outline sections, bed -> plateau
    snap: SnapDims
    max_overhang_deg: float
    max_part_size_mm: float


def outline_s(outline: str, x: float, y: float) -> float:
    """Outline "radius" of a point: distance for the circle; for the hexagon
    (vertices on ±X) the largest projection on the six apothem directions."""
    if outline == "round":
        return math.hypot(x, y)
    return max(abs(x * math.cos(math.radians(30 + 60 * k)) + y * math.sin(math.radians(30 + 60 * k)))
               for k in range(3))


def profile_sections(profile: str, R: float, r_p: float, T: float, Te: float, ch: float,
                     bc: float, n: int = ROUNDED_POINTS) -> tuple[tuple[float, float], ...]:
    """(s, z) sections from the bed to the plateau; s = outline radius / apothem."""
    base = [(R - bc, 0.0), (R, bc)]
    if profile == "flat":
        return tuple(base + [(R, T - ch), (R - ch, T)])
    if profile == "chamfer":
        return tuple(base + [(R, Te), (r_p, T)])
    if profile == "rounded":
        arc = [(r_p + (R - r_p) * math.cos(math.pi / 2 * k / n), Te + (T - Te) * math.sin(math.pi / 2 * k / n))
               for k in range(n + 1)]
        return tuple(base + arc)
    raise SpecificationError(f"profile '{profile}' must be one of {PROFILES}.")


def top_z(sections: tuple[tuple[float, float], ...], s: float) -> float:
    """Height of the front surface at outline radius ``s`` (plateau inside the last section)."""
    top = list(sections[2:])                      # from the vertical edge up to the plateau
    top_s = [q[0] for q in top]
    if s <= top_s[-1]:
        return top[-1][1]
    if s >= top_s[0]:
        return top[0][1]
    for (s0, z0), (s1, z1) in zip(top, top[1:], strict=False):
        if s1 <= s <= s0:
            return z0 if s0 == s1 else z0 + (z1 - z0) * (s0 - s) / (s0 - s1)
    return top[-1][1]


def _snap(o: str, R: float, r_h: float, sections: tuple[tuple[float, float], ...]) -> SnapDims:
    t, L, hz = value("snap_beam_thickness"), value("snap_beam_length"), value("snap_height")
    hb, bl, c = value("snap_barb_depth"), value("snap_barb_length"), value("snap_clearance")
    cz, play, wall, skin = value("snap_z_clearance"), value("snap_axial_play"), value("min_wall"), value("top_skin")
    if not 0 < c < hb:
        raise SpecificationError("snap_clearance must be > 0 and smaller than snap_barb_depth (no catch).")
    if not 0 < bl < L:
        raise SpecificationError("snap_barb_length must be > 0 and shorter than snap_beam_length.")
    w = t / 2 + hb + c
    x = r_h + wall + w
    depth = L + c
    strain = 1.5 * t * (hb - c) / (L - bl) ** 2
    if strain > value("max_snap_strain"):
        raise SpecificationError(
            f"Snap beam strain {100 * strain:.2f} % exceeds max_snap_strain — beam too short/thick."
        )
    corners = [(x - w, 0.0), (x + w, 0.0), (x - w, depth), (x + w, depth)]
    s_max = max(outline_s(o, cx, cy) for cx, cy in corners)
    if s_max + wall > R:
        raise SpecificationError(
            f"Snap window does not fit between the pipe hole and the outline: needs outline "
            f"radius ≥ {s_max + wall:.1f} mm, has {R:.1f} mm."
        )
    apex = hz + cz + w
    z_min = min(top_z(sections, outline_s(o, cx, cy)) for cx, cy in corners)
    if z_min - skin < apex:
        raise SpecificationError(
            f"Rosette too thin for the snap: {z_min:.1f} mm over the snap window, needs "
            f"{apex + skin:.1f} mm (snap window + top skin)."
        )
    return SnapDims(x_mm=x, beam_t_mm=t, beam_len_mm=L, height_mm=hz, barb_depth_mm=hb,
                    barb_len_mm=bl, clearance_mm=c, z_clearance_mm=cz, axial_play_mm=play,
                    window_half_w_mm=w, window_depth_mm=depth, shoulder_y_mm=L - bl - play,
                    roof_apex_z_mm=apex, catch_mm=hb - c, deflection_mm=hb - c, strain=strain)


def derive_dimensions(**overrides: Any) -> Dimensions:
    """Derived geometry; ``overrides`` replace look/size values (Customizer parameters only)."""
    bad = set(overrides) - set(LOOK_IDS)
    if bad:
        raise SpecificationError(f"Only look/size parameters can be overridden, not {sorted(bad)}.")

    def get(pid: str) -> Any:
        return overrides.get(pid, PARAMETERS[pid]["value"])

    o, prof = str(get("outline")), str(get("profile"))
    if o not in OUTLINES:
        raise SpecificationError(f"outline '{o}' must be one of {OUTLINES}.")
    if prof not in PROFILES:
        raise SpecificationError(f"profile '{prof}' must be one of {PROFILES}.")
    R = float(get("rosette_diameter")) / 2
    r_h = float(get("pipe_diameter")) / 2 + value("hole_clearance")
    T, Te = float(get("thickness")), float(get("edge_thickness"))
    r_p = r_h + float(get("plateau_width"))
    ch, bc = value("edge_chamfer"), value("bottom_chamfer")
    if float(get("pipe_diameter")) <= 0:
        raise SpecificationError("pipe_diameter must be positive.")
    if ch + bc + 0.4 >= T:
        raise SpecificationError("thickness is too small for the edge chamfers.")
    if float(get("plateau_width")) < ch:
        raise SpecificationError("plateau_width must be ≥ edge_chamfer (room for the hole chamfer).")
    if prof != "flat" and not bc + 0.4 <= Te < T:
        raise SpecificationError("edge_thickness must be ≥ bottom chamfer + 0.4 mm and < thickness.")
    if r_p + 2 * ch > R:
        raise SpecificationError("Rosette diameter too small for the pipe hole and the plateau.")
    sections = profile_sections(prof, R, r_p, T, Te, ch, bc)
    split_r = R if o == "round" else 2 * R / math.sqrt(3)
    if 2 * split_r > value("max_part_size"):
        raise SpecificationError(f"Rosette ({2 * split_r:.1f} mm) exceeds max_part_size.")
    snap = _snap(o, R, r_h, sections)
    return Dimensions(outline=o, profile=prof, R_mm=R, split_r_mm=split_r, hole_r_mm=r_h,
                      plateau_r_mm=r_p, thickness_mm=T, edge_thickness_mm=Te, edge_chamfer_mm=ch,
                      bottom_chamfer_mm=bc, sections=sections, snap=snap,
                      max_overhang_deg=value("max_overhang_angle_deg"),
                      max_part_size_mm=value("max_part_size"))


def check_engineering_preconditions() -> None:
    for o in OUTLINES:
        for prof in PROFILES:
            derive_dimensions(outline=o, profile=prof)
