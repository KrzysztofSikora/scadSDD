"""Single source of truth for "Wazon Fala Kwiatu" — loads specs/flower-wave-vase/parameters.yaml.

:func:`derive_dimensions` turns the YAML values into the analytic surface of
the vase and refuses (``SpecificationError``) every combination outside the
graphic's parameter ranges (REQ-005) or one that cannot be built or printed
without supports — it never adjusts a value (spec.md, Reguły).

Surface (cylindrical coordinates, print orientation, base on Z = 0):

* silhouette ``D(z)`` — shape-preserving (PCHIP) curve through the base,
  belly, neck and top diameters (diameters over the wave crests);
* outer radius ``r(θ, z) = D(z)/2 + A · f(n · (θ − φ(z)))``, wave
  ``f(x) = (cos x − k cos 2x − (1 − k))/2`` (0 at the crest, −1 in the
  valley; A = peak-to-valley amplitude, n = wave count, k = crest shape);
* wave phase ``φ(z) = twist · z/H + s_bend · sin(2π z/H)`` (spiral S);
* rim ``z_top(θ) = H − d · (1 − cos(n · (θ − φ(H))))/2`` — crests of the
  rim over the wave crests;
* inner surface: each outer point moved horizontally by ``t / |N_h|`` so the
  wall is ``t`` thick along the surface normal (section A–A: uniform wall).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from scipy.interpolate import PchipInterpolator

from cad_project.parameters import SpecificationError

REPO_ROOT = Path(__file__).resolve().parents[3]
PARAMETERS_YAML_PATH = REPO_ROOT / "specs" / "flower-wave-vase" / "parameters.yaml"
SPEC_MD_PATH = REPO_ROOT / "specs" / "flower-wave-vase" / "spec.md"

_REQUIRED_PARAMETER_IDS: set[str] = {
    "height", "top_diameter", "base_diameter", "wave_count", "wall_thickness", "max_part_size",
    "belly_diameter", "belly_height", "neck_diameter", "neck_height", "wave_amplitude",
    "wave_twist_deg", "wave_s_bend_deg", "rim_wave_depth", "floor_thickness",
    "max_overhang_angle_deg", "rows_per_mm", "points_per_wave", "wave_crest_shape",
}

# Parameter ranges printed on the graphic ("Parametry projektowe", REQ-005).
GRAPHIC_RANGES: dict[str, tuple[float, float]] = {
    "wave_count": (6, 12),
    "height": (150.0, 300.0),
    "top_diameter": (120.0, 200.0),
    "base_diameter": (80.0, 140.0),
    "wall_thickness": (2.0, 4.0),
    "wave_amplitude": (10.0, 40.0),
}

# Overhang scan of the analytic surface in derive (columns per wave, rows per mm).
_CHECK_COLUMNS_PER_WAVE = 64
_CHECK_ROWS_PER_MM = 4
# Smallest radius of curvature of a wave crest relative to the wall: below
# it the inner offset folds over itself.
_MIN_CREST_RADIUS_FACTOR = 1.5
# cos x − k cos 2x keeps one crest per period only for k < 1/4.
_MAX_CREST_SHAPE = 0.25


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
class Dimensions:
    height_mm: float
    top_d_mm: float
    base_d_mm: float
    belly_d_mm: float
    belly_z_mm: float
    neck_d_mm: float
    neck_z_mm: float
    waves: int
    amplitude_mm: float           # peak-to-valley, radial
    crest_shape: float            # k: 0 = cosine, → 0.25 = round crests, narrow valleys
    twist_rad: float
    s_bend_rad: float
    rim_depth_mm: float
    wall_mm: float
    floor_mm: float
    max_overhang_deg: float
    max_part_size_mm: float
    rows: int                     # surface sections along the height
    columns: int                  # points per section (around)
    predicted_overhang_deg: float
    _silhouette: Any = field(repr=False, compare=False)

    # --- analytic surface -------------------------------------------------
    def silhouette_d(self, z: Any) -> np.ndarray:
        """Diameter over the wave crests at height ``z``."""
        return np.asarray(self._silhouette(np.asarray(z, dtype=float)))

    def phase(self, z: Any) -> np.ndarray:
        z = np.asarray(z, dtype=float)
        return np.asarray(self.twist_rad * z / self.height_mm
                          + self.s_bend_rad * np.sin(2 * np.pi * z / self.height_mm))

    def phase_dz(self, z: Any) -> np.ndarray:
        z = np.asarray(z, dtype=float)
        return np.asarray(self.twist_rad / self.height_mm
                          + self.s_bend_rad * 2 * np.pi / self.height_mm * np.cos(2 * np.pi * z / self.height_mm))

    def wave(self, x: Any) -> np.ndarray:
        """Wave profile across one period: 0 at the crest (x = 0), −1 in the
        valley (x = π). ``k`` (wave_crest_shape) flattens the crest and
        narrows the valley: f = (cos x − k cos 2x − (1 − k)) / 2."""
        x = np.asarray(x, dtype=float)
        k = self.crest_shape
        return np.asarray((np.cos(x) - k * np.cos(2 * x) - (1 - k)) / 2)

    def wave_dx(self, x: Any) -> np.ndarray:
        x = np.asarray(x, dtype=float)
        return np.asarray((-np.sin(x) + 2 * self.crest_shape * np.sin(2 * x)) / 2)

    def outer_radius(self, theta: Any, z: Any) -> np.ndarray:
        x = self.waves * (np.asarray(theta, dtype=float) - self.phase(z))
        return np.asarray(self.silhouette_d(z) / 2 + self.amplitude_mm * self.wave(x))

    def rim_z(self, theta: Any) -> np.ndarray:
        theta = np.asarray(theta, dtype=float)
        return np.asarray(self.height_mm - self.rim_depth_mm
                          * (1 - np.cos(self.waves * (theta - self.phase(self.height_mm)))) / 2)

    def outer_points(self, theta: np.ndarray, z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Outer surface points and unit outward normals at (θ, z) (same shapes)."""
        theta = np.asarray(theta, dtype=float)
        z = np.asarray(z, dtype=float)
        amp, n = self.amplitude_mm, self.waves
        slope = self.wave_dx(n * (theta - self.phase(z)))
        r = self.outer_radius(theta, z)
        r_t = amp * n * slope
        r_z = self._silhouette.derivative()(z) / 2 - amp * n * slope * self.phase_dz(z)
        c, s = np.cos(theta), np.sin(theta)
        pts = np.stack([r * c, r * s, z], axis=-1)
        p_t = np.stack([r_t * c - r * s, r_t * s + r * c, np.zeros_like(r)], axis=-1)
        p_z = np.stack([r_z * c, r_z * s, np.ones_like(r)], axis=-1)
        normal = np.cross(p_t, p_z)
        normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
        return pts, normal

    def inner_points(self, theta: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Inner wall: the outer point moved horizontally so the wall is
        ``wall_mm`` thick along the surface normal."""
        pts, normal = self.outer_points(theta, z)
        nh = normal.copy()
        nh[..., 2] = 0.0
        nh_len = np.linalg.norm(nh, axis=-1, keepdims=True)
        return np.asarray(pts - nh / nh_len * (self.wall_mm / nh_len))

    def surface_grids(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """(θ, outer grid, inner grid): grids are (rows, columns, 3); row 0 is
        the bed (outer) / floor top (inner), the last row the rim."""
        theta = np.linspace(0.0, 2 * np.pi, self.columns, endpoint=False)
        s = np.linspace(0.0, 1.0, self.rows)
        top = self.rim_z(theta)
        z_out = s[:, None] * top[None, :]
        z_in = self.floor_mm + s[:, None] * (top[None, :] - self.floor_mm)
        th = np.broadcast_to(theta, z_out.shape)
        outer, _ = self.outer_points(th, z_out)
        return theta, outer, self.inner_points(th, z_in)

    def max_overhang_deg_of_surface(self, columns_per_wave: int = _CHECK_COLUMNS_PER_WAVE,
                                    rows_per_mm: float = _CHECK_ROWS_PER_MM) -> float:
        """Largest downward-facing angle from vertical of the outer wall and of
        the inner wall (which faces down where the outer faces up)."""
        theta = np.linspace(0.0, 2 * np.pi, self.waves * columns_per_wave, endpoint=False)
        z = np.linspace(0.0, self.height_mm, int(self.height_mm * rows_per_mm) + 1)
        th, zz = np.meshgrid(theta, z)
        _pts, normal = self.outer_points(th, zz)
        nz = normal[..., 2]
        return float(np.degrees(np.arcsin(np.clip(np.abs(nz), 0.0, 1.0))).max())


def _crest_radius_of_curvature(d_mm: float, amplitude: float, n: int, k: float) -> float:
    """Radius of curvature of a horizontal section at a wave crest (convex):
    the inner wall, offset towards its centre of curvature, folds over when
    this is smaller than the wall. At the crest r'' = −A n² (1 − 4k) / 2."""
    r = d_mm / 2
    return r * r / (r + amplitude * n * n * (1 - 4 * k) / 2)


def derive_dimensions(**overrides: float) -> Dimensions:
    """Derived geometry; ``overrides`` (parameter id → value) exist to test the refusal rules."""
    unknown = set(overrides) - set(PARAMETERS)
    if unknown:
        raise SpecificationError(f"Unknown parameter id(s) {sorted(unknown)}.")

    def value(pid: str) -> float:
        return float(overrides.get(pid, PARAMETERS[pid]["value"]))

    for pid, (lo, hi) in GRAPHIC_RANGES.items():
        if not lo <= value(pid) <= hi:
            raise SpecificationError(
                f"{pid} = {value(pid)} lies outside the graphic's range {lo}–{hi} (REQ-005).")
    n_raw = value("wave_count")
    if n_raw != int(n_raw):
        raise SpecificationError(f"wave_count must be a whole number, got {n_raw}.")
    n = int(n_raw)
    H, d_top, d_base = value("height"), value("top_diameter"), value("base_diameter")
    d_belly, z_belly = value("belly_diameter"), value("belly_height")
    d_neck, z_neck = value("neck_diameter"), value("neck_height")
    amp, wall, floor = value("wave_amplitude"), value("wall_thickness"), value("floor_thickness")
    rim = value("rim_wave_depth")
    if not 0 < z_belly < z_neck < H:
        raise SpecificationError(
            f"Profile heights must satisfy 0 < belly_height {z_belly} < neck_height {z_neck} < height {H}.")
    if not (d_neck < d_belly and d_neck < d_top and d_base < d_belly):
        raise SpecificationError(
            f"Silhouette must be base Ø{d_base} < belly Ø{d_belly} > neck Ø{d_neck} < top Ø{d_top} "
            "(the vase on the graphic).")
    if d_top < d_belly:
        raise SpecificationError(
            f"top_diameter {d_top} must be the largest diameter (graphic: „Średnica maks. (góra)”), "
            f"belly_diameter is {d_belly}.")
    if not 0 < rim < H - z_neck:
        raise SpecificationError(
            f"rim_wave_depth {rim} must be > 0 and stay above the neck (< {H - z_neck:.1f}).")
    if not 0 < floor < z_belly:
        raise SpecificationError(f"floor_thickness {floor} must be > 0 and below the belly.")
    smallest_d = min(d_base, d_neck)
    valley_r = smallest_d / 2 - amp - wall
    if valley_r <= wall:
        raise SpecificationError(
            f"wave_amplitude {amp} too deep for Ø{smallest_d}: the inner wave valley radius would be "
            f"{valley_r:.1f} mm.")
    k = value("wave_crest_shape")
    if not 0 <= k < _MAX_CREST_SHAPE:
        raise SpecificationError(
            f"wave_crest_shape {k} must be in [0, {_MAX_CREST_SHAPE}) — above it every crest splits in two.")
    rho = _crest_radius_of_curvature(smallest_d, amp, n, k)
    if rho < _MIN_CREST_RADIUS_FACTOR * wall:
        raise SpecificationError(
            f"Wave crests too sharp ({n} waves, amplitude {amp} at Ø{smallest_d}): radius of curvature "
            f"{rho:.1f} mm < {_MIN_CREST_RADIUS_FACTOR} × wall — the inner wall would fold over.")
    size = value("max_part_size")
    if size < H or d_top > size:
        raise SpecificationError(f"Vase {d_top} × {H} mm does not fit the printer ({size} mm).")
    ppw = value("points_per_wave")
    if ppw < 8 or ppw != int(ppw):
        raise SpecificationError(f"points_per_wave must be a whole number ≥ 8, got {ppw}.")
    rows = int(math.ceil(H * value("rows_per_mm"))) + 1
    if rows < 8:
        raise SpecificationError(f"rows_per_mm {value('rows_per_mm')} gives only {rows} sections.")
    silhouette = PchipInterpolator([0.0, z_belly, z_neck, H], [d_base, d_belly, d_neck, d_top])
    d = Dimensions(
        height_mm=H, top_d_mm=d_top, base_d_mm=d_base, belly_d_mm=d_belly, belly_z_mm=z_belly,
        neck_d_mm=d_neck, neck_z_mm=z_neck, waves=n, amplitude_mm=amp, crest_shape=k,
        twist_rad=math.radians(value("wave_twist_deg")), s_bend_rad=math.radians(value("wave_s_bend_deg")),
        rim_depth_mm=rim, wall_mm=wall, floor_mm=floor, max_overhang_deg=value("max_overhang_angle_deg"),
        max_part_size_mm=size, rows=rows, columns=n * int(ppw), predicted_overhang_deg=0.0,
        _silhouette=silhouette,
    )
    worst = d.max_overhang_deg_of_surface()
    if worst > d.max_overhang_deg:
        raise SpecificationError(
            f"The wavy wall overhangs {worst:.1f}° > {d.max_overhang_deg}° (printing without supports, "
            "REQ-007): reduce wave_twist_deg / wave_s_bend_deg / wave_amplitude or the flare.")
    object.__setattr__(d, "predicted_overhang_deg", worst)
    return d


__all__ = ["GRAPHIC_RANGES", "MODEL_ID", "PARAMETERS", "SPEC_VERSION", "Dimensions",
           "check_engineering_preconditions", "derive_dimensions", "tolerance", "value"]
