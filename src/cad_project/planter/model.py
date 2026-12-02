"""Parametric Build123d geometry for the self-watering planter system (v3).

Exactly **two** printed parts, both returned in their assembled position
(common vertical axis, Z=0 at the reservoir's bottom face):

* **Reservoir** (outer pot = water tank) = functional shell (floor, wall,
  45 deg seat for the insert, embossed release label) ∪ decorative relief
  (pattern module from :mod:`cad_project.planter.patterns`, clipped to the
  decor zone outside the functional wall) − 45 deg edge chamfers.
* **Insert** (removable soil pot) with an **integrated floor**: many
  shallow 45 deg cups, each draining into its own short, slotted wick
  column that reaches down into the water. Built-in fill tube with a
  chamfered mouth, two finger notches in the rim.

Functional geometry never depends on the pattern (see
``FunctionalDimensions``); swapping the pattern only changes the relief.

Both parts print upright without supports — the insert stands on its wick
columns, and every downward-facing surface is inclined at most
``max_overhang_angle_deg`` (checked on the built solids by
``cad_project.planter.validation``). Building never exports or writes any
file. See ``specs/planter/spec.md`` ("Geometria") and ``decisions.md``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from build123d import (
    Align,
    Box,
    BuildPart,
    BuildSketch,
    Compound,
    Cone,
    Cylinder,
    Part,
    Plane,
    Polygon,
    Pos,
    Rot,
    Text,
    extrude,
)

from cad_project.geom_utils import revolve_profile, safe_fuse
from cad_project.parameters import SpecificationError
from cad_project.planter import parameters as p
from cad_project.planter.parameters import FunctionalDimensions, PlanterDimensions
from cad_project.planter.patterns import PATTERNS, TextureSpec

_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)
_CENTER = (Align.CENTER, Align.CENTER, Align.CENTER)
_RELIEF_INSET_MM = 0.02

RESERVOIR = "reservoir"
INSERT = "insert"
PART_NAMES = (RESERVOIR, INSERT)


@dataclass(frozen=True)
class ReservoirFeatures:
    outer_diameter_mm: float
    functional_wall_outer_diameter_mm: float
    inner_diameter_mm: float
    height_mm: float
    wall_thickness_mm: float
    floor_thickness_mm: float
    seat_chamfer_mm: float
    edge_chamfer_mm: float
    pattern: TextureSpec
    pattern_band_height_mm: float
    pattern_helix_angle_deg: float
    label_text: str


@dataclass(frozen=True)
class InsertFeatures:
    outer_diameter_mm: float
    inner_diameter_mm: float
    seat_diameter_mm: float
    top_z_mm: float
    wick_column_count: int
    wick_column_outer_diameter_mm: float
    wick_column_bottom_z_mm: float
    wick_slot_count: int
    cup_bottom_z_mm: float
    floor_top_max_z_mm: float
    cup_slot_count: int
    fill_tube_inner_diameter_mm: float
    fill_tube_center_radius_mm: float
    fill_tube_mouth_chamfer_mm: float
    grip_notch_count: int
    grip_notch_depth_mm: float


@dataclass(frozen=True)
class ReservoirPartResult:
    part: Part
    features: ReservoirFeatures


@dataclass(frozen=True)
class InsertPartResult:
    part: Part
    features: InsertFeatures
    soil_space: Part
    """Space inside the insert available for soil (incl. the column bores).
    Used for the volume report and the section diagram. Never exported."""


@dataclass(frozen=True)
class PlanterResult:
    dimensions: PlanterDimensions
    reservoir: ReservoirPartResult
    insert: InsertPartResult
    water_space: Part
    """Water up to the nominal level (around the wick columns). Never exported."""
    nominal_water_level_z_mm: float
    water_capacity_ml: float
    soil_volume_ml: float

    def parts(self) -> dict[str, Part]:
        return {RESERVOIR: self.reservoir.part, INSERT: self.insert.part}


def _z_cylinder(radius: float, z0: float, z1: float, x: float = 0.0, y: float = 0.0) -> Part:
    return Pos(x, y, z0) * Cylinder(radius, z1 - z0, align=_BOTTOM)


def label_text(variant_id: str) -> str:
    return f"{variant_id} v{p.SPEC_VERSION}"


# --------------------------------------------------------------------------
# Reservoir = functional shell + decorative relief
# --------------------------------------------------------------------------


def _reservoir_functional_shell(f: FunctionalDimensions) -> Part:
    h = f.reservoir_height_mm
    r_in = f.reservoir_inner_radius_mm
    r_seat = f.seat_radius_mm
    outer = _z_cylinder(f.wall_outer_radius_mm, 0.0, h)
    cavity = revolve_profile(
        [
            (0, p.FLOOR_THICKNESS_MM),
            (r_in, p.FLOOR_THICKNESS_MM),
            (r_in, h - (r_seat - r_in)),
            (r_seat, h),
            (r_seat, h + 1),
            (0, h + 1),
        ]
    )
    return outer - cavity


def reservoir_decor(dims: PlanterDimensions) -> Part:
    """The decorative layer alone: decor-zone annulus (with smooth bands)
    plus the pattern relief clipped to the zone. Never touches r < wall."""
    f, dec = dims.functional, dims.decor
    tex = dec.texture
    big_r = f.outer_diameter_mm / 2
    h = f.reservoir_height_mm
    # Overlap 0.5 mm into the functional wall so the union is robust; that
    # region is solid wall anyway, so nothing functional changes.
    r_zone = dec.zone_inner_radius_mm - 0.5
    pattern = PATTERNS[tex.type]
    if not pattern.has_relief:
        return revolve_profile([(r_zone, 0), (big_r, 0), (big_r, h), (r_zone, h)])

    z0, z1 = dec.relief_z_mm
    r_base = dec.relief_base_radius_mm
    # The band body steps in to r_step, slightly *inside* the relief's core
    # (r_base): coincident revolved and twisted cylinder surfaces make the
    # OCCT fuse fail, overlapping volumes do not. The top band still starts
    # with a 45 deg cone.
    r_step = max(r_zone + 0.1, r_base - 0.3)
    bands = revolve_profile(
        [
            (r_zone, 0),
            (big_r, 0),
            (big_r, z0),
            (r_step, z0),
            (r_step, z1),
            (big_r, z1 + (big_r - r_step)),
            (big_r, h),
            (r_zone, h),
        ]
    )
    zone = revolve_profile([(r_zone, z0), (big_r, z0), (big_r, z1), (r_zone, z1)])
    # The relief tip stays _RELIEF_INSET_MM inside the bands' radius: spline
    # patterns overshoot by ~1e-3 mm and a relief poking past the band would
    # leave a sliver overhang on the band's top face. The outer diameter is
    # defined by the bands.
    relief = pattern.relief(tex, r_base - _RELIEF_INSET_MM, z0, z1) & zone
    return bands + relief


def _edge_chamfer_cutters(big_r: float, h: float) -> Part:
    c = p.EDGE_CHAMFER_MM
    bottom = revolve_profile([(big_r - c - 1, -1), (big_r + 2, -1), (big_r + 2, c + 2)])
    top = revolve_profile([(big_r - c - 1, h + 1), (big_r + 2, h + 1), (big_r + 2, h - c - 2)])
    return bottom + top


def _label(f: FunctionalDimensions, variant_id: str) -> tuple[Part, str]:
    text = label_text(variant_id)
    with BuildPart() as bp:
        with BuildSketch(Plane.XY.offset(p.FLOOR_THICKNESS_MM)):
            Text(text, p.LABEL_TEXT_HEIGHT_MM, align=(Align.CENTER, Align.CENTER))
        extrude(amount=p.LABEL_EMBOSS_HEIGHT_MM)
    assert bp.part is not None
    bbox = bp.part.bounding_box()
    half_diag = math.hypot(max(abs(bbox.min.X), bbox.max.X), max(abs(bbox.min.Y), bbox.max.Y))
    if half_diag >= f.reservoir_inner_radius_mm - p.WALL_THICKNESS_MM:
        raise SpecificationError(
            f"Variant '{variant_id}': label '{text}' ({2 * half_diag:.1f} mm) does not fit on "
            "the reservoir floor — use a shorter variant id or smaller label_text_height."
        )
    return bp.part, text


def reservoir_functional_shell(dims: PlanterDimensions) -> Part:
    """Functional reservoir alone (shell + label), without any pattern."""
    label, _text = _label(dims.functional, dims.variant.id)
    return _reservoir_functional_shell(dims.functional) + label


def build_reservoir(dims: PlanterDimensions) -> ReservoirPartResult:
    f, dec = dims.functional, dims.decor
    _label_part, text = _label(f, dims.variant.id)
    part = reservoir_functional_shell(dims) + reservoir_decor(dims)
    part = part - _edge_chamfer_cutters(f.outer_diameter_mm / 2, f.reservoir_height_mm)

    features = ReservoirFeatures(
        outer_diameter_mm=f.outer_diameter_mm,
        functional_wall_outer_diameter_mm=2 * f.wall_outer_radius_mm,
        inner_diameter_mm=2 * f.reservoir_inner_radius_mm,
        height_mm=f.reservoir_height_mm,
        wall_thickness_mm=p.WALL_THICKNESS_MM,
        floor_thickness_mm=p.FLOOR_THICKNESS_MM,
        seat_chamfer_mm=f.seat_radius_mm - f.reservoir_inner_radius_mm,
        edge_chamfer_mm=p.EDGE_CHAMFER_MM,
        pattern=dec.texture,
        pattern_band_height_mm=p.TEXTURE_BAND_HEIGHT_MM
        if PATTERNS[dec.texture.type].has_relief
        else 0.0,
        pattern_helix_angle_deg=dec.helix_angle_deg,
        label_text=text,
    )
    return ReservoirPartResult(part=part, features=features)


# --------------------------------------------------------------------------
# Insert with integrated cup floor
# --------------------------------------------------------------------------


def _cones(f: FunctionalDimensions, r_start: float, z_start: float, height: float) -> Part:
    return safe_fuse(
        [
            Pos(x, y, z_start) * Cone(r_start, r_start + height, height, align=_BOTTOM)
            for x, y in f.wick_column_centers_mm
        ]
    )


def cup_slot_layout(f: FunctionalDimensions) -> list[tuple[float, float, float]]:
    """(centre x, centre y, angle) of every cup slot that stays inside its own
    cup (closer to its column than to any other), away from the wall and tube."""
    r_col = f.wick_column_radius_mm
    r1 = r_col + p.FLOOR_SLOT_INNER_OFFSET_MM
    r2 = r1 + p.FLOOR_SLOT_LENGTH_MM
    half = p.FLOOR_SLOT_WIDTH_MM / 2
    wall_limit = f.insert_inner_radius_mm - p.WALL_THICKNESS_MM
    tube_x = f.fill_tube_center_radius_mm
    tube_keep = f.fill_tube_outer_radius_mm + half + p.WALL_THICKNESS_MM
    centers = f.wick_column_centers_mm
    n = p.FLOOR_SLOT_COUNT_PER_CUP

    slots = []
    for cx, cy in centers:
        for k in range(n):
            angle = (k + 0.5) * 360.0 / n
            ux, uy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            ok = True
            for t in (r1, (r1 + r2) / 2, r2 + half):
                px, py = cx + t * ux, cy + t * uy
                own = math.hypot(px - cx, py - cy)
                if any(
                    math.hypot(px - ox, py - oy) <= own + half
                    for ox, oy in centers
                    if (ox, oy) != (cx, cy)
                ):
                    ok = False
                if math.hypot(px, py) > wall_limit or math.hypot(px - tube_x, py) < tube_keep:
                    ok = False
            if ok:
                slots.append((cx, cy, angle))
    return slots


def build_insert(dims: PlanterDimensions) -> InsertPartResult:
    f = dims.functional
    w = p.WALL_THICKNESS_MM
    c = p.EDGE_CHAMFER_MM
    r_ins, r_in = f.insert_outer_radius_mm, f.insert_inner_radius_mm
    r_col = f.wick_column_radius_mm
    z_cb, z_cup = f.z_column_bottom_mm, f.z_cup_bottom_mm
    h_res, z_top = f.reservoir_height_mm, f.height_mm
    centers = f.wick_column_centers_mm
    lift = w * (math.sqrt(2) - 1)

    # Outer body: cylinder/seat/rim envelope, bounded below by the lower
    # envelope of the 45 deg cups, plus the wick columns.
    envelope = revolve_profile(
        [
            (0, z_cup),
            (r_ins, z_cup),
            (r_ins, f.z_seat_start_mm),
            (f.seat_radius_mm, h_res),
            (f.seat_radius_mm, z_top),
            (0, z_top),
        ]
    )
    rise_o = f.floor_outer_rise_mm + 2
    above_o = _z_cylinder(f.seat_radius_mm + 1, z_cup + rise_o - 1, z_top + 1)
    outer = envelope & (_cones(f, r_col, z_cup, rise_o) + above_o)
    outer = safe_fuse([outer, *[_z_cylinder(r_col, z_cb, z_cup + 0.5, x, y) for x, y in centers]])

    # Soil cavity: same construction offset inwards by w (cones lifted by
    # w*(sqrt(2)-1) so the 45 deg floor is w thick), column bores open at
    # the bottom, chamfered top edge.
    rise_i = f.floor_inner_rise_mm + 2
    sleeve = revolve_profile(
        [(0, z_cup), (r_in, z_cup), (r_in, z_top - c), (r_in + c, z_top), (r_in + c, z_top + 1),
         (0, z_top + 1)]
    )
    above_i = _z_cylinder(r_in + c + 1, z_cup + rise_i - 1, z_top + 2)
    cavity = sleeve & (_cones(f, r_col - w, z_cup + lift, rise_i) + above_i)
    bores = [_z_cylinder(r_col - w, z_cb - 1, z_cup + lift + 0.5, x, y) for x, y in centers]
    cavity = safe_fuse([cavity, *bores])
    part = outer - cavity

    # Fill tube: merged into the wall, resting on the cup floor (clipped by
    # the outer body, so it never hangs), bore through the floor into the
    # reservoir, 45 deg chamfered mouth.
    tube_x = f.fill_tube_center_radius_mm
    bore_r = p.FILL_TUBE_INNER_DIAMETER_MM / 2
    m = p.FILL_TUBE_MOUTH_CHAMFER_MM
    tube_body = _z_cylinder(f.fill_tube_outer_radius_mm, z_cup, z_top, x=tube_x)
    part = part + (tube_body & outer)

    cutters: list[Part] = [
        _z_cylinder(bore_r, z_cb - 1, z_top + 1, x=tube_x),
        Pos(tube_x, 0, z_top - m) * Cone(bore_r, bore_r + m + 1, m + 1, align=_BOTTOM),
    ]

    # Finger notches in the rim (90/270 deg): arc of a horizontal, radial
    # cylinder — its surface faces upward, no overhang.
    half_w, depth = p.GRIP_NOTCH_WIDTH_MM / 2, p.GRIP_NOTCH_DEPTH_MM
    notch_r = (half_w**2 + depth**2) / (2 * depth)
    notch = Pos((r_in + f.seat_radius_mm) / 2, 0, z_top - depth + notch_r) * (
        Rot(0, 90, 0) * Cylinder(notch_r, f.seat_radius_mm - r_in + 4, align=_CENTER)
    )
    cutters += [Rot(0, 0, a) * notch for a in (90.0, 270.0)]

    # Rhombic wick slots in every column (no horizontal overhang).
    hw, hh = p.WICK_SLOT_WIDTH_MM / 2, p.WICK_SLOT_HEIGHT_MM / 2
    with BuildPart() as rhombus:
        with BuildSketch(Plane.YZ):
            Polygon((0, -hh), (hw, 0), (0, hh), (-hw, 0), align=None)
        extrude(amount=r_col + 1)
    assert rhombus.part is not None
    slot_z = z_cb + p.WICK_COLUMN_HEIGHT_MM / 2
    for x, y in centers:
        for k in range(p.WICK_SLOT_COUNT):
            angle = (k + 0.5) * 360.0 / p.WICK_SLOT_COUNT
            cutters.append(Pos(x, y, slot_z) * Rot(0, 0, angle) * rhombus.part)

    # Radial drainage/aeration slots in the cup walls: vertical prisms
    # through the 45 deg cone of their own cup only.
    cup_slots = cup_slot_layout(f)
    r1 = r_col + p.FLOOR_SLOT_INNER_OFFSET_MM
    length = p.FLOOR_SLOT_LENGTH_MM
    prism_h = (r1 + length - r_col) + 2 * w + 1
    slot_prism = Pos(r1 + length / 2, 0, z_cup) * Box(
        length, p.FLOOR_SLOT_WIDTH_MM, prism_h, align=_BOTTOM
    )
    cutters += [Pos(x, y, 0) * Rot(0, 0, a) * slot_prism for x, y, a in cup_slots]

    part = part.cut(*cutters)

    soil_space = (cavity & _z_cylinder(r_in + c + 1, z_cb, z_top)) - tube_body

    features = InsertFeatures(
        outer_diameter_mm=2 * r_ins,
        inner_diameter_mm=2 * r_in,
        seat_diameter_mm=2 * f.seat_radius_mm,
        top_z_mm=z_top,
        wick_column_count=len(centers),
        wick_column_outer_diameter_mm=2 * r_col,
        wick_column_bottom_z_mm=z_cb,
        wick_slot_count=p.WICK_SLOT_COUNT,
        cup_bottom_z_mm=z_cup,
        floor_top_max_z_mm=f.z_floor_top_max_mm,
        cup_slot_count=len(cup_slots),
        fill_tube_inner_diameter_mm=p.FILL_TUBE_INNER_DIAMETER_MM,
        fill_tube_center_radius_mm=tube_x,
        fill_tube_mouth_chamfer_mm=m,
        grip_notch_count=2,
        grip_notch_depth_mm=depth,
    )
    return InsertPartResult(part=part, features=features, soil_space=soil_space)


# --------------------------------------------------------------------------
# Assembly
# --------------------------------------------------------------------------


def build_model(variant_id: str | None = None) -> PlanterResult:
    """Build both parts of ``variant_id`` (default variant if ``None``).

    Raises :class:`cad_project.parameters.SpecificationError` for an
    infeasible variant, before any geometry is created.
    """
    dims = p.derive_dimensions(p.get_variant(variant_id))
    f = dims.functional
    reservoir = build_reservoir(dims)
    insert = build_insert(dims)

    # Nominal water level = bottom of the cups (top of the wick columns).
    water_level = f.z_cup_bottom_mm
    water_space = (
        _z_cylinder(f.reservoir_inner_radius_mm, p.FLOOR_THICKNESS_MM, water_level)
        - insert.part
        - insert.soil_space
        - reservoir.part
    )
    return PlanterResult(
        dimensions=dims,
        reservoir=reservoir,
        insert=insert,
        water_space=water_space,
        nominal_water_level_z_mm=water_level,
        water_capacity_ml=water_space.volume / 1000.0,
        soil_volume_ml=insert.soil_space.volume / 1000.0,
    )


def print_oriented(name: str, part: Part) -> Part:
    """``part`` as printed: upright, resting on Z=0 (the insert stands on its
    wick columns). ``name`` is kept for API symmetry with other models."""
    del name
    return Pos(0, 0, -part.bounding_box().min.Z) * part


def assembly(result: PlanterResult, *, explode_mm: float = 0.0) -> Compound:
    """Both parts assembled (optionally with the insert lifted by ``explode_mm``)."""
    return Compound(
        children=[result.reservoir.part, Pos(0, 0, explode_mm) * result.insert.part]
    )


def half_section_keep_box(result: PlanterResult) -> Part:
    """Box keeping the half behind the vertical plane facing the isometric camera."""
    r = result.dimensions.functional.outer_diameter_mm
    h = result.dimensions.functional.height_mm
    return Rot(0, 0, 45) * Pos(-r, 0, -h) * Box(2 * r, 4 * r, 3 * h, align=_BOTTOM)


def assembly_section(result: PlanterResult) -> Compound:
    """Half-section of the assembled planter (for previews only)."""
    keep = half_section_keep_box(result)
    return Compound(children=[part & keep for part in result.parts().values()])
