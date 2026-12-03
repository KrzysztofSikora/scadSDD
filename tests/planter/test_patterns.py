"""Decorative patterns are interchangeable and never touch functional geometry."""

from __future__ import annotations

import pytest
from build123d import Align, Cylinder, Pos

from cad_project.planter import parameters as p
from cad_project.planter.model import (
    build_reservoir,
    print_oriented,
    reservoir_decor,
    reservoir_functional_shell,
)
from cad_project.planter.patterns import PATTERNS
from cad_project.planter.validation import _radial_extent_mm, max_overhang_angle_deg

_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


def test_every_pattern_has_a_variant_or_is_smooth():
    used = {p.get_variant(v).texture.type for v in _cylinder_variants()}
    assert set(PATTERNS) - used <= {"smooth"}


def _cylinder_variants() -> list[str]:
    """Pattern modules belong to the cylinder form (forms are tested in test_forms.py)."""
    return [v for v in p.variant_ids() if p.get_variant(v).form.type == "cylinder"]


@pytest.fixture(scope="module")
def reservoirs():
    return {v: build_reservoir(p.check_engineering_preconditions(v)) for v in _cylinder_variants()}


def test_every_pattern_builds_a_valid_printable_reservoir(reservoirs):
    for vid, res in reservoirs.items():
        assert res.part.is_valid, vid
        assert len(res.part.solids()) == 1, vid
        angle, _z = max_overhang_angle_deg(print_oriented("reservoir", res.part))
        assert angle <= p.MAX_OVERHANG_ANGLE_DEG + 0.5, vid


def test_every_pattern_keeps_the_outer_diameter(reservoirs):
    for vid, res in reservoirs.items():
        d = p.get_variant(vid).outer_diameter_mm
        assert 2 * _radial_extent_mm(res.part) == pytest.approx(
            d, abs=p.tolerance_for("outer_diameter_tolerance")
        ), vid


def test_patterns_never_change_the_functional_interior(reservoirs):
    """Inside the functional wall every variant is identical to the bare shell."""
    for vid, res in reservoirs.items():
        dims = p.check_engineering_preconditions(vid)
        f = dims.functional
        inner = Pos(0, 0, -1) * Cylinder(
            f.wall_outer_radius_mm - 0.6, f.reservoir_height_mm + 2, align=_BOTTOM
        )
        shell = reservoir_functional_shell(dims) & inner
        assert (res.part & inner).volume == pytest.approx(shell.volume, abs=1e-3), vid


def test_decor_layer_stays_in_the_decor_zone():
    dims = p.check_engineering_preconditions("medium")
    decor = reservoir_decor(dims)
    inside = Pos(0, 0, -1) * Cylinder(
        dims.decor.zone_inner_radius_mm - 0.6, dims.functional.reservoir_height_mm + 2,
        align=_BOTTOM,
    )
    hit = decor & inside
    assert hit is None or hit.volume == pytest.approx(0.0, abs=1e-6)
