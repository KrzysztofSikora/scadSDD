"""REQ-025: parametric OpenSCAD source for MakerWorld — look only, the rest locked."""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pytest

from cad_project.measurements import measure
from cad_project.moss_pole_planter import model as m
from cad_project.moss_pole_planter import parameters as p
from cad_project.moss_pole_planter.openscad import render_scad
from cad_project.moss_pole_planter.openscad_check import (
    INFEASIBLE_LOOKS,
    compare,
    openscad_binary,
    render,
)
from cad_project.parameters import SpecificationError
from cad_project.stl_mesh import read_stl

LOOK = {"window_length", "window_width", "window_tilt_deg", "windows_per_row", "window_row_pitch",
        "twist_rib_count", "twist_rib_height", "twist_angle_deg"}
needs_openscad = pytest.mark.skipif(openscad_binary() is None, reason="openscad not installed")


def _with(**overrides: float):
    saved = {k: dict(p.PARAMETERS[k]) for k in overrides}
    try:
        for k, v in overrides.items():
            p.PARAMETERS[k]["value"] = v
        return p.derive_dimensions()
    finally:
        for k, v in saved.items():
            p.PARAMETERS[k].clear()
            p.PARAMETERS[k].update(v)


def _customizer(text: str) -> dict[str, str]:
    visible = text.split("/* [Hidden] */")[0]
    return dict(re.findall(r"^(\w+) = ([^;]+);", visible, flags=re.M))


def test_customizer_exposes_only_the_look():
    """User decision „Tylko wygląd”: part selector + leaf windows + twist; defaults from YAML."""
    found = _customizer(render_scad(p.derive_dimensions()))
    assert set(found) == LOOK | {"part"}
    for pid in LOOK:
        assert float(found[pid]) == pytest.approx(p.value(pid)), pid


def test_locked_constants_come_from_the_model():
    text = render_scad(p.derive_dimensions())
    d = p.derive_dimensions()
    hidden = dict(re.findall(r"^([A-Z_]+) = ([^;]+);", text.split("/* [Hidden] */")[1], flags=re.M))
    assert float(hidden["TH_PITCH"]) == pytest.approx(d.thread.pitch_mm)
    assert float(hidden["TH_FEMALE_BORE_R"]) == pytest.approx(d.thread.female_bore_r_mm)
    assert float(hidden["STEM_LENGTH"]) == pytest.approx(d.stem.length_mm)
    assert "{{" not in text


@pytest.mark.parametrize("overrides, fragment", INFEASIBLE_LOOKS)
def test_infeasible_looks_are_refused_by_the_model_too(overrides, fragment):
    """The .scad asserts mirror derive_dimensions(): the same looks are refused on both sides."""
    with pytest.raises(SpecificationError, match=fragment):
        _with(**overrides)


@needs_openscad
def test_another_look_matches_the_model(tmp_path: Path):
    """A non-default look set in the customizer gives the same segment as Build123d with
    the same values — the look parameters drive both models identically."""
    look = {"window_length": 17.0, "window_width": 6.0, "window_tilt_deg": 12.0,
            "windows_per_row": 6, "window_row_pitch": 12.0}
    d = _with(**look)
    ref = m.build_segment(d).part
    scad = tmp_path / "m.scad"
    scad.write_text(render_scad(p.derive_dimensions()), encoding="utf-8")
    r = render(scad, tmp_path / "segment.stl", "segment", look)
    assert r.returncode == 0, r.log[-500:]
    result = compare(d, "segment", ref, read_stl(r.stl))
    assert result["ok"], result
    assert measure(ref).volume_mm3 != pytest.approx(
        measure(m.build_segment(p.derive_dimensions()).part).volume_mm3, rel=1e-3)
    assert np.isfinite(result["volume_dev_pct"])


@needs_openscad
def test_default_look_matches_the_model(built):
    """The on-demand `cli openscad` check: every part of the default look matches Build123d
    and the infeasible looks are refused by the .scad asserts."""
    from cad_project.moss_pole_planter.openscad_check import check_openscad
    from cad_project.moss_pole_planter.validation import print_oriented_parts

    matches, refusals = check_openscad(built.dimensions, print_oriented_parts(built))
    assert matches["ok"], matches
    assert refusals["ok"], refusals
