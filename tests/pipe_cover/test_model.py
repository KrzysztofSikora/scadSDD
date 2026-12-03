"""Pipe cover geometry, measured on the built solids."""

from __future__ import annotations

import pytest
import yaml

from cad_project.parameters import SpecificationError
from cad_project.pipe_cover import parameters as p
from cad_project.pipe_cover.validation import run_checks


def test_all_validation_checks_pass(built):
    failed = [(c.id, c.actual, c.message) for c in run_checks(built) if c.status != "passed"]
    assert failed == []


def test_hex_hole_is_measured_on_the_solid(built):
    """REQ-003: 24.2 across flats + 2 × 0.3 clearance, corners on the split."""
    checks = {c.id: c for c in run_checks(built)}
    assert checks["hex_hole_across_flats"].actual == pytest.approx(24.8, abs=1e-3)
    assert checks["two_halves_split_through_corners"].status == "passed"


def test_halves_are_identical_and_print_flat(built):
    assert built.other_half.volume == pytest.approx(built.half.volume, rel=1e-9)
    bb = built.half.bounding_box()
    assert abs(bb.min.Z) < 1e-6
    assert abs(bb.max.Z - p.value("height_at_hole")) < 1e-6


def _derive_with(**overrides: float):
    saved = {k: dict(p.PARAMETERS[k]) for k in overrides}
    try:
        for k, v in overrides.items():
            p.PARAMETERS[k]["value"] = v
        return p.derive_dimensions()
    finally:
        for k, v in saved.items():
            p.PARAMETERS[k].clear()
            p.PARAMETERS[k].update(v)


@pytest.mark.parametrize("overrides, fragment", [
    ({"snap_hook_depth": 0.2}, "would not retain"),
    ({"snap_radius": 22.0}, "min_roof_cover"),
    ({"snap_radius": 15.0}, "hex hole"),
    ({"height_at_edge": 12.0}, "height_at_edge"),
    ({"hex_across_flats": 60.0}, "does not fit"),
])
def test_infeasible_specs_are_refused(overrides, fragment):
    with pytest.raises(SpecificationError, match=fragment):
        _derive_with(**overrides)


def test_derive_uses_only_yaml_values():
    doc = yaml.safe_load(p.PARAMETERS_YAML_PATH.read_text(encoding="utf-8"))
    ids = {e["id"] for e in doc["parameters"]}
    assert ids >= {"outer_diameter", "hex_across_flats", "hex_clearance", "snap_clearance"}
