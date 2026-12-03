"""Parametric Build123d geometry for the self-watering planter system (v3).

Exactly **two** printed parts, both returned in their assembled position
(common vertical axis, Z=0 at the reservoir's bottom face):

* **Reservoir** (outer pot = water tank) = functional shell (floor, wall,
  45 deg seat for the insert, embossed release label) ∪ decorative relief
  (pattern module from :mod:`cad_project.planter.patterns`, clipped to the
  decor zone outside the functional wall) − 45 deg edge chamfers.
* **Insert** (removable soil pot) with an **integrated funnel floor**:
  a smooth gentle cone on both sides towards ONE central wick column
  (scaled with the pot, closed by a slotted bottom plate) that reaches down
  into the water; radial slots in the funnel. The funnel underside needs
  slicer supports (user's choice, REQ-021) — the only supported surface. Built-in fill tube with a
  chamfered mouth, two finger notches in the rim.

Functional geometry never depends on the pattern (see
``FunctionalDimensions``); swapping the pattern only changes the relief.

Both parts print upright; the reservoir without supports, the insert
standing on its wick column with supports only under the smooth funnel —
every other downward-facing surface is inclined at most
``max_overhang_angle_deg`` (checked on the built solids by
``cad_project.planter.validation``). Building never exports or writes any
file. See ``specs/planter/spec.md`` ("Geometria") and ``decisions.md``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from build123d import (
    Align,
    Box,
    BuildPart,
    BuildSketch,
    Compound,
    Cone,
    Cylinder,
    Edge,
    Part,
    Plane,
    Polygon,
    Pos,
    Rot,
    Solid,
    Text,
    Vector,
    Wire,
    extrude,
)
from build123d.geometry import VectorLike

from cad_project.geom_utils import as_part, revolve_profile
from cad_project.parameters import SpecificationError
from cad_project.planter import parameters as p
from cad_project.planter.forms import BowlDimensions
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
    form: str = "cylinder"
    belly_diameter_mm: float | None = None
    groove_count: int | None = None
    groove_depth_mm: float | None = None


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
    wick_bottom_thickness_mm: float
    wick_bottom_slot_count: int
    wick_bottom_slot_width_mm: float
    cup_bottom_z_mm: float
    floor_top_max_z_mm: float
    funnel_slope_deg: float
    funnel_slot_count: int
    fill_tube_inner_diameter_mm: float
    fill_tube_center_radius_mm: float
    fill_tube_mouth_chamfer_mm: float
    grip_notch_count: int
    grip_notch_depth_mm: float


@dataclass(frozen=True)
class ReservoirPartResult:
    part: Part
    features: ReservoirFeatures
    cavity: Part
    """The reservoir's inner space minus the embossed label (for the water
    volume). Never exported."""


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
    """Functional reservoir alone (shell + label), without any pattern. The
    Organic Bowl carries no label (see _build_bowl_reservoir)."""
    shell = _reservoir_functional_shell(dims.functional)
    if dims.bowl is not None:
        return shell
    label, _text = _label(dims.functional, dims.variant.id)
    return shell + label


def _cylinder_cavity(f: FunctionalDimensions) -> Part:
    h, r_in, r_seat = f.reservoir_height_mm, f.reservoir_inner_radius_mm, f.seat_radius_mm
    return revolve_profile(
        [(0, p.FLOOR_THICKNESS_MM), (r_in, p.FLOOR_THICKNESS_MM), (r_in, h - (r_seat - r_in)),
         (r_seat, h), (r_seat, h + 1), (0, h + 1)]
    )


# Organic Bowl loft resolution: sections along Z and points per section
# (per groove). Deterministic; ~30-60 s per build (lofted skin booleans).
_BOWL_LOFT_SECTIONS = 48
_BOWL_POINTS_PER_GROOVE = 5
_BOWL_CAVITY_SECTIONS = 40


def _bowl_section(b: BowlDimensions, z: float) -> Wire:
    """Closed periodic spline through the textured outer surface at height z."""
    n_pts = b.groove_count * _BOWL_POINTS_PER_GROOVE
    pts: list[VectorLike] = []
    for k in range(n_pts):
        th = 2 * math.pi * k / n_pts
        r = b.textured_radius(th, z)
        pts.append(Vector(r * math.cos(th), r * math.sin(th), z))
    return Wire([Edge.make_spline(pts, periodic=True)])


def _bowl_wall_cavity(b: BowlDimensions, f: FunctionalDimensions, z_start: float) -> Part:
    """Inner space from ``z_start`` up: loft through circles on the offset
    profile (plain B-spline: fast booleans and meshing), then the rim band
    identical to the cylinder (r_in + 45 deg seat), sharing the band circle."""
    h, r_in, r_seat = b.reservoir_height_mm, f.reservoir_inner_radius_mm, f.seat_radius_mm
    z_band = b.rim_band_start_mm
    zs = [float(z) for z in np.linspace(b.smooth_base_height_mm, z_band,
                                        _BOWL_CAVITY_SECTIONS)[:-1]]
    if z_start < zs[0]:
        zs.insert(0, z_start)  # extra section below, so the loft passes r_in(zb) exactly
    circles = [Wire.make_circle(b.inner_radius(z), Plane.XY.offset(z)) for z in zs]
    band_circle = Wire.make_circle(r_in, Plane.XY.offset(z_band))
    wall = as_part(Solid.make_loft([*circles, band_circle]))
    band = revolve_profile(
        [(0.0, z_band), (r_in, z_band), (r_in, h - (r_seat - r_in)), (r_seat, h),
         (r_seat, h + 1), (0.0, h + 1)]
    )
    return wall + band


def _bowl_outer(b: BowlDimensions) -> Part:
    """Textured outer solid of the bowl: ONE loft from the base to the rim
    through closed periodic splines (grooves fade to zero at base and rim)."""
    zs = np.linspace(0.0, b.reservoir_height_mm, _BOWL_LOFT_SECTIONS)
    return as_part(Solid.make_loft([_bowl_section(b, float(z)) for z in zs]))


def _build_bowl_reservoir(dims: PlanterDimensions) -> ReservoirPartResult:
    """Organic Bowl = one lofted skin − one lofted cavity − edge chamfers.

    No embossed floor label on this form: every way of adding text to a
    lofted B-spline solid was minutes slow or silently wrong in OCCT (see
    the occt-pitfalls skill); the release is identified by the variant id,
    the report and the release manifest instead.
    """
    f, b = dims.functional, dims.bowl
    assert b is not None
    c = p.EDGE_CHAMFER_MM
    h, rr, r0 = b.reservoir_height_mm, b.rim_radius_mm, b.outer_radius(0.0)
    bottom = revolve_profile([(r0 - c - 1, -1), (r0 + 2, -1), (r0 + 2, c + 2)])
    top = revolve_profile([(rr - c - 1, h + 1), (rr + 2, h + 1), (rr + 2, h - c - 2)])
    cavity = _bowl_wall_cavity(b, f, b.floor_thickness_mm)
    part = _bowl_outer(b) - bottom - top - cavity
    text = ""
    features = ReservoirFeatures(
        outer_diameter_mm=2 * b.belly_radius_mm,
        functional_wall_outer_diameter_mm=2 * f.wall_outer_radius_mm,
        inner_diameter_mm=2 * f.reservoir_inner_radius_mm,
        height_mm=h,
        wall_thickness_mm=b.wall_thickness_mm,
        floor_thickness_mm=p.FLOOR_THICKNESS_MM,
        seat_chamfer_mm=f.seat_radius_mm - f.reservoir_inner_radius_mm,
        edge_chamfer_mm=c,
        pattern=dims.decor.texture,
        pattern_band_height_mm=0.0,
        pattern_helix_angle_deg=0.0,
        label_text=text,
        form=dims.variant.form.type,
        belly_diameter_mm=2 * b.belly_radius_mm,
        groove_count=b.groove_count,
        groove_depth_mm=b.groove_depth_mm,
    )
    return ReservoirPartResult(part=part, features=features, cavity=cavity)


def build_reservoir(dims: PlanterDimensions) -> ReservoirPartResult:
    if dims.bowl is not None:
        return _build_bowl_reservoir(dims)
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
    label_only, _t = _label(f, dims.variant.id)
    return ReservoirPartResult(
        part=part, features=features, cavity=_cylinder_cavity(f) - label_only
    )


# --------------------------------------------------------------------------
# Insert with integrated cup floor
# --------------------------------------------------------------------------


def below_smooth_funnel_underside(f: FunctionalDimensions) -> Part:
    """Solid region below the funnel underside: a smooth cone rising from the
    wick column top (``z_cup_bottom``) with ``funnel_slope`` (REQ-021)."""
    m = math.tan(math.radians(f.funnel_slope_deg))
    r_c = f.wick_column_radius_mm
    z0 = f.z_cup_bottom_mm
    r_big = f.seat_radius_mm + 5.0
    z_bot = f.z_column_bottom_mm - 5.0
    return revolve_profile(
        [(0, z_bot), (r_big, z_bot), (r_big, z0 + m * (r_big - r_c)), (0, z0 - m * r_c)]
    )


def below_smooth_funnel_top(f: FunctionalDimensions) -> Part:
    """Solid region below the smooth soil-side funnel cone (REQ-018/021): a cone
    through ``z_funnel_top_at_column`` at the column radius, rising with
    ``funnel_top_slope`` — parallel to the funnel underside."""
    m = math.tan(math.radians(f.funnel_top_slope_deg))
    r_c = f.wick_column_radius_mm
    z0 = f.z_funnel_top_at_column_mm
    r_big = f.seat_radius_mm + 5.0
    z_bot = f.z_column_bottom_mm - 5.0
    return revolve_profile(
        [(0, z_bot), (r_big, z_bot), (r_big, z0 + m * (r_big - r_c)), (0, z0 - m * r_c)]
    )


def wick_bottom_slot_offsets(f: FunctionalDimensions) -> list[float]:
    """Y offsets of the parallel slots in the wick column's bottom plate:
    centred on the axis, every ``wick_bottom_slot_pitch``, kept fully inside
    the bore minus one slot width (so the plate keeps a solid rim)."""
    r_bore = f.wick_column_radius_mm - p.WALL_THICKNESS_MM
    pitch, width = p.WICK_BOTTOM_SLOT_PITCH_MM, p.WICK_BOTTOM_SLOT_WIDTH_MM
    limit = r_bore - 1.5 * width
    n = int(limit // pitch)
    return [k * pitch for k in range(-n, n + 1)]


def funnel_slot_layout(f: FunctionalDimensions) -> list[float]:
    """Angles (deg) of the radial funnel slots: ``floor_slot_count`` evenly
    spaced from 0°, skipping slots that would cut the fill tube."""
    n = p.FLOOR_SLOT_COUNT
    r1 = f.wick_column_radius_mm + p.FLOOR_SLOT_INNER_OFFSET_MM
    r2 = r1 + p.FLOOR_SLOT_LENGTH_MM
    tube_x = f.fill_tube_center_radius_mm
    keep = f.fill_tube_outer_radius_mm + p.FLOOR_SLOT_WIDTH_MM / 2 + p.WALL_THICKNESS_MM
    angles = []
    for j in range(n):
        a = 360.0 * j / n
        ux, uy = math.cos(math.radians(a)), math.sin(math.radians(a))
        t = min(max(tube_x * ux, r1), r2)
        if math.hypot(tube_x - t * ux, -t * uy) >= keep:
            angles.append(a)
    return angles


def build_insert(dims: PlanterDimensions) -> InsertPartResult:
    f = dims.functional
    w = p.WALL_THICKNESS_MM
    c = p.EDGE_CHAMFER_MM
    r_ins, r_in = f.insert_outer_radius_mm, f.insert_inner_radius_mm
    r_col = f.wick_column_radius_mm
    z_cb, z_cup = f.z_column_bottom_mm, f.z_cup_bottom_mm
    h_res, z_top = f.reservoir_height_mm, f.height_mm
    centers = f.wick_column_centers_mm

    # Outer body: cylinder/seat/rim envelope minus everything below the
    # smooth funnel underside, plus the single central wick column (clipped
    # by the soil-side surface so it ends flush with the funnel).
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
    below_outer = below_smooth_funnel_underside(f)
    below_inner = below_smooth_funnel_top(f)
    outer = envelope - below_outer
    col_top = f.z_funnel_top_at_column_mm + 1.0
    column = _z_cylinder(r_col, z_cb, col_top) & below_inner
    outer = outer + column

    # Soil cavity: sleeve above the smooth soil-side funnel cone (chamfered
    # top edge) + the column bore, open at the bottom.
    sleeve = revolve_profile(
        [(0, z_cup), (r_in, z_cup), (r_in, z_top - c), (r_in + c, z_top), (r_in + c, z_top + 1),
         (0, z_top + 1)]
    )
    # The bore starts above the column's bottom plate (REQ-020): soil stays in
    # the wick; water enters through the narrow bottom slots and side slots.
    z_bore = z_cb + p.WICK_BOTTOM_THICKNESS_MM
    cavity = (sleeve - below_inner) + _z_cylinder(r_col - w, z_bore, col_top + 1)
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

    # Rhombic wick slots in the column (no horizontal overhang).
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

    # Parallel narrow slots through the column's bottom plate, clipped to
    # the bore (the plate rests on the bed when printing — no overhang).
    bottom_slots = wick_bottom_slot_offsets(f)
    bore_disc = _z_cylinder(r_col - w, z_cb - 1, z_bore + 0.5)
    slot_len = 2 * r_col
    cutters += [
        Pos(0, y, z_cb - 1) * Box(slot_len, p.WICK_BOTTOM_SLOT_WIDTH_MM, z_bore - z_cb + 1.5,
                                  align=_BOTTOM) & bore_disc
        for y in bottom_slots
    ]

    # Radial funnel slots (drainage/aeration): vertical prisms through the
    # funnel only.
    funnel_slots = funnel_slot_layout(f)
    r1 = r_col + p.FLOOR_SLOT_INNER_OFFSET_MM
    length = p.FLOOR_SLOT_LENGTH_MM
    prism_h = (
        f.z_funnel_top_at_column_mm - z_cup
        + math.tan(math.radians(f.funnel_top_slope_deg)) * (r1 + length - r_col) + 2
    )
    slot_prism = Pos(r1 + length / 2, 0, z_cup - 1) * Box(
        length, p.FLOOR_SLOT_WIDTH_MM, prism_h + 1, align=_BOTTOM
    )
    cutters += [Rot(0, 0, a) * slot_prism for a in funnel_slots]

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
        wick_bottom_thickness_mm=p.WICK_BOTTOM_THICKNESS_MM,
        wick_bottom_slot_count=len(bottom_slots),
        wick_bottom_slot_width_mm=p.WICK_BOTTOM_SLOT_WIDTH_MM,
        cup_bottom_z_mm=z_cup,
        floor_top_max_z_mm=f.z_floor_top_max_mm,
        funnel_slope_deg=f.funnel_slope_deg,
        funnel_slot_count=len(funnel_slots),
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
        (reservoir.cavity & _z_cylinder(f.outer_diameter_mm, p.FLOOR_THICKNESS_MM - 1, water_level))
        - insert.part
        - insert.soil_space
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
