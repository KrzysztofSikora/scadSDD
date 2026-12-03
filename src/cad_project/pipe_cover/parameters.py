"""Single source of truth for "Zaślepka rury — dzielona rozeta" — loads specs/pipe-cover/parameters.yaml.

Every numeric value comes from the YAML; :func:`derive_dimensions` turns
them into the derived geometry and refuses (``SpecificationError``) any
combination that cannot be built — it never "fixes" values.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from cad_project.parameters import SpecificationError

REPO_ROOT = Path(__file__).resolve().parents[3]
PARAMETERS_YAML_PATH = REPO_ROOT / "specs" / "pipe-cover" / "parameters.yaml"
SPEC_MD_PATH = REPO_ROOT / "specs" / "pipe-cover" / "spec.md"

_REQUIRED_PARAMETER_IDS: set[str] = {
    "outer_diameter", "height_at_hole", "height_at_edge", "hex_across_flats",
    "hex_clearance", "snap_radius", "snap_tongue_length", "snap_tongue_thickness",
    "snap_tongue_height", "snap_hook_depth", "snap_clearance", "min_roof_cover",
    "max_overhang_angle_deg", "bed_size",
}

#: Hook shape (proportions of the snap, not engineering values): entry ramp
#: length, flat crest length and retaining-face angle — see spec.md §4.
HOOK_RAMP_MM = 2.0
HOOK_CREST_MM = 0.4
HOOK_RETAIN_DEG = 60.0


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
class Dimensions:
    outer_radius_mm: float
    height_at_hole_mm: float
    height_at_edge_mm: float
    hole_across_flats_mm: float
    hole_circumradius_mm: float
    snap_radius_mm: float
    tongue_length_mm: float
    tongue_thickness_mm: float
    tongue_height_mm: float
    hook_depth_mm: float
    snap_clearance_mm: float
    slot_roof_top_mm: float
    min_roof_cover_mm: float
    max_overhang_deg: float
    bed_size_mm: float

    def front_height(self, r: float) -> float:
        """Height of the front (cone) surface at radius ``r``."""
        if r <= self.hole_circumradius_mm:
            return self.height_at_hole_mm
        t = (r - self.hole_circumradius_mm) / (self.outer_radius_mm - self.hole_circumradius_mm)
        return self.height_at_hole_mm + t * (self.height_at_edge_mm - self.height_at_hole_mm)

    @property
    def tongue_outer_y_mm(self) -> float:
        """Y of the tongue side carrying the hook (towards the outer edge)."""
        return self.snap_radius_mm + self.tongue_thickness_mm / 2

    @property
    def slot_y_range_mm(self) -> tuple[float, float]:
        """|Y| range of the slot channel (for the other half's tongue)."""
        c = self.snap_clearance_mm
        return (self.snap_radius_mm - self.tongue_thickness_mm / 2 - c - self.hook_depth_mm,
                self.tongue_outer_y_mm + c)

    @property
    def notch_y_range_mm(self) -> tuple[float, float]:
        c = self.snap_clearance_mm
        return (self.tongue_outer_y_mm, self.tongue_outer_y_mm + self.hook_depth_mm + c)


def _roof_top(width: float, top: float) -> float:
    return top + width / 2  # 45° gable over a channel of this width


def derive_dimensions() -> Dimensions:
    if not _DOCUMENT.get("parameters"):
        raise SpecificationError("specs/pipe-cover/parameters.yaml has no parameters.")
    R = value("outer_diameter") / 2
    hh, he = value("height_at_hole"), value("height_at_edge")
    F = value("hex_across_flats") + 2 * value("hex_clearance")
    Rc = F / math.sqrt(3)
    if not 0 < he < hh:
        raise SpecificationError(f"height_at_edge {he} must be > 0 and < height_at_hole {hh}.")
    if Rc >= R:
        raise SpecificationError(f"Hex hole (circumradius {Rc:.2f}) does not fit in Ø{2 * R}.")
    c, d = value("snap_clearance"), value("snap_hook_depth")
    if d <= c:
        raise SpecificationError(
            f"snap_hook_depth {d} <= snap_clearance {c}: the hook would not retain anything."
        )
    t, L, H = value("snap_tongue_thickness"), value("snap_tongue_length"), value("snap_tongue_height")
    rs = value("snap_radius")
    tmp = Dimensions(R, hh, he, F, Rc, rs, L, t, H, d, c, 0.0, value("min_roof_cover"),
                     value("max_overhang_angle_deg"), value("bed_size"))
    lo, hi = tmp.slot_y_range_mm
    if lo <= Rc:
        raise SpecificationError(
            f"Snap slot (inner |Y| {lo:.2f}) cuts into the hex hole (corner at {Rc:.2f}); "
            "snap_radius too small."
        )
    far = math.hypot(L + c, tmp.notch_y_range_mm[1] + c)
    if far >= R:
        raise SpecificationError(f"Snap reaches r={far:.2f} >= outer radius {R}.")
    roof = max(_roof_top(hi - lo, H + c), _roof_top(tmp.notch_y_range_mm[1] - tmp.notch_y_range_mm[0] + c, H + c))
    cover = tmp.front_height(far) - roof
    if cover < tmp.min_roof_cover_mm - 1e-9:
        raise SpecificationError(
            f"Material over the snap slot is {cover:.2f} mm < min_roof_cover "
            f"{tmp.min_roof_cover_mm} mm — lower the snap or move it inwards."
        )
    if tmp.bed_size_mm < 2 * R:
        raise SpecificationError("Rosette does not fit the printer bed.")
    return Dimensions(R, hh, he, F, Rc, rs, L, t, H, d, c, roof, tmp.min_roof_cover_mm,
                      tmp.max_overhang_deg, tmp.bed_size_mm)


def check_engineering_preconditions() -> None:
    derive_dimensions()
