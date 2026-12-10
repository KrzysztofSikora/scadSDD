"""Rose Bloom (v5.5.0) — the reservoir as a smooth functional cup wrapped in
real rose petals built from ONE parametric petal module.

Two logical bodies form one solid:

* the **functional cup** — the Petal Crown cup profile R0(z) (base/top
  diameter, ``base_curve``), wall ``wall_thickness``, flat closed floor and
  exactly the unchanged insert interface (``reservoir_inner_radius`` + 45 deg
  seat). It ends at the reservoir height in a flat, perfectly round rim:
  the opening never takes the petal shape;
* the **petals** — each one a thin curved sheet (real thickness, not a
  radial deformation of the cup), described by a parametric surface over
  (u, v): u across the petal (-1 = left edge, +1 = right edge), v from the
  root (0) to the free top edge (1). Its root is embedded in the cup wall
  (never reaching the cavity), above it the sheet leaves the cup and flares
  out, so between a petal and whatever lies behind it there is an open gap
  facing upwards — no closed pockets, no ceilings.

Petal surface (one petal of a layer, centred at angle φ, root at z0)::

    a(u)   = u − asymmetry·(1 − u²)                  (top-edge peak off centre)
    top(u) = H − arch·a² − wave·(1 − cos(2π·f·u + phase))/2
    z      = z0 + v·top(u)
    w(v)   = base_width + (width − base_width)·v^p − corner rounding
    s      = (z − z0) / H                           (height above the root)
    d(s)   = D·s^k,  D = tan(flare)·H / k            (vertical curvature)
    r      = R0(z) + offset(v) + d(s) + hcurv·(1 − u²)·s
             − u·(w/2)·tan(twist)·s + curl·c(|u|)·s³ (sides roll outwards)
    θ      = φ + u·(w/2) / r(u = 0)

The inner face is the outer one moved inwards along the surface normal by
the sheet thickness, which tapers to ``petal_root_thickness`` at the
embedded root. Petals of a layer get small deterministic differences
(``variation`` with a fixed ``seed``: height, width, wave phase, twist,
flare, curvature) — the same parameters always give the same solid.

:func:`derive_rose_bloom` checks a configuration against the insert and the
FDM rules (it raises :class:`SpecificationError`, never adjusts a value);
the solid is built by ``model._build_rose_bloom_reservoir``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np

from cad_project.parameters import SpecificationError
from cad_project.planter.forms import (
    _CONE_BLEND_MM,
    _INTERFACE_BAND_MM,
    _INTERFACE_CONE_DEG,
    _SMOOTH_BASE_ABOVE_FLOOR_MM,
    _Z_STEP_MM,
    FORM_ROSE_BLOOM,
    _smin,
    check_cup_insert_fit,
)

__all__ = ["FORM_ROSE_BLOOM", "RoseBloomDimensions", "derive_rose_bloom", "parse_bloom", "petal_grids"]

BODY_FIELDS = ("base_diameter", "top_diameter", "base_curve", "wall_thickness", "surface_resolution")
PETAL_FIELDS = (
    "petal_height",
    "petal_width",
    "petal_base_width",
    "petal_thickness",
    "petal_root_thickness",
    "vertical_curvature",
    "horizontal_curvature",
    "radial_offset",
    "flare_angle",
    "width_profile_exponent",
    "rim_arch_depth",
    "rim_wave_amplitude",
    "rim_wave_frequency",
    "rim_wave_phase",
    "petal_twist",
    "petal_asymmetry",
    "edge_rounding",
    "edge_curl",
    "overlap_ratio",
)
LAYER_FIELDS = ("name", "count", "angle_offset", "base_height")
VARIATION_FIELDS = ("seed", "height", "width", "wave_phase", "twist", "flare", "curvature")
TEXTURE_FIELDS = ("texture_enabled", "texture_amplitude", "texture_frequency", "texture_resolution")

# Root of a petal: its outer face starts this far INSIDE the cup surface
# (the root is welded into the wall, never a step standing on it) and
# reaches radial_offset / full thickness over this height.
ROOT_EMBED_MM = 0.3
ROOT_HEIGHT_MM = 10.0
# Material that must stay between a petal root and the cavity (mm).
MIN_ROOT_SKIN_MM = 0.4
# The side wings start rolling outwards at this |u|.
_CURL_START_U = 0.55
# Width (mm) of the C1 blend where a tucked petal edge comes to rest on the cup.
_TUCK_BLEND_MM = 1.0
# Grid rows per mm of petal height (the columns are surface_resolution).
_ROWS_PER_MM = 0.4
_MIN_ROWS = 16
_CHECK_ROW_FACTOR = 4
_TEXTURE_ROOT_FADE_MM = 8.0
_TEXTURE_SIDE_FADE_U = 0.15
_TEXTURE_EDGE_FADE_MM = 3.0
_TEXTURE_LIFT_FADE_MM = 2.0


@dataclass(frozen=True)
class PetalModule:
    """One petal (all lengths mm, angles deg) — see the module docstring."""

    height_mm: float
    width_mm: float
    base_width_mm: float
    thickness_mm: float
    root_thickness_mm: float
    vertical_curvature: float
    horizontal_curvature_mm: float
    radial_offset_mm: float
    flare_angle_deg: float
    width_profile_exponent: float
    rim_arch_depth_mm: float
    rim_wave_amplitude_mm: float
    rim_wave_frequency: float
    rim_wave_phase_deg: float
    twist_deg: float
    asymmetry: float
    edge_rounding_mm: float
    edge_curl_mm: float
    overlap_ratio: float

    @property
    def flare_depth_mm(self) -> float:
        """D: how far the top edge stands out from the root line (vertical curvature)."""
        return math.tan(math.radians(self.flare_angle_deg)) * self.height_mm / self.vertical_curvature


_PETAL_ATTR = dict(zip(PETAL_FIELDS, (
    "height_mm", "width_mm", "base_width_mm", "thickness_mm", "root_thickness_mm",
    "vertical_curvature", "horizontal_curvature_mm", "radial_offset_mm", "flare_angle_deg",
    "width_profile_exponent", "rim_arch_depth_mm", "rim_wave_amplitude_mm", "rim_wave_frequency",
    "rim_wave_phase_deg", "twist_deg", "asymmetry", "edge_rounding_mm", "edge_curl_mm",
    "overlap_ratio"), strict=True))


@dataclass(frozen=True)
class PetalLayer:
    name: str
    count: int
    angle_offset_deg: float
    base_height_mm: float
    petal: PetalModule


@dataclass(frozen=True)
class Variation:
    """Relative (height, width, flare, curvature) or absolute (wave phase deg,
    twist deg) amplitudes of the per-petal differences, drawn uniformly in
    [-a, a] from ``seed`` (deterministic)."""

    seed: int
    height: float
    width: float
    wave_phase_deg: float
    twist_deg: float
    flare: float
    curvature: float


@dataclass(frozen=True)
class BloomTexture:
    enabled: bool
    amplitude_mm: float
    frequency: float
    resolution: float


@dataclass(frozen=True)
class BloomSpec:
    """The parsed ``form`` of a rose_bloom variant (petal part)."""

    surface_resolution: int
    layers: tuple[PetalLayer, ...]
    variation: Variation
    texture: BloomTexture


@dataclass(frozen=True)
class PlacedPetal:
    layer: int
    index: int
    angle_deg: float
    base_height_mm: float
    petal: PetalModule


def _num(raw: dict, key: str, where: str) -> float:
    if key not in raw:
        raise SpecificationError(f"{where}: missing field '{key}'. Refusing to guess shape values.")
    return float(raw[key])


def parse_bloom(raw: dict, source: str, variant_id: str) -> BloomSpec:
    where = f"{source}: variant '{variant_id}' form 'rose_bloom'"
    defaults = raw.get("petal")
    layers_raw = raw.get("layers")
    if not isinstance(defaults, dict) or not isinstance(layers_raw, list) or not layers_raw:
        raise SpecificationError(f"{where}: needs a 'petal' mapping (module defaults) and a "
                                 "non-empty 'layers' list.")
    unknown = [k for k in defaults if k not in PETAL_FIELDS]
    if unknown:
        raise SpecificationError(f"{where}: unknown petal field(s) {unknown}.")
    layers = []
    for i, lr in enumerate(layers_raw):
        lw = f"{where} layer {i}"
        if not isinstance(lr, dict):
            raise SpecificationError(f"{lw}: must be a mapping.")
        extra = [k for k in lr if k not in LAYER_FIELDS and k not in PETAL_FIELDS]
        if extra:
            raise SpecificationError(f"{lw}: unknown field(s) {extra}.")
        merged = {**defaults, **{k: v for k, v in lr.items() if k in PETAL_FIELDS}}
        petal = PetalModule(**{_PETAL_ATTR[k]: _num(merged, k, lw) for k in PETAL_FIELDS})
        if "name" not in lr:
            raise SpecificationError(f"{lw}: missing field 'name'.")
        layers.append(PetalLayer(
            name=str(lr["name"]),
            count=int(_num(lr, "count", lw)),
            angle_offset_deg=_num(lr, "angle_offset", lw),
            base_height_mm=_num(lr, "base_height", lw),
            petal=petal,
        ))
    var = raw.get("variation")
    tex = raw.get("texture")
    if not isinstance(var, dict) or not isinstance(tex, dict):
        raise SpecificationError(f"{where}: needs 'variation' and 'texture' mappings.")
    variation = Variation(
        seed=int(_num(var, "seed", where)),
        height=_num(var, "height", where),
        width=_num(var, "width", where),
        wave_phase_deg=_num(var, "wave_phase", where),
        twist_deg=_num(var, "twist", where),
        flare=_num(var, "flare", where),
        curvature=_num(var, "curvature", where),
    )
    if "texture_enabled" not in tex:
        raise SpecificationError(f"{where}: missing field 'texture_enabled'.")
    texture = BloomTexture(
        enabled=bool(tex["texture_enabled"]),
        amplitude_mm=_num(tex, "texture_amplitude", where),
        frequency=_num(tex, "texture_frequency", where),
        resolution=_num(tex, "texture_resolution", where),
    )
    return BloomSpec(
        surface_resolution=int(_num(raw, "surface_resolution", where)),
        layers=tuple(layers),
        variation=variation,
        texture=texture,
    )


def placed_petals(spec: BloomSpec) -> tuple[PlacedPetal, ...]:
    """Every petal of every layer with its deterministic differences."""
    rng = np.random.default_rng(spec.variation.seed)
    v = spec.variation
    out = []
    for li, layer in enumerate(spec.layers):
        for j in range(layer.count):
            dh, dw, dph, dtw, dfl, dcu = rng.uniform(-1.0, 1.0, 6)
            m = layer.petal
            petal = replace(
                m,
                height_mm=m.height_mm * (1 + v.height * dh),
                width_mm=m.width_mm * (1 + v.width * dw),
                base_width_mm=m.base_width_mm * (1 + v.width * dw),
                rim_wave_phase_deg=m.rim_wave_phase_deg + v.wave_phase_deg * dph,
                twist_deg=m.twist_deg + v.twist_deg * dtw,
                flare_angle_deg=m.flare_angle_deg * (1 + v.flare * dfl),
                horizontal_curvature_mm=m.horizontal_curvature_mm * (1 + v.curvature * dcu),
            )
            out.append(PlacedPetal(li, j, layer.angle_offset_deg + 360.0 * j / layer.count,
                                   layer.base_height_mm, petal))
    return tuple(out)


def _soft_positive(x: np.ndarray, k: float) -> np.ndarray:
    """C1 max(x, 0): exactly x for x >= k, 0 for x <= -k."""
    return np.where(x >= k, x, np.where(x <= -k, 0.0, (x + k) ** 2 / (4 * k)))


def _smoothstep(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def petal_columns(spec: BloomSpec) -> int:
    """Grid columns across a petal: ``surface_resolution``, or enough for
    ``texture_resolution`` columns per vein when the texture is on."""
    tex = spec.texture
    if not tex.enabled:
        return spec.surface_resolution
    return max(spec.surface_resolution, math.ceil(tex.frequency * tex.resolution) + 1)


def texture_displacement(petal: PetalModule, texture: BloomTexture, u: np.ndarray,
                         v: np.ndarray) -> np.ndarray:
    """Outward height of the veins on the outer face (>= 0, mm).

    ``texture_frequency`` ridges across the petal along the lines of
    constant u (they fan out with the petal's width), raised-cosine
    profile of height ``texture_amplitude``; faded out at the root (inside
    and just above the cup), towards the side edges and over the last
    ``_TEXTURE_EDGE_FADE_MM`` below the free edge (``petal_grids`` also
    fades it where the sheet lies on the cup)."""
    ridge = (1 - np.cos(math.pi * texture.frequency * (u + 1))) / 2
    rise = v * petal.height_mm
    fade = (_smoothstep((rise - ROOT_HEIGHT_MM) / _TEXTURE_ROOT_FADE_MM)
            * _smoothstep((1 - np.abs(u)) / _TEXTURE_SIDE_FADE_U)
            * _smoothstep((1 - v) * petal.height_mm / _TEXTURE_EDGE_FADE_MM))
    return texture.amplitude_mm * ridge * fade


def petal_rows(petal: PetalModule) -> int:
    return max(_MIN_ROWS, math.ceil(petal.height_mm * _ROWS_PER_MM) + 1)


def _petal_points(cup_radius: Any, placed: PlacedPetal, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Points of the petal's (untrimmed) outer surface at (u, v) — broadcast."""
    m = placed.petal
    H = m.height_mm
    a = u - m.asymmetry * (1 - u * u)
    top = (H - m.rim_arch_depth_mm * a * a
           - m.rim_wave_amplitude_mm * (1 - np.cos(2 * math.pi * m.rim_wave_frequency * u
                                                   + math.radians(m.rim_wave_phase_deg))) / 2)
    z = placed.base_height_mm + v * top
    half = 0.5 * (m.base_width_mm + (m.width_mm - m.base_width_mm) * v ** m.width_profile_exponent)
    root = _smoothstep(v * H / ROOT_HEIGHT_MM)
    offset = -ROOT_EMBED_MM + (m.radial_offset_mm + ROOT_EMBED_MM) * root
    # Bending terms follow the HEIGHT above the root (s = (z - z0) / H), not
    # v: the low corners of the arched top edge bend no faster than the
    # middle of the petal at the same height.
    s = v * top / H
    curl = np.clip((np.abs(u) - _CURL_START_U) / (1 - _CURL_START_U), 0, 1) ** 2
    bend = (m.flare_depth_mm * s ** m.vertical_curvature
            + m.horizontal_curvature_mm * (1 - u * u) * s
            - u * half * math.tan(math.radians(m.twist_deg)) * s
            + m.edge_curl_mm * curl * s ** 3)
    # The tucked (twisted-in) edge may lie ON the cup, never sink into it.
    r = cup_radius(z) + offset + _soft_positive(bend, _TUCK_BLEND_MM)
    # Arc length across the petal at the radius of its middle line.
    r_mid = (cup_radius(z) + offset + m.flare_depth_mm * s ** m.vertical_curvature
             + m.horizontal_curvature_mm * s)
    theta = math.radians(placed.angle_deg) + u * half / r_mid
    return np.stack(np.broadcast_arrays(r * np.cos(theta), r * np.sin(theta), z), axis=-1)


def petal_grids(cup_radius: Any, placed: PlacedPetal, columns: int,
                rows: int | None = None, *, texture: BloomTexture | None = None
                ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(outer, inner, normals) of one petal, each (rows, columns, 3).

    ``cup_radius(z)`` is the cup profile R0 (vectorised, constant above the
    reservoir top). Rows run from the root (v = 0) to the free edge (v = 1),
    columns from the left (u = -1) to the right edge (u = +1). The rounded
    top corners trim the petal: the columns are pulled in along u, so every
    point stays ON the untrimmed surface and the normals are exact."""
    m = placed.petal
    nv = rows or petal_rows(m)
    u = np.linspace(-1.0, 1.0, columns)[None, :]
    v = np.linspace(0.0, 1.0, nv)[:, None]
    H = m.height_mm
    vr = 1.0 - min(m.edge_rounding_mm / H, 0.5)
    t = np.clip((v - vr) / max(1.0 - vr, 1e-9), 0.0, 1.0)
    half = 0.5 * (m.base_width_mm + (m.width_mm - m.base_width_mm) * v ** m.width_profile_exponent)
    trim = 1 - m.edge_rounding_mm * (1 - np.sqrt(np.clip(1 - t * t, 0.0, 1.0))) * np.abs(u) ** 3 / half
    ue = u * trim
    outer = _petal_points(cup_radius, placed, ue, v)
    e = 1e-4
    du = _petal_points(cup_radius, placed, ue + e, v) - _petal_points(cup_radius, placed, ue - e, v)
    vp, vm = np.minimum(v + e, 1.0), np.maximum(v - e, 0.0)
    dv = _petal_points(cup_radius, placed, ue, vp) - _petal_points(cup_radius, placed, ue, vm)
    n = np.cross(du, dv)
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-15
    radial = outer.copy()
    radial[..., 2] = 0.0
    sign = np.sign(np.einsum("ijk,ijk->ij", n, radial))
    sign[sign == 0] = 1.0
    n = n * sign[..., None]
    root = _smoothstep(v * H / ROOT_HEIGHT_MM)
    thickness = m.root_thickness_mm + (m.thickness_mm - m.root_thickness_mm) * root
    inner = outer - thickness[..., None] * n
    if texture is not None and texture.enabled:
        # Veins on the outer face only, outwards: the sheet never gets thinner.
        # Faded where the sheet still lies on the cup (the tucked parts, under
        # the neighbouring petals, out of sight).
        lift = (np.hypot(outer[..., 0], outer[..., 1]) - cup_radius(outer[..., 2])
                - m.radial_offset_mm)
        d = texture_displacement(m, texture, ue, v) * _smoothstep(lift / _TEXTURE_LIFT_FADE_MM)
        outer = outer + d[..., None] * n
    return outer, inner, n


def max_downward_angle_deg(outer: np.ndarray, inner: np.ndarray, normals: np.ndarray) -> float:
    """Steepest downward-facing surface of a petal sheet, from vertical (deg):
    the outer face (normal ``normals``, away from the axis), the inner face
    (the opposite normal) — both also from their own grids, as fitted — and
    the side and top edge strips. The root strip
    lies inside the cup."""
    worst = float(np.abs(normals[..., 2]).max())
    # The faces as fitted: each grid's own normals (the inner face is offset
    # by the thickness and curves more tightly than the outer one).
    for grid, out_sign in ((outer, 1.0), (inner, -1.0)):
        n = np.cross(np.gradient(grid, axis=1), np.gradient(grid, axis=0))
        n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
        sign = out_sign * np.sign(np.einsum("ijk,ijk->ij", n, normals))
        sign[sign == 0] = out_sign
        worst = max(worst, float((-(n * sign[..., None])[..., 2]).max()))
    # Side and top edge strips; outward = away from the neighbouring grid
    # line inside the sheet (a curled edge may face its own middle).
    for a, b, inside in ((outer[:, 0], inner[:, 0], outer[:, 1]),
                         (outer[:, -1], inner[:, -1], outer[:, -2]),
                         (outer[-1], inner[-1], outer[-2])):
        # A ruled strip twists: its normal differs along its outer and its
        # inner boundary.
        for along in (np.gradient(a, axis=0), np.gradient(b, axis=0)):
            n = np.cross(along, b - a)
            n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
            sign = np.sign(np.einsum("ij,ij->i", n, a - inside))
            sign[sign == 0] = 1.0
            worst = max(worst, float((-(n * sign[:, None])[:, 2]).max()))
    return math.degrees(math.asin(min(1.0, max(0.0, worst))))


@dataclass(frozen=True)
class RoseBloomDimensions:
    """Analytic description of a Rose Bloom reservoir (assembled position)."""

    reservoir_height_mm: float
    base_radius_mm: float
    top_radius_mm: float
    base_curve: float
    interface_radius_mm: float
    wall_thickness_mm: float
    floor_thickness_mm: float
    smooth_base_height_mm: float
    seat_chamfer_mm: float
    spec: BloomSpec = field(compare=False)
    petals: tuple[PlacedPetal, ...] = field(default=(), compare=False)
    belly_radius_mm: float = 0.0
    """Largest outer radius (petal tips) — the measured diameter / 2."""
    top_z_mm: float = 0.0
    max_outer_slope_deg: float = 0.0
    """Steepest downward-facing petal surface (deg from vertical)."""
    max_inner_slope_deg: float = 0.0
    min_insert_clearance_mm: float = 0.0
    floor_inner_radius_mm: float = 0.0
    min_root_skin_mm: float = 0.0
    min_opening_clearance_mm: float = 0.0
    layer_overlap: tuple[float, ...] = ()
    groove_count: int = 0
    groove_depth_mm: float = 0.0

    # --- cup profile (the Petal Crown's below the reservoir top) ----------

    def outer_radius(self, z: float) -> float:
        h = self.reservoir_height_mm
        zc = min(max(z, 0.0), h)
        return self.top_radius_mm - (self.top_radius_mm - self.base_radius_mm) * (1 - zc / h) ** self.base_curve

    def cup_radius(self, z: np.ndarray | float) -> np.ndarray:
        h = self.reservoir_height_mm
        zc = np.clip(np.asarray(z, dtype=float), 0.0, h)
        return self.top_radius_mm - (self.top_radius_mm - self.base_radius_mm) * (1 - zc / h) ** self.base_curve

    def outer_slope(self, z: float) -> float:
        h = self.reservoir_height_mm
        if z > h:
            return 0.0
        n = self.base_curve
        return (self.top_radius_mm - self.base_radius_mm) * n / h * (1 - max(z, 0.0) / h) ** (n - 1)

    def groove_amplitude(self, z: float) -> float:
        return 0.0

    def _interface_search_floor_mm(self) -> float:
        return self.floor_thickness_mm

    def offset_inner_radius(self, z: float) -> float:
        return self.outer_radius(z) - self.wall_thickness_mm * math.sqrt(1 + self.outer_slope(z) ** 2)

    def interface_cone_radius(self, z: float) -> float:
        z_band = self.reservoir_height_mm - self.seat_chamfer_mm - _INTERFACE_BAND_MM
        return self.interface_radius_mm + max(0.0, z_band - z) * math.tan(math.radians(_INTERFACE_CONE_DEG))

    def inner_radius(self, z: float) -> float:
        """As the Petal Crown's: the offset cup profile, pulled in to the insert
        interface by the printable cone near the seat."""
        off = self.offset_inner_radius(z)
        wall = _smin(off, self.interface_cone_radius(z), _CONE_BLEND_MM)
        return max(wall, self.interface_radius_mm) if off >= self.interface_radius_mm else wall

    def interface_start_mm(self) -> float:
        z = self.reservoir_height_mm - self.seat_chamfer_mm
        step = _Z_STEP_MM / 5
        while z > self.floor_thickness_mm and abs(self.inner_radius(z) - self.interface_radius_mm) < 1e-12:
            z -= step
        return z + step

    # --- petals ------------------------------------------------------------

    def petal_grids(self, placed: PlacedPetal,
                    rows: int | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        return petal_grids(self.cup_radius, placed, petal_columns(self.spec), rows,
                           texture=self.spec.texture)

    def smooth(self) -> RoseBloomDimensions:
        """The same reservoir with the petal texture switched off (the exact
        B-rep model; the texture lives on the print mesh only)."""
        if not self.spec.texture.enabled:
            return self
        return replace(self, spec=replace(self.spec, texture=replace(self.spec.texture, enabled=False)))


def derive_rose_bloom(
    form: Any,
    functional: Any,
    *,
    variant_id: str,
    floor_thickness: float,
    fit_clearance: float,
    max_overhang_deg: float,
    max_diameter: float,
    bed_size: float,
) -> RoseBloomDimensions:
    """Check a Rose Bloom against the fixed insert interface and the FDM
    rules. Raises SpecificationError instead of adjusting any value."""
    f = functional
    vid = variant_id
    h = f.reservoir_height_mm
    get = form.get
    spec: BloomSpec = form.bloom
    w = get("wall_thickness")
    dims = RoseBloomDimensions(
        reservoir_height_mm=h,
        base_radius_mm=get("base_diameter") / 2,
        top_radius_mm=get("top_diameter") / 2,
        base_curve=get("base_curve"),
        interface_radius_mm=f.reservoir_inner_radius_mm,
        wall_thickness_mm=w,
        floor_thickness_mm=floor_thickness,
        smooth_base_height_mm=floor_thickness + _SMOOTH_BASE_ABOVE_FLOOR_MM,
        seat_chamfer_mm=f.seat_radius_mm - f.reservoir_inner_radius_mm,
        spec=spec,
        petals=placed_petals(spec),
    )
    tex = spec.texture
    if tex.enabled:
        thinnest = min(lay.petal.thickness_mm for lay in spec.layers)
        if not 0 < tex.amplitude_mm <= thinnest / 4 or tex.frequency < 1 or tex.resolution < 4:
            raise SpecificationError(
                f"Variant '{vid}': rose_bloom texture needs 0 < texture_amplitude <= "
                f"petal_thickness/4 ({thinnest / 4} mm), texture_frequency >= 1 and "
                "texture_resolution >= 4 (grid columns per vein).")
    if abs(w - (f.wall_outer_radius_mm - f.reservoir_inner_radius_mm)) > 1e-9:
        raise SpecificationError(
            f"Variant '{vid}': rose_bloom wall_thickness ({w} mm) must equal the system "
            f"wall_thickness ({f.wall_outer_radius_mm - f.reservoir_inner_radius_mm} mm).")
    if not 0 < dims.base_radius_mm < dims.top_radius_mm or dims.base_curve < 1:
        raise SpecificationError(
            f"Variant '{vid}': rose_bloom needs 0 < base_diameter < top_diameter and base_curve >= 1.")
    if dims.top_radius_mm < f.wall_outer_radius_mm:
        raise SpecificationError(
            f"Variant '{vid}': rose_bloom top_diameter too small — the round rim must reach the "
            f"functional wall's outer radius ({f.wall_outer_radius_mm} mm).")
    if spec.surface_resolution < 9:
        raise SpecificationError(f"Variant '{vid}': surface_resolution must be >= 9 points across a petal.")
    if len(spec.layers) < 1:
        raise SpecificationError(f"Variant '{vid}': rose_bloom needs at least one petal layer.")

    # Module and layer rules.
    tops = []
    for layer in spec.layers:
        m = layer.petal
        where = f"Variant '{vid}' layer {layer.name}"
        if layer.count < 3:
            raise SpecificationError(f"{where}: count must be >= 3.")
        if not 0 < m.base_width_mm < m.width_mm or m.height_mm <= ROOT_HEIGHT_MM:
            raise SpecificationError(
                f"{where}: needs 0 < petal_base_width < petal_width and petal_height > "
                f"{ROOT_HEIGHT_MM} mm (the welded root).")
        if not 0 < m.root_thickness_mm <= m.thickness_mm:
            raise SpecificationError(f"{where}: needs 0 < petal_root_thickness <= petal_thickness.")
        if m.vertical_curvature < 1 or not 0 <= m.flare_angle_deg < 90:
            raise SpecificationError(f"{where}: needs vertical_curvature >= 1 and 0 <= flare_angle < 90.")
        if m.width_profile_exponent <= 0 or not 0 <= m.asymmetry < 0.5:
            raise SpecificationError(f"{where}: needs width_profile_exponent > 0 and 0 <= petal_asymmetry < 0.5.")
        if (m.rim_arch_depth_mm < 0 or m.rim_wave_amplitude_mm < 0 or m.edge_rounding_mm < 0
                or m.edge_curl_mm < 0 or m.rim_wave_frequency < 0):
            raise SpecificationError(f"{where}: rim / edge amplitudes and frequency must be >= 0.")
        if m.rim_arch_depth_mm + m.rim_wave_amplitude_mm >= m.height_mm - ROOT_HEIGHT_MM:
            raise SpecificationError(
                f"{where}: rim_arch_depth + rim_wave_amplitude must leave the petal taller than its root.")
        if layer.base_height_mm < 0 or layer.base_height_mm >= h:
            raise SpecificationError(f"{where}: base_height must lie on the cup (0 <= z < {h} mm).")
        tops.append(layer.base_height_mm + m.height_mm)
    if any(b <= a for a, b in zip(tops, tops[1:], strict=False)):
        raise SpecificationError(
            f"Variant '{vid}': layer tops must rise from the outer to the inner layer "
            f"({[round(t, 1) for t in tops]}).")
    if tops[-1] <= h:
        raise SpecificationError(
            f"Variant '{vid}': the top layer must rise above the round rim (top {tops[-1]:.1f} mm "
            f"<= reservoir height {h} mm).")

    # Overlap: top width over the angular pitch at the top edge's radius.
    overlaps = []
    for layer in spec.layers:
        m = layer.petal
        z_top = layer.base_height_mm + m.height_mm
        r_top = float(dims.cup_radius(z_top)) + m.radial_offset_mm + m.flare_depth_mm + m.horizontal_curvature_mm
        ov = (m.width_mm / r_top) / (2 * math.pi / layer.count) - 1
        overlaps.append(ov)
        if ov < m.overlap_ratio - 1e-9:
            raise SpecificationError(
                f"Variant '{vid}' layer {layer.name}: petals overlap by {ov:.2f} of their pitch "
                f"(< overlap_ratio {m.overlap_ratio}) — widen petal_width or add petals.")

    # Sampled petal sheets: overhang, width, root skin, opening.
    limit = max_overhang_deg
    worst = 0.0
    r_max = 0.0
    top_z = 0.0
    root_skin = math.inf
    opening = math.inf
    for pl in dims.petals:
        # Denser than the fitted grid: the fitted faces and the ruled edge
        # strips bend between its rows.
        outer, inner, normals = dims.petal_grids(pl, _CHECK_ROW_FACTOR * petal_rows(pl.petal))
        worst = max(worst, max_downward_angle_deg(outer, inner, normals))
        r_max = max(r_max, float(np.hypot(outer[..., 0], outer[..., 1]).max()))
        top_z = max(top_z, float(outer[..., 2].max()), float(inner[..., 2].max()))
        rin = np.hypot(inner[..., 0], inner[..., 1])
        zin = inner[..., 2]
        below = zin <= h
        if below.any():
            cav = np.array([dims.inner_radius(float(z)) for z in zin[below]])
            root_skin = min(root_skin, float((rin[below] - cav).min()))
        above = zin > h
        if above.any():
            opening = min(opening, float(rin[above].min()) - f.wall_outer_radius_mm)
    if worst > limit:
        raise SpecificationError(
            f"Variant '{vid}': rose_bloom petals overhang {worst:.1f} deg (> {limit}) — reduce "
            "flare_angle, edge_curl, petal_twist or the width growth.")
    if 2 * r_max > min(max_diameter, bed_size):
        raise SpecificationError(
            f"Variant '{vid}': rose_bloom is {2 * r_max:.1f} mm wide (> outer_diameter_max / "
            f"printer bed {min(max_diameter, bed_size)} mm).")
    if root_skin < MIN_ROOT_SKIN_MM:
        raise SpecificationError(
            f"Variant '{vid}': a petal comes within {root_skin:.2f} mm of the cavity "
            f"(< {MIN_ROOT_SKIN_MM} mm) — reduce petal_root_thickness or move the root out.")
    if opening < 0:
        raise SpecificationError(
            f"Variant '{vid}': petals above the rim reach {-opening:.2f} mm inside the functional "
            "wall — they would narrow the round opening.")

    # Cup against the insert (shared with the Petal Crown).
    zs = np.arange(0.0, h + _Z_STEP_MM, _Z_STEP_MM)
    zw = zs[(zs >= floor_thickness) & (zs <= h - _Z_STEP_MM)]
    max_in = max(-(dims.inner_radius(float(z) + 1e-3) - dims.inner_radius(float(z) - 1e-3)) / 2e-3
                 for z in zw)
    cup_out = max(dims.outer_slope(float(z)) for z in zs)
    tan_lim = math.tan(math.radians(max_overhang_deg))
    if max(max_in, cup_out) > tan_lim:
        raise SpecificationError(
            f"Variant '{vid}': rose_bloom cup overhangs {math.degrees(math.atan(max(max_in, cup_out))):.1f} "
            f"deg (> {max_overhang_deg}) — lower base_curve or the base/top difference.")
    min_gap, floor_r = check_cup_insert_fit(dims, f, zw, vid=vid, floor_thickness=floor_thickness,
                                            fit_clearance=fit_clearance)
    return replace(
        dims,
        belly_radius_mm=r_max,
        top_z_mm=top_z,
        max_outer_slope_deg=max(worst, math.degrees(math.atan(cup_out))),
        max_inner_slope_deg=math.degrees(math.atan(max(0.0, max_in))),
        min_insert_clearance_mm=min_gap,
        floor_inner_radius_mm=floor_r,
        min_root_skin_mm=root_skin,
        min_opening_clearance_mm=opening,
        layer_overlap=tuple(overlaps),
    )
