"""Regression tests for the OCCT pitfalls encoded in cad_project.geom_utils.

Each test documents a pitfall that silently produced wrong geometry in this
repository (see .claude/skills/occt-pitfalls/SKILL.md).
"""

from __future__ import annotations

import math

import pytest
from build123d import Align, BuildSketch, Circle, Cone, Cylinder, Part, Plane, Pos, Solid

from cad_project.geom_utils import as_part, check_single_valid_solid, revolve_profile, safe_fuse
from cad_project.printability import bed_contact_area_mm2, horizontal_ceilings

_B = (Align.CENTER, Align.CENTER, Align.MIN)


def _touching_cones(n: int = 7) -> list[Part]:
    cones = [Pos(0, 0, 0) * Cone(5, 25, 20, align=_B)]
    for k in range(n - 1):
        a = 2 * math.pi * k / (n - 1)
        cones.append(Pos(25 * math.cos(a), 25 * math.sin(a), 0) * Cone(5, 25, 20, align=_B))
    return cones


def test_safe_fuse_is_at_least_as_large_as_every_input_and_single_solid():
    cones = _touching_cones()
    fused = safe_fuse(cones)
    assert len(fused.solids()) == 1
    assert fused.is_valid
    assert fused.volume >= max(c.volume for c in cones)
    # Union can never exceed the sum of the parts.
    assert fused.volume <= sum(c.volume for c in cones) + 1e-6


def test_safe_fuse_matches_pairwise_reference():
    cones = _touching_cones()
    ref = cones[0]
    for c in cones[1:]:
        ref = ref + c
    assert safe_fuse(cones).volume == pytest.approx(ref.volume, rel=1e-9)


def test_as_part_keeps_volume_of_a_raw_solid():
    with BuildSketch(Plane.XY) as sk:
        Circle(10)
    solid = Solid.extrude_linear_with_rotation(sk.sketch.faces()[0], (0, 0, 0), (0, 0, 20), 30)
    assert Part(solid.wrapped).volume == 0  # the pitfall itself
    assert as_part(solid).volume == pytest.approx(math.pi * 100 * 20, rel=1e-3)


def test_revolve_profile_builds_a_ring():
    ring = revolve_profile([(10, 0), (12, 0), (12, 5), (10, 5)])
    assert ring.volume == pytest.approx(math.pi * (144 - 100) * 5, rel=1e-6)


def test_check_single_valid_solid_rejects_two_solids():
    two = Cylinder(1, 1) + Pos(10, 0, 0) * Cylinder(1, 1)
    with pytest.raises(ValueError, match="expected 1 solid"):
        check_single_valid_solid(two, "two")


def test_horizontal_ceiling_and_bed_contact():
    stem = Cylinder(5, 10, align=_B)
    cap = Pos(0, 0, 10) * Cylinder(15, 2, align=_B)
    part = stem + cap
    ceilings = horizontal_ceilings(part)
    assert len(ceilings) == 1 and ceilings[0][0] == pytest.approx(10.0)
    assert bed_contact_area_mm2(part) == pytest.approx(math.pi * 25, rel=1e-6)
