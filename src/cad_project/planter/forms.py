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
  flat base to the rim. Profile: a spherical arc from the base up to the
  belly (the flat base is a chord of the sphere, not a visible foot), a
  convex arc from the belly towards the rim and a small concave fillet into
  the vertical rim band (tangent everywhere). Fine spiral grooves fade out
  towards the base and the smooth rim.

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
FORM_TYPES = (FORM_CYLINDER, FORM_ORGANIC_BOWL)

_BOWL_FIELDS = (
    "base_diameter",
    "belly_diameter",
    "belly_height",
    "rim_band_height",
    "wall_thickness",
    "groove_count",
    "groove_depth",
    "groove_twist_deg",
    "groove_fade_height",
    "rim_fillet_radius",
)

# Groove-free base above the floor: room for the embossed label, built from
# exact cones so the label never meets a B-spline skin (OCCT booleans of text
# against B-spline faces were wrong — see the occt-pitfalls skill).
_SMOOTH_BASE_ABOVE_FLOOR_MM = 2.0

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
    missing = [k for k in _BOWL_FIELDS if k not in raw]
    if missing:
        raise SpecificationError(
            f"{source}: variant '{variant_id}' form 'organic_bowl' is missing field(s) "
            f"{missing}. Refusing to guess shape values."
        )
    return FormSpec(
        type=FORM_ORGANIC_BOWL,
        params=tuple((k, float(raw[k])) for k in _BOWL_FIELDS),
        render_color=rgb,  # type: ignore[arg-type]
    )


@dataclass(frozen=True)
class BowlDimensions:
    """Analytic description of an Organic Bowl reservoir (assembled position)."""

    reservoir_height_mm: float
    base_radius_mm: float
    belly_radius_mm: float
    belly_height_mm: float
    rim_radius_mm: float
    rim_band_start_mm: float
    wall_thickness_mm: float
    groove_count: int
    groove_depth_mm: float
    groove_twist_deg: float
    groove_fade_height_mm: float
    rim_fillet_radius_mm: float
    floor_thickness_mm: float
    smooth_base_height_mm: float
    """Below this height the bowl is groove-free and built from exact cones
    (floor + embossed label); grooves fade in above it."""
    seat_chamfer_mm: float
    max_outer_slope_deg: float
    max_inner_slope_deg: float
    min_insert_clearance_mm: float
    floor_inner_radius_mm: float

    # --- profile functions (pure, used by the builder and the checks) -------

    def _arcs(self) -> tuple[float, float, float, float]:
        """(lower arc radius, upper arc radius, upper arc → fillet tangent z,
        fillet centre r) of the profile.

        Lower arc: circle through the base point with a vertical tangent at
        the belly. Upper: circle with a vertical tangent at the belly, then a
        concave fillet tangent to it and to the vertical rim band at its start
        (radii add up to the single arc that would join belly and band).
        """
        dr_lo = self.belly_radius_mm - self.base_radius_mm
        r_lo = (self.belly_height_mm**2 + dr_lo**2) / (2 * dr_lo)
        dr_up = self.belly_radius_mm - self.rim_radius_mm
        dz_up = self.rim_band_start_mm - self.belly_height_mm
        r_up = (dz_up**2 + dr_up**2) / (2 * dr_up) - self.rim_fillet_radius_mm
        z_t = self.belly_height_mm + r_up * dz_up / (r_up + self.rim_fillet_radius_mm)
        return r_lo, r_up, z_t, self.rim_radius_mm + self.rim_fillet_radius_mm

    def outer_radius(self, z: float) -> float:
        """Smooth (groove-free) outer profile r(z)."""
        r_lo, r_up, z_t, c_f = self._arcs()
        zb, rb = self.belly_height_mm, self.belly_radius_mm
        if z <= zb:
            return rb - r_lo + math.sqrt(max(0.0, r_lo**2 - (zb - z) ** 2))
        if z <= z_t:
            return rb - r_up + math.sqrt(max(0.0, r_up**2 - (z - zb) ** 2))
        if z <= self.rim_band_start_mm:
            rf = self.rim_fillet_radius_mm
            return c_f - math.sqrt(max(0.0, rf**2 - (z - self.rim_band_start_mm) ** 2))
        return self.rim_radius_mm

    def outer_slope(self, z: float) -> float:
        """dr/dz of the smooth outer profile (analytic)."""
        r_lo, r_up, z_t, _c = self._arcs()
        zb = self.belly_height_mm
        if z <= zb:
            u = zb - z
            return u / math.sqrt(max(1e-12, r_lo**2 - u**2))
        if z <= z_t:
            u = z - zb
            return -u / math.sqrt(max(1e-12, r_up**2 - u**2))
        if z <= self.rim_band_start_mm:
            u = self.rim_band_start_mm - z
            return -u / math.sqrt(max(1e-12, self.rim_fillet_radius_mm**2 - u**2))
        return 0.0

    def groove_window(self, z: float) -> float:
        """0..1 groove intensity: smoothstep fade-in above the base and fade-out
        below the rim band (flat base, smooth rim)."""
        lo, hi = self.smooth_base_height_mm, self.rim_band_start_mm - 2.0
        if z <= lo or z >= hi:
            return 0.0
        a = min(1.0, (z - lo) / self.groove_fade_height_mm)
        b = min(1.0, (hi - z) / self.groove_fade_height_mm)
        return (a * a * (3 - 2 * a)) * (b * b * (3 - 2 * b))

    def textured_radius(self, theta: float, z: float) -> float:
        """Outer surface with spiral grooves (depth × window × (1−cos N(θ−φ(z)))/2)."""
        phi = math.radians(self.groove_twist_deg) * z / self.reservoir_height_mm
        g = (1 - math.cos(self.groove_count * (theta - phi))) / 2
        return self.outer_radius(z) - self.groove_depth_mm * self.groove_window(z) * g

    def inner_radius(self, z: float) -> float:
        """Inner wall: the outer profile offset by (groove + wall) along its normal;
        exactly ``rim_radius − wall`` in the rim band."""
        thick = self.groove_depth_mm * self.groove_window(z) + self.wall_thickness_mm
        return self.outer_radius(z) - thick * math.sqrt(1 + self.outer_slope(z) ** 2)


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
        rim_radius_mm=f.reservoir_inner_radius_mm + w,
        rim_band_start_mm=h - get("rim_band_height"),
        wall_thickness_mm=w,
        groove_count=int(get("groove_count")),
        groove_depth_mm=get("groove_depth"),
        groove_twist_deg=get("groove_twist_deg"),
        groove_fade_height_mm=get("groove_fade_height"),
        rim_fillet_radius_mm=get("rim_fillet_radius"),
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
    if not 0 < dims.belly_height_mm < dims.rim_band_start_mm:
        raise SpecificationError(f"Variant '{vid}': belly_height must be inside the bowl height.")
    if dims.belly_radius_mm <= max(dims.base_radius_mm, dims.rim_radius_mm):
        raise SpecificationError(
            f"Variant '{vid}': belly_diameter must be the widest point of the bowl "
            "(wider than base_diameter and the rim)."
        )
    r_lo, r_up, _z_t, _c = dims._arcs()
    if dims.belly_height_mm >= r_lo:
        raise SpecificationError(
            f"Variant '{vid}': the base ({2 * dims.base_radius_mm} mm) is too narrow for a "
            f"spherical lower body with belly_height {dims.belly_height_mm} mm (overhang)."
        )
    if dims.rim_fillet_radius_mm <= 0 or r_up <= 0:
        raise SpecificationError(
            f"Variant '{vid}': rim_fillet_radius must be > 0 and leave a convex upper arc."
        )
    if 2 * dims.belly_radius_mm > min(max_diameter, bed_size):
        raise SpecificationError(
            f"Variant '{vid}': belly_diameter {2 * dims.belly_radius_mm} mm exceeds "
            f"outer_diameter_max/printer bed ({min(max_diameter, bed_size)} mm)."
        )
    if get("rim_band_height") < dims.seat_chamfer_mm + 2 * w:
        raise SpecificationError(
            f"Variant '{vid}': rim_band_height must be >= seat chamfer + 2 walls "
            f"({dims.seat_chamfer_mm + 2 * w} mm)."
        )
    if dims.groove_count < 3 or not 0 <= dims.groove_depth_mm <= w:
        raise SpecificationError(
            f"Variant '{vid}': groove_count must be >= 3 and 0 <= groove_depth <= wall_thickness."
        )
    if dims.groove_fade_height_mm <= 0:
        raise SpecificationError(f"Variant '{vid}': groove_fade_height must be > 0.")

    # FDM: steepest downward-facing slope of the textured outer surface (lower
    # body widens upwards) and of the inner wall (shoulder narrows upwards).
    zs = np.arange(_Z_STEP_MM, h - _Z_STEP_MM, _Z_STEP_MM)
    thetas = np.linspace(0, 2 * math.pi, _THETA_SAMPLES, endpoint=False)
    dz = 1e-3
    def ring(z: float) -> np.ndarray:
        phi = math.radians(dims.groove_twist_deg) * z / h
        g = (1 - np.cos(dims.groove_count * (thetas - phi))) / 2
        return dims.outer_radius(z) - dims.groove_depth_mm * dims.groove_window(z) * g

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

    # Insert compatibility: radial gap to the unchanged insert, below the
    # rim band (the band itself is identical to the cylinder's seat interface).
    gaps = [
        dims.inner_radius(z) - _insert_envelope_radius(z, f)
        for z in zs
        if floor_thickness <= z < dims.rim_band_start_mm
    ]
    band_gap = (dims.rim_radius_mm - w) - f.insert_outer_radius_mm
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
