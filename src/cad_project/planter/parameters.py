"""Single source of truth for the self-watering planter system (v3).

All numeric values come from ``specs/planter/parameters.yaml``. The
planter is a *generic system*: the construction rules (``parameters``)
are fixed and each named ``variant`` only chooses the outer diameter, the
assembled height and the decorative pattern. :func:`derive_dimensions`
derives everything else and keeps two strictly separate groups:

* :class:`FunctionalDimensions` — reservoir interior, seat, insert, smooth
  funnel floor, the single wick column, fill tube. Depends **only** on outer diameter and
  height, never on the pattern (so the insert fits every pattern).
* :class:`DecorDimensions` — the pattern's relief in the decor zone
  (``decor_zone_depth`` outside the functional wall).

It also runs the engineering preconditions and raises
:class:`SpecificationError` instead of "fixing" an infeasible variant. See
``specs/planter/decisions.md`` ("v3.0.0") for the derivation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from cad_project.parameters import SpecificationError
from cad_project.planter.forms import (
    FORM_CYLINDER,
    FORM_PETAL_CROWN,
    FORM_ROSE,
    FORM_ROSE_BLOOM,
    BowlDimensions,
    FormSpec,
    PetalDimensions,
    derive_bowl,
    derive_petal,
    parse_form,
)
from cad_project.planter.patterns import PATTERNS, TextureSpec
from cad_project.planter.rose_bloom import RoseBloomDimensions, derive_rose_bloom

TEXTURE_SMOOTH = "smooth"
TEXTURE_SPIRAL_RIBS = "spiral_ribs"
TEXTURE_TYPES = tuple(PATTERNS)


def _find_repo_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / "specs" / "planter" / "parameters.yaml").exists():
            return candidate
    raise SpecificationError(
        f"Could not locate 'specs/planter/parameters.yaml' by walking up from {start}."
    )


REPO_ROOT: Path = _find_repo_root(Path(__file__).resolve())
PARAMETERS_YAML_PATH: Path = REPO_ROOT / "specs" / "planter" / "parameters.yaml"
SPEC_MD_PATH: Path = REPO_ROOT / "specs" / "planter" / "spec.md"

_REQUIRED_PARAMETER_FIELDS = {"id", "name", "value", "unit", "tolerance", "description"}
_REQUIRED_PARAMETER_IDS = {
    "wall_thickness",
    "floor_thickness",
    "fit_clearance",
    "insert_rim_height",
    "max_overhang_angle_deg",
    "wick_column_diameter_max",
    "wick_column_diameter_min",
    "wick_column_wall_margin",
    "wick_column_floor_gap",
    "wick_column_height",
    "wick_bottom_thickness",
    "wick_bottom_slot_width",
    "wick_bottom_slot_pitch",
    "wick_slot_width",
    "wick_slot_height",
    "wick_slot_count",
    "fill_tube_inner_diameter",
    "fill_tube_wall_margin",
    "fill_tube_mouth_chamfer",
    "funnel_radial_slope_deg",
    "floor_slot_count",
    "floor_slot_width",
    "floor_slot_length",
    "floor_slot_inner_offset",
    "edge_chamfer",
    "texture_band_height",
    "grip_notch_width",
    "grip_notch_depth",
    "label_text_height",
    "label_emboss_height",
    "min_soil_depth",
    "outer_diameter_min",
    "outer_diameter_max",
    "height_min",
    "height_max",
    "printer_bed_size",
    "decor_zone_depth",
    "outer_diameter_tolerance",
    "height_tolerance",
    "material_density",
}
_REQUIRED_VARIANT_FIELDS = {"id", "description", "outer_diameter", "height", "texture"}


@dataclass(frozen=True)
class Parameter:
    id: str
    name: str
    value: float
    unit: str
    tolerance: float
    description: str


@dataclass(frozen=True)
class Variant:
    id: str
    description: str
    outer_diameter_mm: float
    height_mm: float
    texture: TextureSpec
    form: FormSpec = FormSpec()


def _parse_texture(raw: Any, source: str, variant_id: str) -> TextureSpec:
    if not isinstance(raw, dict) or "type" not in raw:
        raise SpecificationError(
            f"{source}: variant '{variant_id}' texture must be a mapping with a 'type' key."
        )
    tex_type = raw["type"]
    if tex_type not in TEXTURE_TYPES:
        raise SpecificationError(
            f"{source}: variant '{variant_id}' has unknown texture type '{tex_type}'. "
            f"Known types: {list(TEXTURE_TYPES)}."
        )
    if not PATTERNS[tex_type].has_relief:
        return TextureSpec(type=tex_type)
    missing = {"depth", "count", "twist_deg"} - raw.keys()
    if missing:
        raise SpecificationError(
            f"{source}: variant '{variant_id}' texture '{tex_type}' is missing field(s) "
            f"{sorted(missing)}. Refusing to guess texture values."
        )
    return TextureSpec(
        type=tex_type,
        depth_mm=float(raw["depth"]),
        count=int(raw["count"]),
        twist_deg=float(raw["twist_deg"]),
    )


def _validate_raw_document(doc: Any, source: str) -> None:
    if not isinstance(doc, dict):
        raise SpecificationError(f"{source}: expected a YAML mapping at the top level.")
    for key in ("project", "parameters", "variants", "default_variant"):
        if key not in doc:
            raise SpecificationError(f"{source}: missing top-level key '{key}'.")
    if not isinstance(doc["parameters"], list) or not doc["parameters"]:
        raise SpecificationError(f"{source}: 'parameters' must be a non-empty list.")

    seen_ids: set[str] = set()
    for entry in doc["parameters"]:
        if not isinstance(entry, dict):
            raise SpecificationError(f"{source}: each parameter entry must be a mapping.")
        missing = _REQUIRED_PARAMETER_FIELDS - entry.keys()
        if missing:
            raise SpecificationError(
                f"{source}: parameter entry {entry!r} is missing required field(s): "
                f"{sorted(missing)}."
            )
        seen_ids.add(entry["id"])
    missing_ids = _REQUIRED_PARAMETER_IDS - seen_ids
    if missing_ids:
        raise SpecificationError(
            f"{source}: specification is missing required parameter id(s): "
            f"{sorted(missing_ids)}. Refusing to guess values for missing "
            "engineering parameters."
        )

    if not isinstance(doc["variants"], list) or not doc["variants"]:
        raise SpecificationError(f"{source}: 'variants' must be a non-empty list.")
    variant_ids: set[str] = set()
    for entry in doc["variants"]:
        if not isinstance(entry, dict):
            raise SpecificationError(f"{source}: each variant entry must be a mapping.")
        missing = _REQUIRED_VARIANT_FIELDS - entry.keys()
        if missing:
            raise SpecificationError(
                f"{source}: variant entry {entry.get('id')!r} is missing required field(s): "
                f"{sorted(missing)}."
            )
        if entry["id"] in variant_ids:
            raise SpecificationError(f"{source}: duplicate variant id '{entry['id']}'.")
        variant_ids.add(entry["id"])
        _parse_texture(entry["texture"], source, entry["id"])
        parse_form(entry.get("form"), source, entry["id"])
    if doc["default_variant"] not in variant_ids:
        raise SpecificationError(
            f"{source}: default_variant '{doc['default_variant']}' is not one of the "
            f"declared variants {sorted(variant_ids)}."
        )


def _load_yaml_document(text: str, source: str) -> dict[str, Any]:
    try:
        doc = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise SpecificationError(f"{source}: invalid YAML ({exc}).") from exc
    _validate_raw_document(doc, source)
    return doc


def load_parameters_yaml(path: Path = PARAMETERS_YAML_PATH) -> dict[str, Any]:
    if not path.exists():
        raise SpecificationError(f"Machine parameter source not found: {path}")
    return _load_yaml_document(path.read_text(encoding="utf-8"), str(path))


def load_spec_md_parameters(path: Path = SPEC_MD_PATH) -> dict[str, Any]:
    if not path.exists():
        raise SpecificationError(f"Human-readable specification not found: {path}")
    text = path.read_text(encoding="utf-8")
    fence = "```yaml"
    start = text.find(fence)
    if start == -1:
        raise SpecificationError(
            f"{path}: could not find a fenced ```yaml block with the machine parameter mirror."
        )
    start += len(fence)
    end = text.find("```", start)
    if end == -1:
        raise SpecificationError(f"{path}: fenced ```yaml block is not closed.")
    return _load_yaml_document(text[start:end], f"{path} (fenced yaml block)")


def _parameters_by_id(doc: dict[str, Any]) -> dict[str, Parameter]:
    return {
        entry["id"]: Parameter(
            id=entry["id"],
            name=entry["name"],
            value=float(entry["value"]),
            unit=entry["unit"],
            tolerance=float(entry["tolerance"]),
            description=str(entry["description"]).strip(),
        )
        for entry in doc["parameters"]
    }


def _variants_by_id(doc: dict[str, Any], source: str) -> dict[str, Variant]:
    return {
        entry["id"]: Variant(
            id=entry["id"],
            description=str(entry["description"]),
            outer_diameter_mm=float(entry["outer_diameter"]),
            height_mm=float(entry["height"]),
            texture=_parse_texture(entry["texture"], source, entry["id"]),
            form=parse_form(entry.get("form"), source, entry["id"]),
        )
        for entry in doc["variants"]
    }


_DOCUMENT: dict[str, Any] = load_parameters_yaml()
_PARAMETERS: dict[str, Parameter] = _parameters_by_id(_DOCUMENT)
_VARIANTS: dict[str, Variant] = _variants_by_id(_DOCUMENT, str(PARAMETERS_YAML_PATH))

PROJECT_NAME: str = _DOCUMENT["project"]["name"]
MODEL_ID: str = _DOCUMENT["project"]["model_id"]
SPEC_VERSION: str = _DOCUMENT["project"]["spec_version"]
UNITS: str = _DOCUMENT["project"]["units"]
DEFAULT_VARIANT: str = _DOCUMENT["default_variant"]

WALL_THICKNESS_MM: float = _PARAMETERS["wall_thickness"].value
FLOOR_THICKNESS_MM: float = _PARAMETERS["floor_thickness"].value
FIT_CLEARANCE_MM: float = _PARAMETERS["fit_clearance"].value
INSERT_RIM_HEIGHT_MM: float = _PARAMETERS["insert_rim_height"].value
MAX_OVERHANG_ANGLE_DEG: float = _PARAMETERS["max_overhang_angle_deg"].value
WICK_COLUMN_DIAMETER_MAX_MM: float = _PARAMETERS["wick_column_diameter_max"].value
WICK_COLUMN_DIAMETER_MIN_MM: float = _PARAMETERS["wick_column_diameter_min"].value
WICK_COLUMN_WALL_MARGIN_MM: float = _PARAMETERS["wick_column_wall_margin"].value
WICK_COLUMN_FLOOR_GAP_MM: float = _PARAMETERS["wick_column_floor_gap"].value
WICK_COLUMN_HEIGHT_MM: float = _PARAMETERS["wick_column_height"].value
WICK_BOTTOM_THICKNESS_MM: float = _PARAMETERS["wick_bottom_thickness"].value
WICK_BOTTOM_SLOT_WIDTH_MM: float = _PARAMETERS["wick_bottom_slot_width"].value
WICK_BOTTOM_SLOT_PITCH_MM: float = _PARAMETERS["wick_bottom_slot_pitch"].value
WICK_SLOT_WIDTH_MM: float = _PARAMETERS["wick_slot_width"].value
WICK_SLOT_HEIGHT_MM: float = _PARAMETERS["wick_slot_height"].value
WICK_SLOT_COUNT: int = int(_PARAMETERS["wick_slot_count"].value)
FILL_TUBE_INNER_DIAMETER_MM: float = _PARAMETERS["fill_tube_inner_diameter"].value
FILL_TUBE_WALL_MARGIN_MM: float = _PARAMETERS["fill_tube_wall_margin"].value
FILL_TUBE_MOUTH_CHAMFER_MM: float = _PARAMETERS["fill_tube_mouth_chamfer"].value
FLOOR_SLOT_WIDTH_MM: float = _PARAMETERS["floor_slot_width"].value
FLOOR_SLOT_LENGTH_MM: float = _PARAMETERS["floor_slot_length"].value
FLOOR_SLOT_INNER_OFFSET_MM: float = _PARAMETERS["floor_slot_inner_offset"].value
FUNNEL_RADIAL_SLOPE_DEG: float = _PARAMETERS["funnel_radial_slope_deg"].value
FLOOR_SLOT_COUNT: int = int(_PARAMETERS["floor_slot_count"].value)
EDGE_CHAMFER_MM: float = _PARAMETERS["edge_chamfer"].value
TEXTURE_BAND_HEIGHT_MM: float = _PARAMETERS["texture_band_height"].value
GRIP_NOTCH_WIDTH_MM: float = _PARAMETERS["grip_notch_width"].value
GRIP_NOTCH_DEPTH_MM: float = _PARAMETERS["grip_notch_depth"].value
LABEL_TEXT_HEIGHT_MM: float = _PARAMETERS["label_text_height"].value
LABEL_EMBOSS_HEIGHT_MM: float = _PARAMETERS["label_emboss_height"].value
MIN_SOIL_DEPTH_MM: float = _PARAMETERS["min_soil_depth"].value
OUTER_DIAMETER_MIN_MM: float = _PARAMETERS["outer_diameter_min"].value
OUTER_DIAMETER_MAX_MM: float = _PARAMETERS["outer_diameter_max"].value
HEIGHT_MIN_MM: float = _PARAMETERS["height_min"].value
HEIGHT_MAX_MM: float = _PARAMETERS["height_max"].value
PRINTER_BED_SIZE_MM: float = _PARAMETERS["printer_bed_size"].value
DECOR_ZONE_DEPTH_MM: float = _PARAMETERS["decor_zone_depth"].value
MATERIAL_DENSITY_KG_MM3: float = _PARAMETERS["material_density"].value



def tolerance_for(parameter_id: str) -> float:
    try:
        return _PARAMETERS[parameter_id].tolerance
    except KeyError as exc:
        raise SpecificationError(
            f"Unknown parameter id '{parameter_id}'. Known ids: {sorted(_PARAMETERS)}."
        ) from exc


def all_parameters() -> dict[str, Parameter]:
    return dict(_PARAMETERS)


def variant_ids() -> list[str]:
    return list(_VARIANTS)


def get_variant(variant_id: str | None = None) -> Variant:
    key = DEFAULT_VARIANT if variant_id is None else variant_id
    try:
        return _VARIANTS[key]
    except KeyError as exc:
        raise SpecificationError(
            f"Unknown planter variant '{key}'. Declared variants: {sorted(_VARIANTS)} "
            "(add new ones to specs/planter/parameters.yaml)."
        ) from exc


@dataclass(frozen=True)
class FunctionalDimensions:
    """Pattern-independent geometry (reservoir interior, insert, floor, tube).

    Radii from the common vertical axis; Z from the reservoir bottom in the
    assembled position. Formulas: specs/planter/decisions.md ("v3.0.0").
    """

    outer_diameter_mm: float
    height_mm: float
    reservoir_height_mm: float
    wall_outer_radius_mm: float
    reservoir_inner_radius_mm: float
    seat_radius_mm: float
    insert_outer_radius_mm: float
    insert_inner_radius_mm: float
    z_seat_start_mm: float
    wick_column_radius_mm: float
    wick_column_centers_mm: tuple[tuple[float, float], ...]
    z_column_bottom_mm: float
    z_cup_bottom_mm: float
    """Height of the funnel underside where it meets the wick column (= nominal water level)."""
    funnel_slope_deg: float
    """Slope of the funnel cone — smooth on both sides (REQ-021)."""
    funnel_top_slope_deg: float
    """Slope of the soil-side cone (= funnel_slope_deg, parallel to the underside)."""
    z_funnel_top_at_column_mm: float
    """Height of the soil-side surface where it meets the wick column."""
    floor_vertical_thickness_mm: float
    """Vertical funnel thickness (normal thickness = w)."""
    floor_outer_rise_mm: float
    floor_inner_rise_mm: float
    z_floor_top_max_mm: float
    soil_depth_mm: float
    fill_tube_center_radius_mm: float
    fill_tube_outer_radius_mm: float


@dataclass(frozen=True)
class DecorDimensions:
    """The decorative pattern's relief inside the decor zone."""

    texture: TextureSpec
    zone_inner_radius_mm: float
    relief_base_radius_mm: float
    relief_z_mm: tuple[float, float]
    helix_angle_deg: float


@dataclass(frozen=True)
class PlanterDimensions:
    variant: Variant
    functional: FunctionalDimensions
    decor: DecorDimensions
    bowl: BowlDimensions | PetalDimensions | RoseBloomDimensions | None = None
    """Set for the freeform reservoir forms ``organic_bowl`` / ``petal_crown`` (see forms.py)."""


def derive_dimensions(variant: Variant) -> PlanterDimensions:
    """Derive all dimensions of ``variant`` and check engineering preconditions.

    Raises :class:`SpecificationError` for an infeasible variant — it never
    adjusts a value to make the variant fit.
    """
    d = variant.outer_diameter_mm
    h = variant.height_mm
    tex = variant.texture
    w = WALL_THICKNESS_MM

    if not OUTER_DIAMETER_MIN_MM <= d <= OUTER_DIAMETER_MAX_MM:
        raise SpecificationError(
            f"Variant '{variant.id}': outer_diameter {d} mm is outside the allowed range "
            f"[{OUTER_DIAMETER_MIN_MM}, {OUTER_DIAMETER_MAX_MM}] mm."
        )
    if d > PRINTER_BED_SIZE_MM:
        raise SpecificationError(
            f"Variant '{variant.id}': outer_diameter {d} mm does not fit the "
            f"{PRINTER_BED_SIZE_MM} mm printer bed."
        )
    if not HEIGHT_MIN_MM <= h <= HEIGHT_MAX_MM:
        raise SpecificationError(
            f"Variant '{variant.id}': height {h} mm is outside the allowed range "
            f"[{HEIGHT_MIN_MM}, {HEIGHT_MAX_MM}] mm."
        )
    if WICK_COLUMN_HEIGHT_MM - 2 * w < WICK_SLOT_HEIGHT_MM:
        raise SpecificationError(
            f"wick_slot_height ({WICK_SLOT_HEIGHT_MM} mm) must leave at least "
            f"wall_thickness above and below it in wick_column_height ({WICK_COLUMN_HEIGHT_MM} mm)."
        )
    if WICK_BOTTOM_SLOT_WIDTH_MM >= WICK_BOTTOM_SLOT_PITCH_MM:
        raise SpecificationError(
            f"wick_bottom_slot_width ({WICK_BOTTOM_SLOT_WIDTH_MM} mm) must be smaller than "
            f"wick_bottom_slot_pitch ({WICK_BOTTOM_SLOT_PITCH_MM} mm)."
        )
    if WICK_BOTTOM_THICKNESS_MM >= (WICK_COLUMN_HEIGHT_MM - WICK_SLOT_HEIGHT_MM) / 2:
        raise SpecificationError(
            f"wick_bottom_thickness ({WICK_BOTTOM_THICKNESS_MM} mm) would reach the side "
            "wick slots."
        )
    if LABEL_EMBOSS_HEIGHT_MM >= WICK_COLUMN_FLOOR_GAP_MM:
        raise SpecificationError(
            f"label_emboss_height ({LABEL_EMBOSS_HEIGHT_MM} mm) must be smaller than "
            f"wick_column_floor_gap ({WICK_COLUMN_FLOOR_GAP_MM} mm)."
        )
    if GRIP_NOTCH_DEPTH_MM >= INSERT_RIM_HEIGHT_MM:
        raise SpecificationError(
            f"grip_notch_depth ({GRIP_NOTCH_DEPTH_MM} mm) must be smaller than "
            f"insert_rim_height ({INSERT_RIM_HEIGHT_MM} mm)."
        )
    if WICK_COLUMN_DIAMETER_MIN_MM / 2 - w <= 0:
        raise SpecificationError(
            f"wick_column_diameter_min ({WICK_COLUMN_DIAMETER_MIN_MM} mm) leaves no bore for "
            f"soil with wall_thickness {w} mm."
        )

    # ---- functional (pattern-independent) ---------------------------------
    reservoir_height = h - INSERT_RIM_HEIGHT_MM
    r_wall = d / 2 - DECOR_ZONE_DEPTH_MM
    r_res_in = r_wall - w
    r_seat = r_res_in + w / 2
    r_ins = r_res_in - FIT_CLEARANCE_MM
    r_ins_in = r_ins - w
    z_seat_start = reservoir_height - (r_seat - r_ins)

    tube_bore_r = FILL_TUBE_INNER_DIAMETER_MM / 2
    tube_outer_r = tube_bore_r + w
    tube_center = r_ins_in - FILL_TUBE_WALL_MARGIN_MM - tube_bore_r
    if tube_center + tube_outer_r >= r_ins:
        raise SpecificationError(
            f"Variant '{variant.id}': the fill tube (outer radius {tube_outer_r} mm) would "
            "break through the insert's outer wall."
        )

    # The single wick column scales with the pot (REQ-017): as wide as the
    # fill tube allows (keeping wick_column_wall_margin), capped at the max.
    r_fit = tube_center - tube_outer_r - WICK_COLUMN_WALL_MARGIN_MM
    r_col = min(WICK_COLUMN_DIAMETER_MAX_MM / 2, r_fit)
    if r_col < WICK_COLUMN_DIAMETER_MIN_MM / 2:
        raise SpecificationError(
            f"Variant '{variant.id}': only Ø{2 * r_fit:.1f} mm of wick column fits next to the "
            f"fill tube, below wick_column_diameter_min ({WICK_COLUMN_DIAMETER_MIN_MM} mm) — "
            "the variant is too small."
        )
    if not 0 < FUNNEL_RADIAL_SLOPE_DEG < MAX_OVERHANG_ANGLE_DEG:
        raise SpecificationError(
            f"funnel_radial_slope_deg ({FUNNEL_RADIAL_SLOPE_DEG}) must be in "
            f"(0, {MAX_OVERHANG_ANGLE_DEG}) deg."
        )
    if FLOOR_SLOT_COUNT < 1:
        raise SpecificationError(f"floor_slot_count ({FLOOR_SLOT_COUNT}) must be >= 1.")
    centers: tuple[tuple[float, float], ...] = ((0.0, 0.0),)
    z_col_bottom = FLOOR_THICKNESS_MM + WICK_COLUMN_FLOOR_GAP_MM
    z_cup_bottom = z_col_bottom + WICK_COLUMN_HEIGHT_MM
    # Smooth cone on both sides (REQ-021): underside rises from the column top
    # with the funnel slope; soil side parallel, normal thickness w above it.
    slope = math.tan(math.radians(FUNNEL_RADIAL_SLOPE_DEG))
    t_vertical = w / math.cos(math.radians(FUNNEL_RADIAL_SLOPE_DEG))
    z_top_at_col = z_cup_bottom + t_vertical
    outer_rise = slope * (r_ins - r_col)
    inner_rise = t_vertical + slope * (r_ins_in - r_col)
    z_floor_top = z_cup_bottom + inner_rise
    soil_depth = h - z_floor_top

    if z_cup_bottom + outer_rise >= z_seat_start:
        raise SpecificationError(f"Variant '{variant.id}': reservoir too short for the insert.")
    if soil_depth < MIN_SOIL_DEPTH_MM:
        min_height = h + (MIN_SOIL_DEPTH_MM - soil_depth)
        raise SpecificationError(
            f"Variant '{variant.id}': too short — soil depth above the floor cups would be "
            f"{soil_depth:.2f} mm, below min_soil_depth ({MIN_SOIL_DEPTH_MM} mm). Increase "
            f"height to at least {min_height:.1f} mm."
        )

    functional = FunctionalDimensions(
        outer_diameter_mm=d,
        height_mm=h,
        reservoir_height_mm=reservoir_height,
        wall_outer_radius_mm=r_wall,
        reservoir_inner_radius_mm=r_res_in,
        seat_radius_mm=r_seat,
        insert_outer_radius_mm=r_ins,
        insert_inner_radius_mm=r_ins_in,
        z_seat_start_mm=z_seat_start,
        wick_column_radius_mm=r_col,
        wick_column_centers_mm=centers,
        z_column_bottom_mm=z_col_bottom,
        z_cup_bottom_mm=z_cup_bottom,
        funnel_slope_deg=FUNNEL_RADIAL_SLOPE_DEG,
        funnel_top_slope_deg=FUNNEL_RADIAL_SLOPE_DEG,
        z_funnel_top_at_column_mm=z_top_at_col,
        floor_vertical_thickness_mm=t_vertical,
        floor_outer_rise_mm=outer_rise,
        floor_inner_rise_mm=inner_rise,
        z_floor_top_max_mm=z_floor_top,
        soil_depth_mm=soil_depth,
        fill_tube_center_radius_mm=tube_center,
        fill_tube_outer_radius_mm=tube_outer_r,
    )

    # ---- decorative (pattern module, decor zone only) ---------------------
    pattern = PATTERNS[tex.type]
    z0 = TEXTURE_BAND_HEIGHT_MM
    z1 = reservoir_height - TEXTURE_BAND_HEIGHT_MM - tex.depth_mm
    helix = 0.0
    if pattern.has_relief:
        if not 0 < tex.depth_mm <= DECOR_ZONE_DEPTH_MM:
            raise SpecificationError(
                f"Variant '{variant.id}': pattern depth {tex.depth_mm} mm must be in "
                f"(0, {DECOR_ZONE_DEPTH_MM}] mm (decor_zone_depth)."
            )
        if z1 - z0 <= 0:
            raise SpecificationError(
                f"Variant '{variant.id}': no height left for the pattern between the bands."
            )
        helix = pattern.check(
            tex, variant.id, d / 2 - tex.depth_mm, z1 - z0, MAX_OVERHANG_ANGLE_DEG
        )
    decor = DecorDimensions(
        texture=tex,
        zone_inner_radius_mm=r_wall,
        relief_base_radius_mm=d / 2 - tex.depth_mm,
        relief_z_mm=(z0, z1) if pattern.has_relief else (0.0, 0.0),
        helix_angle_deg=helix,
    )
    bowl = None
    if variant.form.type != FORM_CYLINDER:
        if pattern.has_relief:
            raise SpecificationError(
                f"Variant '{variant.id}': decorative pattern modules apply to the cylinder form "
                "only — the freeform forms carry their own surface (use texture smooth)."
            )
        derive: Any = (derive_petal if variant.form.type in (FORM_PETAL_CROWN, FORM_ROSE)
                       else derive_rose_bloom if variant.form.type == FORM_ROSE_BLOOM else derive_bowl)
        bowl = derive(
            variant.form,
            functional,
            variant_id=variant.id,
            floor_thickness=FLOOR_THICKNESS_MM,
            fit_clearance=FIT_CLEARANCE_MM,
            max_overhang_deg=MAX_OVERHANG_ANGLE_DEG,
            max_diameter=OUTER_DIAMETER_MAX_MM,
            bed_size=PRINTER_BED_SIZE_MM,
        )
    return PlanterDimensions(variant=variant, functional=functional, decor=decor, bowl=bowl)


def check_engineering_preconditions(variant_id: str | None = None) -> PlanterDimensions:
    """Convenience wrapper mirroring the other models' API."""
    return derive_dimensions(get_variant(variant_id))
