"""Interchangeable outer FORMS of the reservoir (the outer pot).

The functional interface to the insert is fixed by
:class:`~cad_project.planter.parameters.FunctionalDimensions` and never
depends on the form: every form must end in the same top rim band (outer
radius ``wall_outer_radius``, inner radius ``reservoir_inner_radius`` and
the 45 deg seat), keep ``fit_clearance`` around the insert everywhere,
have a closed flat floor at ``floor_thickness`` and print without supports.

* ``cylinder`` — the original straight reservoir (functional shell + decor
  zone with a pattern module, see :mod:`cad_project.planter.patterns`).
* ``organic_bowl`` — "Organic Bowl": a ball-shaped bowl, convex from the
  flat base all the way to the opening — no outer rim band or collar.
  Profile: a spherical arc from the base up to the belly (the flat base is
  a chord of the sphere, not a visible foot), a convex arc from the belly
  up to the opening, ending in a small rounded lip tangent to it. Spiral
  grooves (depth following the local radius) run up to just below the lip
  and fade out there. Inside, the wall thickens smoothly into the fixed
  insert interface (``reservoir_inner_radius`` + 45 deg seat).

* ``petal_crown`` — "Petal Crown": a flower cup of overlapping, convex
  petals with fine veins — ``petal_rows`` rows of ``petal_count`` petals,
  each row shifted by half a petal, lower rows lying over the upper ones
  (the outer surface is single-valued in r(θ, z): every petal edge is an
  upward-facing step, so nothing overhangs). The top row rises above the
  reservoir as a thin crown of petals around the insert rim (rounded tips,
  V-shaped dips). Inside, the wall and the insert interface are exactly the
  Organic Bowl's (offset of the smooth cup profile, blended into
  ``reservoir_inner_radius`` + 45 deg seat).

Adding a form = a ``FormSpec`` type with its fields, a ``derive_*`` that
checks it against the functional dimensions and a builder in ``model.py``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from cad_project.parameters import SpecificationError

FORM_CYLINDER = "cylinder"
FORM_ORGANIC_BOWL = "organic_bowl"
FORM_PETAL_CROWN = "petal_crown"
FORM_TYPES = (FORM_CYLINDER, FORM_ORGANIC_BOWL, FORM_PETAL_CROWN)

_BOWL_FIELDS = (
    "base_diameter",
    "belly_diameter",
    "belly_height",
    "top_diameter",
    "lip_radius",
    "wall_thickness",
    "groove_count",
    "groove_depth",
    "groove_twist_deg",
    "groove_fade_height",
    "groove_top_fade_height",
)

_PETAL_FIELDS = (
    "base_diameter",
    "top_diameter",
    "base_curve",
    "wall_thickness",
    "crown_height",
    "crown_flare",
    "crown_dip_height",
    "petal_count",
    "petal_rows",
    "petal_first_row_height",
    "petal_arch_height",
    "petal_relief",
    "petal_bulge",
    "petal_bulge_fade",
    "vein_count",
    "vein_depth",
)

# Petal edges: the step from one row to the next is a smoothstep over this
# height (mm) — a steep ramp the mesh can follow instead of a jump.
PETAL_EDGE_MM = 0.8

# Groove-free base above the floor: room for the embossed label, built from
# exact cones so the label never meets a B-spline skin (OCCT booleans of text
# against B-spline faces were wrong — see the occt-pitfalls skill).
_SMOOTH_BASE_ABOVE_FLOOR_MM = 2.0

# The rounded lip is a circle arc tangent to the upper body; it ends at the
# flat top face at this angle from vertical (90 = horizontal tangent: a
# singular slope that a lofted skin cannot follow; 70 deg reads as round).
_LIP_END_ANGLE_DEG = 70.0
# Width (mm, on the radial gap) of the C1 blend in which the inner wall
# leaves the offset profile and becomes the fixed insert-interface radius.
_INNER_BLEND_MM = 3.0
# Where the offset wall would end OUTSIDE the interface radius, the inner
# wall is pulled in to it by a cone this steep (from vertical; < the 45 deg
# overhang limit), ending this far below the 45 deg seat.
_INTERFACE_CONE_DEG = 40.0
_INTERFACE_BAND_MM = 1.0
_CONE_BLEND_MM = 1.0


def _smax(a: float, b: float, k: float) -> float:
    """C1 smooth maximum: exactly max(a, b) when |a − b| >= k, never below it."""
    d = a - b
    if d >= k:
        return a
    if d <= -k:
        return b
    return b + (d + k) ** 2 / (4 * k)


def _smin(a: float, b: float, k: float) -> float:
    """C1 smooth minimum: exactly min(a, b) when |a − b| >= k, never above it."""
    return -_smax(-a, -b, k)

# Sampling of the analytic checks (deterministic grids).
_Z_STEP_MM = 0.25
_THETA_SAMPLES = 1440


@dataclass(frozen=True)
class FormSpec:
    type: str = FORM_CYLINDER
    params: tuple[tuple[str, float], ...] = field(default_factory=tuple)
    render_color: tuple[float, float, float] | None = None

    def get(self, key: str) -> float:
        return dict(self.params)[key]


def parse_form(raw: Any, source: str, variant_id: str) -> FormSpec:
    if raw is None:
        return FormSpec()
    if not isinstance(raw, dict) or raw.get("type") not in FORM_TYPES:
        raise SpecificationError(
            f"{source}: variant '{variant_id}' form must be a mapping with type in "
            f"{list(FORM_TYPES)}."
        )
    color = raw.get("render_color")
    rgb = tuple(float(c) for c in color) if color is not None else None
    if raw["type"] == FORM_CYLINDER:
        return FormSpec(render_color=rgb)  # type: ignore[arg-type]
    fields = _BOWL_FIELDS if raw["type"] == FORM_ORGANIC_BOWL else _PETAL_FIELDS
    missing = [k for k in fields if k not in raw]
    if missing:
        raise SpecificationError(
            f"{source}: variant '{variant_id}' form '{raw['type']}' is missing field(s) "
            f"{missing}. Refusing to guess shape values."
        )
    return FormSpec(
        type=raw["type"],
        params=tuple((k, float(raw[k])) for k in fields),
        render_color=rgb,  # type: ignore[arg-type]
    )


class _InnerWall:
    """Inner wall shared by the freeform forms: the smooth outer profile offset
    inwards by the wall (plus any groove), blended into the fixed insert
    interface near the opening. Needs ``outer_radius``, ``outer_slope``,
    ``groove_amplitude``, ``wall_thickness_mm``, ``interface_radius_mm``,
    ``reservoir_height_mm``, ``seat_chamfer_mm`` and
    ``_interface_search_floor_mm`` on the concrete class."""

    reservoir_height_mm: float
    interface_radius_mm: float
    wall_thickness_mm: float
    seat_chamfer_mm: float

    def outer_radius(self, z: float) -> float:  # pragma: no cover - overridden
        raise NotImplementedError

    def outer_slope(self, z: float) -> float:  # pragma: no cover - overridden
        raise NotImplementedError

    def groove_amplitude(self, z: float) -> float:  # pragma: no cover - overridden
        raise NotImplementedError

    def _interface_search_floor_mm(self) -> float:  # pragma: no cover - overridden
        raise NotImplementedError

    def offset_inner_radius(self, z: float) -> float:
        """Outer profile offset inwards by (groove + wall) along its normal."""
        thick = self.groove_amplitude(z) + self.wall_thickness_mm
        return self.outer_radius(z) - thick * math.sqrt(1 + self.outer_slope(z) ** 2)

    def interface_cone_radius(self, z: float) -> float:
        """Largest inner radius allowed at z so the wall reaches the interface
        radius below the seat without an overhang (cone, then vertical)."""
        z_band = self.reservoir_height_mm - self.seat_chamfer_mm - _INTERFACE_BAND_MM
        lean = math.tan(math.radians(_INTERFACE_CONE_DEG))
        return self.interface_radius_mm + max(0.0, z_band - z) * lean

    def inner_radius(self, z: float) -> float:
        """Inner wall: the offset profile, blended (C1) into the fixed insert
        interface near the opening — never closer to the insert than the
        interface radius (the wall thickens) and pulled in to it by a
        printable cone where the offset would end outside it."""
        wall = _smax(self.offset_inner_radius(z), self.interface_radius_mm, _INNER_BLEND_MM)
        wall = _smin(wall, self.interface_cone_radius(z), _CONE_BLEND_MM)
        return max(wall, self.interface_radius_mm)  # exact interface radius at the seat

    def interface_start_mm(self) -> float:
        """Lowest z above the belly from which the inner wall is exactly the
        interface radius up to the seat."""
        z = self.reservoir_height_mm - self.seat_chamfer_mm
        step = _Z_STEP_MM / 5
        while z > self._interface_search_floor_mm() and abs(self.inner_radius(z) - self.interface_radius_mm) < 1e-12:
            z -= step
        return z + step


@dataclass(frozen=True)
class BowlDimensions(_InnerWall):
    """Analytic description of an Organic Bowl reservoir (assembled position)."""

    reservoir_height_mm: float
    base_radius_mm: float
    belly_radius_mm: float
    belly_height_mm: float
    top_radius_mm: float
    """Outer radius of the flat top face (where the rounded lip ends)."""
    lip_radius_mm: float
    interface_radius_mm: float
    """Fixed inner radius of the insert interface (``reservoir_inner_radius``)."""
    wall_thickness_mm: float
    groove_count: int
    groove_depth_mm: float
    """Groove depth at the belly; elsewhere scaled by r(z) / belly radius."""
    groove_twist_deg: float
    groove_fade_height_mm: float
    groove_top_fade_height_mm: float
    floor_thickness_mm: float
    smooth_base_height_mm: float
    """Below this height the bowl is groove-free; grooves fade in above it."""
    seat_chamfer_mm: float
    max_outer_slope_deg: float
    max_inner_slope_deg: float
    min_insert_clearance_mm: float
    floor_inner_radius_mm: float

    # --- profile functions (pure, used by the builder and the checks) -------

    def _arcs(self) -> tuple[float, float, float, float, float]:
        """(lower arc radius, upper arc radius, lip start z, lip centre r,
        lip centre z).

        Lower arc: circle through the base point with a vertical tangent at
        the belly. Upper arc: circle with a vertical tangent at the belly,
        internally tangent to the lip circle, which meets the top plane at
        ``_LIP_END_ANGLE_DEG`` exactly at ``top_radius``.
        """
        zb, rb, h = self.belly_height_mm, self.belly_radius_mm, self.reservoir_height_mm
        dr_lo = rb - self.base_radius_mm
        r_lo = (zb**2 + dr_lo**2) / (2 * dr_lo)
        rl = self.lip_radius_mm
        end = math.radians(_LIP_END_ANGLE_DEG)
        cx = self.top_radius_mm - rl * math.cos(end)
        cz = h - rl * math.sin(end)
        a, d = cx - rb, cz - zb  # lip centre relative to (belly radius, belly z)
        r_up = (a * a + d * d - rl * rl) / (-2 * (a + rl))
        z_lip = zb + d * r_up / (r_up - rl)
        return r_lo, r_up, z_lip, cx, cz

    def outer_radius(self, z: float) -> float:
        """Smooth (groove-free) outer profile r(z)."""
        r_lo, r_up, z_lip, cx, cz = self._arcs()
        zb, rb = self.belly_height_mm, self.belly_radius_mm
        if z <= zb:
            return rb - r_lo + math.sqrt(max(0.0, r_lo**2 - (zb - z) ** 2))
        if z <= z_lip:
            return rb - r_up + math.sqrt(max(0.0, r_up**2 - (z - zb) ** 2))
        return cx + math.sqrt(max(0.0, self.lip_radius_mm**2 - (z - cz) ** 2))

    def outer_slope(self, z: float) -> float:
        """dr/dz of the smooth outer profile (analytic)."""
        r_lo, r_up, z_lip, _cx, cz = self._arcs()
        zb = self.belly_height_mm
        if z <= zb:
            u = zb - z
            return u / math.sqrt(max(1e-12, r_lo**2 - u**2))
        if z <= z_lip:
            u = z - zb
            return -u / math.sqrt(max(1e-12, r_up**2 - u**2))
        u = z - cz
        return -u / math.sqrt(max(1e-12, self.lip_radius_mm**2 - u**2))

    def lip_start_mm(self) -> float:
        return self._arcs()[2]

    def groove_window(self, z: float) -> float:
        """0..1 groove intensity: smoothstep fade-in above the flat base and a
        short fade-out that ends where the rounded lip starts."""
        lo, hi = self.smooth_base_height_mm, self.lip_start_mm()
        if z <= lo or z >= hi:
            return 0.0
        a = min(1.0, (z - lo) / self.groove_fade_height_mm)
        b = min(1.0, (hi - z) / self.groove_top_fade_height_mm)
        return (a * a * (3 - 2 * a)) * (b * b * (3 - 2 * b))

    def groove_amplitude(self, z: float) -> float:
        """Local groove depth: follows the bowl's radius (finer towards the
        base and the opening, like flutes converging on a ball)."""
        return (
            self.groove_depth_mm * self.groove_window(z) * self.outer_radius(z)
            / self.belly_radius_mm
        )

    def textured_radius(self, theta: float, z: float) -> float:
        """Outer surface with spiral grooves (amplitude × (1−cos N(θ−φ(z)))/2)."""
        phi = math.radians(self.groove_twist_deg) * z / self.reservoir_height_mm
        g = (1 - math.cos(self.groove_count * (theta - phi))) / 2
        return self.outer_radius(z) - self.groove_amplitude(z) * g

    def _interface_search_floor_mm(self) -> float:
        return self.belly_height_mm


def _insert_envelope_radius(z: float, functional: Any) -> float:
    """Outermost radius of the (unchanged) insert at height z."""
    f = functional
    if z < f.z_column_bottom_mm:
        return 0.0
    if z < f.z_cup_bottom_mm:
        return f.wick_column_radius_mm
    m = math.tan(math.radians(f.funnel_slope_deg))
    if z < f.z_seat_start_mm:
        return min(f.insert_outer_radius_mm, f.wick_column_radius_mm + (z - f.z_cup_bottom_mm) / m)
    return f.seat_radius_mm  # seat region: handled by the identical rim band


def derive_bowl(
    form: FormSpec,
    functional: Any,
    *,
    variant_id: str,
    floor_thickness: float,
    fit_clearance: float,
    max_overhang_deg: float,
    max_diameter: float,
    bed_size: float,
) -> BowlDimensions:
    """Check an Organic Bowl against the fixed insert interface and FDM rules.

    Raises SpecificationError instead of adjusting any value.
    """
    f = functional
    h = f.reservoir_height_mm
    get = form.get
    w = get("wall_thickness")
    dims = BowlDimensions(
        reservoir_height_mm=h,
        base_radius_mm=get("base_diameter") / 2,
        belly_radius_mm=get("belly_diameter") / 2,
        belly_height_mm=get("belly_height"),
        top_radius_mm=get("top_diameter") / 2,
        lip_radius_mm=get("lip_radius"),
        interface_radius_mm=f.reservoir_inner_radius_mm,
        wall_thickness_mm=w,
        groove_count=int(get("groove_count")),
        groove_depth_mm=get("groove_depth"),
        groove_twist_deg=get("groove_twist_deg"),
        groove_fade_height_mm=get("groove_fade_height"),
        groove_top_fade_height_mm=get("groove_top_fade_height"),
        floor_thickness_mm=floor_thickness,
        smooth_base_height_mm=floor_thickness + _SMOOTH_BASE_ABOVE_FLOOR_MM,
        seat_chamfer_mm=f.seat_radius_mm - f.reservoir_inner_radius_mm,
        max_outer_slope_deg=0.0,
        max_inner_slope_deg=0.0,
        min_insert_clearance_mm=0.0,
        floor_inner_radius_mm=0.0,
    )
    vid = variant_id
    if abs(w - (f.wall_outer_radius_mm - f.reservoir_inner_radius_mm)) > 1e-9:
        raise SpecificationError(
            f"Variant '{vid}': organic_bowl wall_thickness ({w} mm) must equal the system "
            f"wall_thickness ({f.wall_outer_radius_mm - f.reservoir_inner_radius_mm} mm) — "
            "the rim band is the insert's seat interface."
        )
    if not 0 < dims.belly_height_mm < h - 2 * dims.lip_radius_mm:
        raise SpecificationError(f"Variant '{vid}': belly_height must be inside the bowl height.")
    if dims.top_radius_mm < f.wall_outer_radius_mm:
        raise SpecificationError(
            f"Variant '{vid}': top_diameter ({2 * dims.top_radius_mm} mm) must be >= the "
            f"cylinder's wall outer diameter ({2 * f.wall_outer_radius_mm} mm) — the top face "
            "around the insert seat may not get narrower."
        )
    if dims.lip_radius_mm <= 0:
        raise SpecificationError(f"Variant '{vid}': lip_radius must be > 0.")
    if dims.belly_radius_mm <= max(dims.base_radius_mm, dims.top_radius_mm + dims.lip_radius_mm):
        raise SpecificationError(
            f"Variant '{vid}': belly_diameter must be the widest point of the bowl "
            "(wider than base_diameter and the rim)."
        )
    r_lo, r_up, z_lip, _cx, _cz = dims._arcs()
    if dims.belly_height_mm >= r_lo:
        raise SpecificationError(
            f"Variant '{vid}': the base ({2 * dims.base_radius_mm} mm) is too narrow for a "
            f"spherical lower body with belly_height {dims.belly_height_mm} mm (overhang)."
        )
    if r_up <= dims.lip_radius_mm or not dims.belly_height_mm < z_lip < h:
        raise SpecificationError(
            f"Variant '{vid}': top_diameter/lip_radius leave no convex upper arc to the opening."
        )
    if 2 * dims.belly_radius_mm > min(max_diameter, bed_size):
        raise SpecificationError(
            f"Variant '{vid}': belly_diameter {2 * dims.belly_radius_mm} mm exceeds "
            f"outer_diameter_max/printer bed ({min(max_diameter, bed_size)} mm)."
        )
    if dims.groove_count < 3 or not 0 <= dims.groove_depth_mm <= w:
        raise SpecificationError(
            f"Variant '{vid}': groove_count must be >= 3 and 0 <= groove_depth <= wall_thickness."
        )
    if dims.groove_fade_height_mm <= 0 or dims.groove_top_fade_height_mm <= 0:
        raise SpecificationError(
            f"Variant '{vid}': groove_fade_height and groove_top_fade_height must be > 0."
        )
    z_if = dims.interface_start_mm()
    if z_if > h - dims.seat_chamfer_mm - _INTERFACE_BAND_MM + 0.01:
        raise SpecificationError(
            f"Variant '{vid}': the inner wall reaches the insert-interface radius only at "
            f"z={z_if:.1f} mm — too close to the seat; widen top_diameter."
        )

    # FDM: steepest downward-facing slope of the textured outer surface (lower
    # body widens upwards) and of the inner wall (shoulder narrows upwards).
    zs = np.arange(_Z_STEP_MM, h - _Z_STEP_MM, _Z_STEP_MM)
    thetas = np.linspace(0, 2 * math.pi, _THETA_SAMPLES, endpoint=False)
    dz = 1e-3
    def ring(z: float) -> np.ndarray:
        phi = math.radians(dims.groove_twist_deg) * z / h
        g = (1 - np.cos(dims.groove_count * (thetas - phi))) / 2
        return dims.outer_radius(z) - dims.groove_amplitude(z) * g

    max_out = max(float(((ring(z + dz) - ring(z - dz)) / (2 * dz)).max()) for z in zs)
    max_in = max(
        -(dims.inner_radius(z + dz) - dims.inner_radius(z - dz)) / (2 * dz) for z in zs
    )
    limit = math.tan(math.radians(max_overhang_deg))
    if max_out > limit or max_in > limit:
        raise SpecificationError(
            f"Variant '{vid}': bowl walls overhang "
            f"{math.degrees(math.atan(max(max_out, max_in))):.1f} deg (> {max_overhang_deg}) — "
            "lower the base/belly radius difference, raise belly_height, or reduce the grooves."
        )

    # The inner wall may thicken towards the insert interface but never get
    # thinner than wall_thickness: it is never outside the offset profile.
    thinning = max(dims.inner_radius(z) - dims.offset_inner_radius(z)
                   for z in zs if floor_thickness <= z < z_if)
    if thinning > 1e-9:
        raise SpecificationError(
            f"Variant '{vid}': the bowl wall would come within fit_clearance of the insert "
            f"(wall thinner than wall_thickness by {thinning:.2f} mm) — widen the bowl."
        )

    # Insert compatibility: radial gap to the unchanged insert, below the
    # interface zone (from there up the wall is exactly the cylinder's).
    gaps = [
        dims.inner_radius(z) - _insert_envelope_radius(z, f)
        for z in zs
        if floor_thickness <= z < z_if
    ]
    band_gap = dims.interface_radius_mm - f.insert_outer_radius_mm
    min_gap = min([*gaps, band_gap])
    if min_gap < fit_clearance - 1e-6:
        raise SpecificationError(
            f"Variant '{vid}': the bowl comes within {min_gap:.2f} mm of the insert "
            f"(< fit_clearance {fit_clearance} mm) — widen the bowl near its base."
        )
    floor_r = dims.inner_radius(floor_thickness)
    if floor_r <= f.wick_column_radius_mm + fit_clearance:
        raise SpecificationError(
            f"Variant '{vid}': the bowl floor (inner radius {floor_r:.1f} mm) is narrower than "
            "the wick column."
        )
    return BowlDimensions(
        **{
            **dims.__dict__,
            "max_outer_slope_deg": math.degrees(math.atan(max_out)),
            "max_inner_slope_deg": math.degrees(math.atan(max(0.0, max_in))),
            "min_insert_clearance_mm": min_gap,
            "floor_inner_radius_mm": floor_r,
        }
    )


# --- Petal Crown -------------------------------------------------------------


def _smoothstep(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


@dataclass(frozen=True)
class PetalDimensions(_InnerWall):
    """Analytic description of a Petal Crown reservoir (assembled position).

    Outer surface r(θ, z) = cup profile R0(z) + petal relief (≥ 0). The
    relief is the maximum over the rows of (activation × petal height);
    lower rows lie further out, so every petal edge is a step INWARDS going
    up (upward-facing). Above the reservoir height only the top row exists:
    its top edge is the crown's scalloped rim.
    """

    reservoir_height_mm: float
    base_radius_mm: float
    top_radius_mm: float
    """Cup profile radius at the reservoir height (the crown starts here)."""
    base_curve: float
    interface_radius_mm: float
    wall_thickness_mm: float
    crown_height_mm: float
    crown_flare_mm: float
    crown_dip_mm: float
    petal_count: int
    petal_rows: int
    petal_first_row_height_mm: float
    petal_arch_mm: float
    petal_relief_mm: float
    petal_bulge_mm: float
    petal_bulge_fade_mm: float
    vein_count: int
    vein_depth_mm: float
    floor_thickness_mm: float
    smooth_base_height_mm: float
    seat_chamfer_mm: float
    belly_radius_mm: float = 0.0
    """Largest outer radius of the textured surface (the measured diameter / 2)."""
    max_outer_slope_deg: float = 0.0
    max_inner_slope_deg: float = 0.0
    min_insert_clearance_mm: float = 0.0
    floor_inner_radius_mm: float = 0.0
    groove_count: int = 0
    groove_depth_mm: float = 0.0

    # --- profile ----------------------------------------------------------

    @property
    def crown_top_mm(self) -> float:
        return self.reservoir_height_mm + self.crown_height_mm

    def outer_radius(self, z: float) -> float:
        """Smooth cup profile R0(z) (a lower bound of the petal surface)."""
        h = self.reservoir_height_mm
        if z <= h:
            return self.top_radius_mm - (self.top_radius_mm - self.base_radius_mm) * (1 - z / h) ** self.base_curve
        s = (z - h) / self.crown_height_mm
        return self.top_radius_mm + self.crown_flare_mm * s * s

    def outer_slope(self, z: float) -> float:
        h = self.reservoir_height_mm
        if z <= h:
            n = self.base_curve
            return (self.top_radius_mm - self.base_radius_mm) * n / h * (1 - z / h) ** (n - 1)
        return 2 * self.crown_flare_mm * (z - h) / self.crown_height_mm**2

    def groove_amplitude(self, z: float) -> float:
        """No grooves cut into the profile: the petal relief only adds material."""
        return 0.0

    def _interface_search_floor_mm(self) -> float:
        return self.floor_thickness_mm

    def inner_radius(self, z: float) -> float:
        """Inner wall: the offset cup profile (it may narrow towards the base,
        following the insert's funnel — clearance checked by derive_petal),
        pulled in to the insert interface by the printable cone near the
        seat; where the offset is outside the interface radius the wall is
        never closer to the insert than that radius."""
        off = self.offset_inner_radius(z)
        wall = _smin(off, self.interface_cone_radius(z), _CONE_BLEND_MM)
        return max(wall, self.interface_radius_mm) if off >= self.interface_radius_mm else wall

    def crown_inner_radius(self, z: float) -> float:
        """Inner face of the crown above the reservoir: profile minus the wall."""
        return self.outer_radius(z) - self.wall_thickness_mm

    # --- petals -----------------------------------------------------------

    def row_tips_mm(self) -> tuple[float, ...]:
        """Tip height of each row, lowest (outermost) first; the top row's tips
        are the crown top."""
        n, z0, z1 = self.petal_rows, self.petal_first_row_height_mm, self.crown_top_mm
        return tuple(z0 + k * (z1 - z0) / (n - 1) for k in range(n))

    def _row(self, k: int, theta: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """(u across the petal in -1..1, top edge z) of row k at angles theta."""
        pitch = 2 * math.pi / self.petal_count
        a = np.mod(theta / pitch - 0.5 * (k % 2), 1.0)
        u = 2 * a - 1
        tip = self.row_tips_mm()[k]
        arch = self.crown_height_mm - self.crown_dip_mm if k == self.petal_rows - 1 else self.petal_arch_mm
        return u, tip - arch * (1 - np.sqrt(np.clip(1 - u * u, 0.0, 1.0)))

    def top_edge(self, theta: np.ndarray | float) -> np.ndarray:
        """Crown rim z(θ): the top row's petal edge."""
        return self._row(self.petal_rows - 1, np.asarray(theta, dtype=float))[1]

    def relief(self, theta: np.ndarray | float, z: np.ndarray | float) -> np.ndarray:
        """Petal relief (≥ 0) added to R0(z); broadcasting over theta and z."""
        theta, z = np.broadcast_arrays(np.asarray(theta, float), np.asarray(z, float))
        out = np.zeros(theta.shape)
        for k in range(self.petal_rows):
            u, zt = self._row(k, theta)
            s = np.sqrt(np.clip(1 - u * u, 0.0, 1.0))
            w = np.clip((zt - z) / self.petal_bulge_fade_mm, 0.0, 1.0)
            vein = (1 - np.cos(math.pi * self.vein_count * (u + 1))) / 2
            height = ((self.petal_rows - 1 - k) * self.petal_relief_mm
                      + (self.petal_bulge_mm - self.vein_depth_mm * vein) * s * w)
            out = np.maximum(out, _smoothstep((zt - z) / PETAL_EDGE_MM) * height)
        return out

    def surface_radius(self, theta: np.ndarray | float, z: np.ndarray | float) -> np.ndarray:
        r0 = np.vectorize(self.outer_radius)(z)
        return r0 + self.relief(theta, z)


def derive_petal(
    form: FormSpec,
    functional: Any,
    *,
    variant_id: str,
    floor_thickness: float,
    fit_clearance: float,
    max_overhang_deg: float,
    max_diameter: float,
    bed_size: float,
) -> PetalDimensions:
    """Check a Petal Crown against the fixed insert interface and FDM rules.

    Raises SpecificationError instead of adjusting any value.
    """
    f = functional
    h = f.reservoir_height_mm
    get = form.get
    w = get("wall_thickness")
    vid = variant_id
    dims = PetalDimensions(
        reservoir_height_mm=h,
        base_radius_mm=get("base_diameter") / 2,
        top_radius_mm=get("top_diameter") / 2,
        base_curve=get("base_curve"),
        interface_radius_mm=f.reservoir_inner_radius_mm,
        wall_thickness_mm=w,
        crown_height_mm=get("crown_height"),
        crown_flare_mm=get("crown_flare"),
        crown_dip_mm=get("crown_dip_height"),
        petal_count=int(get("petal_count")),
        petal_rows=int(get("petal_rows")),
        petal_first_row_height_mm=get("petal_first_row_height"),
        petal_arch_mm=get("petal_arch_height"),
        petal_relief_mm=get("petal_relief"),
        petal_bulge_mm=get("petal_bulge"),
        petal_bulge_fade_mm=get("petal_bulge_fade"),
        vein_count=int(get("vein_count")),
        vein_depth_mm=get("vein_depth"),
        floor_thickness_mm=floor_thickness,
        smooth_base_height_mm=floor_thickness + _SMOOTH_BASE_ABOVE_FLOOR_MM,
        seat_chamfer_mm=f.seat_radius_mm - f.reservoir_inner_radius_mm,
    )
    if abs(w - (f.wall_outer_radius_mm - f.reservoir_inner_radius_mm)) > 1e-9:
        raise SpecificationError(
            f"Variant '{vid}': petal_crown wall_thickness ({w} mm) must equal the system "
            f"wall_thickness ({f.wall_outer_radius_mm - f.reservoir_inner_radius_mm} mm).")
    if not 0 < dims.base_radius_mm < dims.top_radius_mm or dims.base_curve < 1:
        raise SpecificationError(
            f"Variant '{vid}': petal_crown needs 0 < base_diameter < top_diameter and base_curve >= 1.")
    if dims.top_radius_mm - w < f.wall_outer_radius_mm:
        raise SpecificationError(
            f"Variant '{vid}': petal_crown top_diameter too small — the crown's inner face "
            f"({dims.top_radius_mm - w:.1f} mm) must stay outside the insert rim face "
            f"(wall outer radius {f.wall_outer_radius_mm} mm).")
    if not 0 < dims.crown_dip_mm < dims.crown_height_mm or dims.crown_flare_mm < 0:
        raise SpecificationError(
            f"Variant '{vid}': petal_crown needs 0 < crown_dip_height < crown_height and crown_flare >= 0.")
    if dims.petal_count < 3 or dims.petal_rows < 2 or dims.vein_count < 1:
        raise SpecificationError(
            f"Variant '{vid}': petal_crown needs petal_count >= 3, petal_rows >= 2, vein_count >= 1.")
    tips = dims.row_tips_mm()
    if not floor_thickness < tips[0] < tips[-2] <= h if len(tips) > 2 else not floor_thickness < tips[0] <= h:
        raise SpecificationError(
            f"Variant '{vid}': petal rows must have their tips between the floor and the reservoir "
            f"top (only the top row forms the crown): tips {[round(t, 1) for t in tips]}.")
    if not 0 < dims.petal_arch_mm < tips[0] or dims.petal_bulge_fade_mm <= 0:
        raise SpecificationError(
            f"Variant '{vid}': petal_arch_height must be > 0 and below the first row's tips; "
            "petal_bulge_fade > 0.")
    if dims.petal_relief_mm < 0 or not 0 <= dims.vein_depth_mm <= dims.petal_bulge_mm:
        raise SpecificationError(
            f"Variant '{vid}': petal_relief >= 0 and 0 <= vein_depth <= petal_bulge (relief never "
            "cuts into the wall).")

    # Sampled surface: largest radius, FDM slope (outer face up to the crown
    # rim, inner wall, crown inner face).
    thetas = np.linspace(0, 2 * math.pi, _THETA_SAMPLES, endpoint=False)
    zs = np.arange(0.0, dims.crown_top_mm + _Z_STEP_MM, _Z_STEP_MM)
    rim = dims.top_edge(thetas)
    r0 = np.array([dims.outer_radius(float(z)) for z in zs])
    rel = dims.relief(thetas[None, :], zs[:, None])
    surf = r0[:, None] + rel
    alive = zs[:, None] <= rim[None, :]
    surf_alive = np.where(alive, surf, -np.inf)
    r_max = float(surf_alive.max())
    dz = np.diff(zs)[:, None]
    slope = np.where(alive[1:] & alive[:-1], (surf[1:] - surf[:-1]) / dz, -np.inf)
    max_out = float(slope.max())
    zw = zs[(zs >= floor_thickness) & (zs <= h - _Z_STEP_MM)]
    max_in = max(-(dims.inner_radius(float(z) + 1e-3) - dims.inner_radius(float(z) - 1e-3)) / 2e-3
                 for z in zw)
    max_crown_in = max(dims.outer_slope(float(z)) for z in zs if z >= h)
    limit = math.tan(math.radians(max_overhang_deg))
    worst = max(max_out, max_in, max_crown_in)
    if worst > limit:
        raise SpecificationError(
            f"Variant '{vid}': petal_crown surfaces overhang {math.degrees(math.atan(worst)):.1f} deg "
            f"(> {max_overhang_deg}) — reduce base_curve, crown_flare or the base/top difference.")
    if 2 * r_max > min(max_diameter, bed_size):
        raise SpecificationError(
            f"Variant '{vid}': petal_crown is {2 * r_max:.1f} mm wide (> outer_diameter_max / "
            f"printer bed {min(max_diameter, bed_size)} mm).")

    z_if = dims.interface_start_mm()
    if z_if > h - dims.seat_chamfer_mm - _INTERFACE_BAND_MM + 0.01:
        raise SpecificationError(
            f"Variant '{vid}': the inner wall reaches the insert-interface radius only at "
            f"z={z_if:.1f} mm — too close to the seat; widen top_diameter.")
    thinning = max(dims.inner_radius(float(z)) - dims.offset_inner_radius(float(z))
                   for z in zw if z < z_if)
    if thinning > 1e-9:
        raise SpecificationError(
            f"Variant '{vid}': the wall would be thinner than wall_thickness by {thinning:.2f} mm "
            "near the insert — widen the cup.")
    gaps = [dims.inner_radius(float(z)) - _insert_envelope_radius(float(z), f) for z in zw if z < z_if]
    band_gap = dims.interface_radius_mm - f.insert_outer_radius_mm
    rim_gap = dims.crown_inner_radius(h) - f.insert_outer_radius_mm
    min_gap = min([*gaps, band_gap, rim_gap])
    if min_gap < fit_clearance - 1e-6:
        raise SpecificationError(
            f"Variant '{vid}': the cup comes within {min_gap:.2f} mm of the insert "
            f"(< fit_clearance {fit_clearance} mm) — widen the base or lower base_curve.")
    floor_r = dims.inner_radius(floor_thickness)
    if floor_r <= f.wick_column_radius_mm + fit_clearance:
        raise SpecificationError(
            f"Variant '{vid}': the cup floor (inner radius {floor_r:.1f} mm) is narrower than the wick column.")
    return PetalDimensions(**{
        **dims.__dict__,
        "belly_radius_mm": r_max,
        "max_outer_slope_deg": math.degrees(math.atan(max(0.0, max(max_out, max_crown_in)))),
        "max_inner_slope_deg": math.degrees(math.atan(max(0.0, max_in))),
        "min_insert_clearance_mm": min_gap,
        "floor_inner_radius_mm": floor_r,
    })
