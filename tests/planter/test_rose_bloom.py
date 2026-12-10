"""Rose Bloom (REQ-031): a smooth functional cup under the existing insert
plus 3 layers x 5 real petal sheets, fused into one solid."""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
import pytest

from cad_project.parameters import SpecificationError
from cad_project.planter import parameters as p
from cad_project.planter.model import petal_solid
from cad_project.planter.rose_bloom import (
    FORM_ROSE_BLOOM,
    RoseBloomDimensions,
    max_downward_angle_deg,
)


@pytest.fixture(scope="module")
def dims():
    return p.check_engineering_preconditions("rose-bloom")


def _derive(dims, **spec_changes):
    v = dims.variant
    bloom = replace(v.form.bloom, **spec_changes)
    form = replace(v.form, bloom=bloom)
    return p.derive_dimensions(replace(v, form=form))


def test_rose_bloom_spec_derives(dims):
    """REQ-031: 3 layers x 5 petals, B half a pitch off A, tops A < B < C with
    C above the rim; the opening stays round and free; overhang within the
    limit; the cup fits the unchanged insert."""
    b = dims.bowl
    assert isinstance(b, RoseBloomDimensions)
    assert dims.variant.form.type == FORM_ROSE_BLOOM
    layers = b.spec.layers
    assert [lay.count for lay in layers] == [5, 5, 5]
    pitch = 360.0 / layers[0].count
    assert math.isclose((layers[1].angle_offset_deg - layers[0].angle_offset_deg) % pitch, pitch / 2)
    tops = [lay.base_height_mm + lay.petal.height_mm for lay in layers]
    assert tops == sorted(tops) and tops[-1] > b.reservoir_height_mm
    assert len(b.petals) == 15
    assert b.max_outer_slope_deg <= p.MAX_OVERHANG_ANGLE_DEG
    assert b.min_opening_clearance_mm > 0
    assert b.min_insert_clearance_mm >= p.FIT_CLEARANCE_MM - 1e-9
    assert b.min_root_skin_mm >= 0.4
    assert all(ov >= lay.petal.overlap_ratio for ov, lay in zip(b.layer_overlap, layers, strict=True))


def test_rose_bloom_rejects_texture_until_shape_accepted(dims):
    """REQ-031: the texture is parametric but stays off until the shape is
    accepted — enabling it is rejected, never silently ignored."""
    tex = replace(dims.variant.form.bloom.texture, enabled=True)
    with pytest.raises(SpecificationError, match="texture"):
        _derive(dims, texture=tex)


def test_rose_bloom_variation_is_deterministic(dims):
    """REQ-031: subtle natural asymmetry from a fixed seed."""
    again = p.check_engineering_preconditions("rose-bloom").bowl.petals
    assert [pl.petal for pl in again] == [pl.petal for pl in dims.bowl.petals]
    heights = {round(pl.petal.height_mm, 3) for pl in dims.bowl.petals[:5]}
    assert len(heights) > 1  # varied ...
    base = dims.bowl.spec.layers[0].petal.height_mm
    assert all(abs(h / base - 1) <= dims.bowl.spec.variation.height + 1e-9 for h in heights)  # ... subtly


def test_petals_are_real_sheets(dims):
    """REQ-031: every petal is a curved 3D sheet of real thickness (not a
    deformed cylinder): it bends outwards with height and across its width,
    keeps its thickness, and is a valid closed solid."""
    b = dims.bowl
    pl = b.petals[-1]
    outer, inner, normals = b.petal_grids(pl)
    thick = np.linalg.norm(outer - inner, axis=-1)
    top_rows = thick[len(thick) // 2:]
    assert np.allclose(top_rows, pl.petal.thickness_mm, atol=1e-6)
    r = np.hypot(outer[..., 0], outer[..., 1])
    cup = b.cup_radius(outer[..., 2])
    lift = r - cup
    mid = outer.shape[1] // 2
    assert lift[-1, mid] > lift[outer.shape[0] // 3, mid] + 5.0   # vertical flare
    assert lift[-1, mid] > lift[-1, 2] + 2.0                      # cupped across
    assert max_downward_angle_deg(outer, inner, normals) <= p.MAX_OVERHANG_ANGLE_DEG
    solid = petal_solid(b, pl)
    assert solid.is_valid and len(solid.solids()) == 1
    assert solid.volume == pytest.approx(
        np.mean(thick) * pl.petal.height_mm * pl.petal.width_mm * 0.5, rel=0.5)


def test_rose_bloom_reservoir_is_one_solid_without_pockets(rose_bloom_result):
    """REQ-031: cup + 15 petals = ONE valid solid with ONE shell (no closed
    pockets), a flat bed face and a round, unobstructed opening."""
    part = rose_bloom_result.reservoir.part
    assert len(part.solids()) == 1
    solid = part.solids()[0]
    assert solid.is_valid and len(solid.shells()) == 1
    f = rose_bloom_result.reservoir.features
    assert f.petal_count == 15
    bb = part.bounding_box()
    assert pytest.approx(0.0, abs=1e-6) == bb.min.Z
    assert rose_bloom_result.dimensions.bowl.reservoir_height_mm < bb.max.Z
    fd = rose_bloom_result.dimensions.functional
    # Nothing inside the opening cylinder (the insert's path) from where the
    # cavity is at least that wide up past the petal tops.
    from build123d import Align, Cylinder, Pos
    b = rose_bloom_result.dimensions.bowl
    r_open = fd.reservoir_inner_radius_mm
    z0 = next(z for z in np.arange(p.FLOOR_THICKNESS_MM, b.reservoir_height_mm, 0.5)
              if all(b.inner_radius(float(zz)) >= r_open - 1e-6
                     for zz in np.arange(z, b.reservoir_height_mm, 0.5)))
    assert z0 < b.reservoir_height_mm / 2
    probe = Pos(0, 0, z0) * Cylinder(
        fd.reservoir_inner_radius_mm - 0.2, bb.max.Z + 5 - z0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    assert (part & probe).volume < 1e-3
