"""flower-wave-vase-001: geometry from the graphic, uniform wall, waves, rim, refusal rules (REQ-001..REQ-007)."""

from __future__ import annotations

import numpy as np
import pytest

from cad_project.flower_wave_vase import parameters as p
from cad_project.flower_wave_vase.model import build_vase, interpolating_surface
from cad_project.parameters import SpecificationError


def test_all_checks_pass(checks):
    failed = {k: c.message for k, c in checks.items() if c.status != "passed"}
    assert not failed


def test_graphic_dimensions(built):
    """REQ-002: 220 high, Ø160 over the rim crests, Ø110 base, 8 waves."""
    d = built.dimensions
    bb = built.vase.bounding_box()
    assert pytest.approx(220.0, abs=1e-3) == bb.size.Z
    assert pytest.approx(0.0, abs=1e-6) == bb.min.Z  # OCCT pads the box by the shape tolerance
    assert d.waves == 8
    assert float(d.silhouette_d(0.0)) == pytest.approx(110.0)
    assert float(d.silhouette_d(220.0)) == pytest.approx(160.0)


def test_surface_interpolates_the_grid():
    """The B-spline wall passes exactly through every analytic grid point."""
    from OCP.gp import gp_Pnt

    d = p.derive_dimensions()
    _theta, outer, _inner = d.surface_grids()
    srf = interpolating_surface(outer)
    s = np.linspace(0.0, 1.0, d.rows)
    worst = max(srf.Value(float(i), float(s[j])).Distance(gp_Pnt(*(float(c) for c in outer[j, i])))
                for i in range(0, d.columns, 5) for j in range(0, d.rows, 3))
    assert worst < 1e-6


def test_wave_profile_crest_and_valley():
    """Crest (x = 0) at the silhouette, valley A deeper; k flattens the crest, no second crest."""
    d = p.derive_dimensions()
    x = np.linspace(-np.pi, np.pi, 2001)
    f = d.wave(x)
    assert f.max() == pytest.approx(0.0, abs=1e-12)
    assert f.min() == pytest.approx(-1.0, abs=1e-6)
    assert np.count_nonzero((f[1:-1] > f[:-2]) & (f[1:-1] > f[2:])) == 1
    assert np.allclose(np.gradient(f, x)[1:-1], d.wave_dx(x)[1:-1], atol=1e-4)


def test_wall_is_uniform_on_the_analytic_surface():
    """REQ-003: inner point − outer point is the wall thickness along the outer normal."""
    d = p.derive_dimensions()
    th, z = np.meshgrid(np.linspace(0, 2 * np.pi, 200), np.linspace(5, 200, 40))
    outer, normal = d.outer_points(th, z)
    inner = d.inner_points(th, z)
    along_normal = np.einsum("...k,...k", outer - inner, normal)
    assert np.allclose(along_normal, d.wall_mm, atol=1e-9)


@pytest.mark.parametrize(("pid", "bad"), [
    ("wave_count", 5), ("wave_count", 13), ("height", 140.0), ("height", 310.0),
    ("top_diameter", 110.0), ("top_diameter", 210.0), ("base_diameter", 70.0), ("base_diameter", 150.0),
    ("wall_thickness", 1.8), ("wall_thickness", 4.5), ("wave_amplitude", 8.0), ("wave_amplitude", 45.0),
])
def test_graphic_ranges_are_enforced(pid, bad):
    """REQ-005: values outside the graphic's parameter ranges are refused, never adjusted."""
    with pytest.raises(SpecificationError, match="range"):
        p.derive_dimensions(**{pid: bad})


def test_refuses_unprintable_or_impossible_shapes():
    with pytest.raises(SpecificationError, match="overhangs"):
        p.derive_dimensions(wave_twist_deg=120.0)
    with pytest.raises(SpecificationError, match="too deep"):
        p.derive_dimensions(base_diameter=80.0, wave_amplitude=40.0)
    with pytest.raises(SpecificationError, match="crests too sharp"):
        p.derive_dimensions(wave_count=12, wave_amplitude=40.0, wave_crest_shape=0.0)
    with pytest.raises(SpecificationError, match="wave_crest_shape"):
        p.derive_dimensions(wave_crest_shape=0.3)
    with pytest.raises(SpecificationError, match="Profile heights"):
        p.derive_dimensions(neck_height=60.0)
    with pytest.raises(SpecificationError, match="largest diameter"):
        p.derive_dimensions(top_diameter=150.0)


def test_other_wave_count_builds():
    """REQ-005: the wave count is a real parameter — 10 waves build one valid solid."""
    d = p.derive_dimensions(wave_count=10)
    vase = build_vase(d)
    assert vase.is_valid
    assert len(vase.solids()) == 1
    assert d.columns == 10 * int(p.value("points_per_wave"))
