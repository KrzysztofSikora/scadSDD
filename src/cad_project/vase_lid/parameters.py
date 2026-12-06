"""Single source of truth for "Pokrywka do szklanego wazonu z plexi" — loads specs/vase-lid/parameters.yaml.

:func:`derive_dimensions` turns the YAML values into the derived geometry and
refuses (``SpecificationError``) every combination that cannot be built,
printed or fitted to the vase — it never adjusts a value (spec.md, Reguły).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from cad_project.parameters import SpecificationError

REPO_ROOT = Path(__file__).resolve().parents[3]
PARAMETERS_YAML_PATH = REPO_ROOT / "specs" / "vase-lid" / "parameters.yaml"
SPEC_MD_PATH = REPO_ROOT / "specs" / "vase-lid" / "spec.md"

_REQUIRED_PARAMETER_IDS: set[str] = {
    "vase_outer_diameter", "vase_wall_thickness", "flange_width", "collar_depth", "plexi_thickness",
    "plate_thickness", "collar_clearance", "collar_wall", "top_edge_chamfer", "collar_tip_chamfer",
    "rib_count", "rib_width", "rib_thickness", "rib_slot_width", "rib_interference",
    "vase_radial_tolerance", "rib_contact_flat", "plexi_glue_overlap", "plexi_edge_clearance",
    "max_rib_strain", "max_overhang_angle_deg", "max_part_size",
}
#: margin between the rib bump and the plate (rule 7) — geometry convention, not an engineering value
_BUMP_ROOT_MARGIN_MM = 1.0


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
    """Spring tongue in the collar (REQ-003): rooted in the plate, free at the collar tip."""
    count: int
    width_mm: float               # tangential, between the slots
    thickness_mm: float           # radial (bending direction)
    slot_mm: float
    bump_r_mm: float              # outer radius of the bump contact face
    bump_height_mm: float         # radial protrusion of the bump from the collar face
    contact_flat_mm: float
    lever_mm: float               # plate → centre of the contact face
    deflection_min_mm: float      # largest vase (r + tolerance)
    deflection_max_mm: float      # smallest vase (r − tolerance)
    strain: float                 # 1.5·t·δmax / a²


@dataclass(frozen=True)
class Dimensions:
    R_mm: float                   # outer radius of the lid = vase outer radius
    vase_inner_r_mm: float
    opening_r_mm: float
    plate_mm: float
    collar_outer_r_mm: float
    collar_inner_r_mm: float
    collar_depth_mm: float
    height_mm: float              # plate + collar
    top_chamfer_mm: float
    tip_chamfer_mm: float
    plexi_thickness_mm: float
    plexi_min_d_mm: float
    plexi_max_d_mm: float
    plexi_recommended_d_mm: float
    rib: RibDims
    max_overhang_deg: float
    max_part_size_mm: float


def derive_dimensions(**overrides: float) -> Dimensions:
    """Derived geometry; ``overrides`` (parameter id → value) exist to test the refusal rules."""
    unknown = set(overrides) - set(PARAMETERS)
    if unknown:
        raise SpecificationError(f"Unknown parameter id(s) {sorted(unknown)}.")

    def value(pid: str) -> float:
        return float(overrides.get(pid, PARAMETERS[pid]["value"]))

    R = value("vase_outer_diameter") / 2
    wall = value("vase_wall_thickness")
    r_in = R - wall
    r_open = R - value("flange_width")
    T = value("plate_thickness")
    r_co = r_in - value("collar_clearance")
    r_ci = r_co - value("collar_wall")
    depth = value("collar_depth")
    plexi_t = value("plexi_thickness")
    if r_open >= r_ci:
        raise SpecificationError(
            f"Flange too narrow: flange_width {value('flange_width')} mm must exceed vase wall + collar_clearance "
            f"+ collar_wall = {R - r_ci:.2f} mm so the opening lies inside the collar.")
    if depth < plexi_t:
        raise SpecificationError(f"Collar too shallow for the plexi: collar_depth {depth} < plexi_thickness {plexi_t}.")
    d_min = 2 * (r_open + value("plexi_glue_overlap"))
    d_max = 2 * (r_ci - value("plexi_edge_clearance"))
    if d_max < d_min:
        raise SpecificationError(f"No room for the plexi: largest disc Ø{d_max:.1f} < smallest glued disc Ø{d_min:.1f}.")
    n = int(value("rib_count"))
    w, t, slot = value("rib_width"), value("rib_thickness"), value("rib_slot_width")
    if t >= value("collar_wall") or n * (w + 2 * slot) >= 2 * math.pi * r_ci or n < 3:
        raise SpecificationError(
            f"Ribs do not fit: need 3 ≤ rib_count, rib_thickness < collar_wall and rib_count × (rib_width + 2 × slot) "
            f"< collar circumference {2 * math.pi * r_ci:.1f} mm.")
    interf, tol = value("rib_interference"), value("vase_radial_tolerance")
    if interf <= tol:
        raise SpecificationError(
            f"Ribs lose grip: rib_interference {interf} must exceed vase_radial_tolerance {tol} "
            "(no contact on the largest vase).")
    bump_r = r_in + interf
    bump_h = bump_r - r_co
    flat = value("rib_contact_flat")
    tc = value("collar_tip_chamfer")
    bump_len = 2 * bump_h + flat
    if bump_len > depth - _BUMP_ROOT_MARGIN_MM:
        raise SpecificationError(
            f"Rib bump does not fit: lead-in + flat + 45° underside = {bump_len:.2f} mm > "
            f"collar_depth − {_BUMP_ROOT_MARGIN_MM} mm.")
    lever = depth - bump_h - flat / 2
    d_hi = interf + tol
    strain = 1.5 * t * d_hi / lever ** 2
    if strain > value("max_rib_strain"):
        raise SpecificationError(
            f"Rib strain {100 * strain:.2f} % > max_rib_strain {100 * value('max_rib_strain'):.1f} % "
            f"(δ = {d_hi:.2f} mm, a = {lever:.2f} mm, t = {t} mm).")
    rib = RibDims(n, w, t, slot, bump_r, bump_h, flat, lever, interf - tol, d_hi, strain)
    return Dimensions(
        R_mm=R, vase_inner_r_mm=r_in, opening_r_mm=r_open, plate_mm=T, collar_outer_r_mm=r_co,
        collar_inner_r_mm=r_ci, collar_depth_mm=depth, height_mm=T + depth,
        top_chamfer_mm=value("top_edge_chamfer"), tip_chamfer_mm=tc,
        plexi_thickness_mm=plexi_t, plexi_min_d_mm=d_min, plexi_max_d_mm=d_max,
        plexi_recommended_d_mm=math.floor(d_max) - 1.0, rib=rib,
        max_overhang_deg=value("max_overhang_angle_deg"), max_part_size_mm=value("max_part_size"),
    )


__all__ = ["MODEL_ID", "PARAMETERS", "SPEC_VERSION", "Dimensions", "RibDims", "check_engineering_preconditions",
           "derive_dimensions", "tolerance", "value"]
