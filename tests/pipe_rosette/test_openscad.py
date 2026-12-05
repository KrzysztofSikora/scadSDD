"""REQ-001: MakerWorld OpenSCAD source of the rosette (generated on demand)."""

from __future__ import annotations

import re

import pytest

from cad_project.openscad_tools import openscad_binary
from cad_project.pipe_rosette import parameters as p
from cad_project.pipe_rosette.openscad import render_scad

needs_openscad = pytest.mark.skipif(openscad_binary() is None, reason="openscad not installed")


def test_customizer_parameters():
    """Look/size in the Customizer with YAML defaults; snap and clearances hidden."""
    text = render_scad()
    visible = dict(re.findall(r"^(\w+) = ([^;]+);", text.split("/* [Hidden] */")[0], flags=re.M))
    assert set(visible) == set(p.LOOK_IDS) | {"part"}
    for pid in p.LOOK_IDS:
        v = p.PARAMETERS[pid]["value"]
        if isinstance(v, str):
            assert visible[pid] == f'"{v}"'
        else:
            assert float(visible[pid]) == pytest.approx(float(v))
    hidden = text.split("/* [Hidden] */")[1]
    assert re.search(rf"^snap_clearance = {p.value('snap_clearance'):g};", hidden, flags=re.M)
    assert "{{" not in text


@needs_openscad
def test_default_rosettes_match_the_model():
    from cad_project.pipe_rosette.openscad_check import check_openscad

    matches, refusals = check_openscad()
    assert matches["ok"], matches
    assert refusals["ok"], refusals
