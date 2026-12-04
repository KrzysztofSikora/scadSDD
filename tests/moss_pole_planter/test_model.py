"""Moss-pole planter geometry, measured on the built solids."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from build123d import Align, Cylinder, Pos

from cad_project.measurements import measure
from cad_project.moss_pole_planter import parameters as p
from cad_project.moss_pole_planter.model import lid_print_oriented
from cad_project.moss_pole_planter.validation import print_oriented_parts
from cad_project.parameters import SpecificationError

_BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


def test_all_validation_checks_pass(checks):
    failed = [(c.id, c.actual, c.message) for c in checks.values() if c.status != "passed"]
    assert failed == []


def test_system_has_all_parts(built):
    """REQ-002 / REQ-011 / REQ-021 / REQ-022: pole (stem + sieve + segments + reservoir + lid)
    and pot = cover + insert, no saucer."""
    names = [pl.name for pl in built.placements]
    n = p.value("segment_count")
    assert names == ["cover", "insert", "stem", "sieve", *[f"segment-{i + 1}" for i in range(int(n))],
                     "reservoir", "lid"]
    zs = [pl.z_mm for pl in built.placements]
    assert zs == sorted(zs)


def _spigot_outer_diameter(part, z_lo: float, z_hi: float) -> float:
    band = part & (Pos(0, 0, z_lo) * Cylinder(100, z_hi - z_lo, align=_BOTTOM))
    bb = band.bounding_box()
    return max(bb.size.X, bb.size.Y)


def test_one_thread_everywhere(built, checks):
    """REQ-009: the same external thread on segment, reservoir and lid; the
    same internal thread in segment, reservoir and the insert socket."""
    t = built.dimensions.thread
    z_lo, z_hi = t.pitch_mm, t.engagement_mm - t.pitch_mm  # full-depth turns, away from the fades
    for name in ("stem", "segment", "reservoir", "lid"):
        bp = getattr(built, name)
        assert bp.features.male_thread
        assert _spigot_outer_diameter(bp.part, z_lo, z_hi) == pytest.approx(2 * t.male_apex_r_mm, abs=0.05)
    for name in ("stem", "segment", "reservoir", "insert"):
        assert getattr(built, name).features.female_thread
    assert not built.lid.features.female_thread
    # the same male part screws into each kind of socket without collision
    assert checks["insert_socket_thread_fits"].status == "passed"
    assert checks["stem_socket_thread_fits"].status == "passed"
    assert checks["assembly_no_interference"].status == "passed"


def test_lid_prints_flat_side_down(built):
    lid = lid_print_oriented(built.lid.part)
    bb = lid.bounding_box()
    assert abs(bb.min.Z) < 1e-6
    disc = lid & Cylinder(100, 0.5, align=_BOTTOM)
    assert max(disc.bounding_box().size.X, disc.bounding_box().size.Y) == pytest.approx(
        p.value("pole_outer_diameter"), abs=0.01)


def test_segment_windows_are_declared(built):
    d = built.dimensions
    assert built.segment.features.window_count == d.window_rows * d.windows_per_row
    assert built.reservoir.features.window_count == 0  # the reservoir must hold water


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
    ({"thread_flank_angle_deg": 40.0}, "overhang"),
    ({"thread_pitch": 3.0}, "does not fit in the pitch"),
    ({"segment_length": 240.0}, "max_part_size"),
    ({"cover_bottom_diameter": 210.0}, "overhang"),
    ({"funnel_soil_slope_deg": 50.0}, "funnel_soil_slope_deg"),
    ({"grip_notch_depth": 3.0}, "grip_notch_depth"),
    ({"cover_height": 90.0}, "Cover too low"),
    ({"floor_slot_length": 60.0}, "Funnel slots reach"),
    ({"wick_column_height": 8.0}, "Wick slots"),
    ({"windows_per_row": 16}, "Web between windows"),
    ({"reservoir_length": 40.0}, "Reservoir too short"),
    ({"stem_outer_diameter": 52.0}, "not narrower"),
    ({"window_tilt_deg": 30.0}, "Leaf window overhang"),
    ({"window_width": 12.0}, "Leaf window overhang"),
    ({"sieve_hole_pitch": 4.0}, "Sieve web"),
    ({"soil_surface_below_rim": 150.0}, "too short"),
])
def test_infeasible_specs_are_refused(overrides, fragment):
    with pytest.raises(SpecificationError, match=fragment):
        _derive_with(**overrides)


def test_no_fill_tube(built):
    """REQ-013: no tube in the insert — the water comes from the reservoir on the pole.
    Probe the whole soil annulus at mid height: only the column and the wall are solid."""
    c = built.dimensions.cover
    z = (c.socket_top_z_mm + c.seat_start_z_mm) / 2
    ring = built.insert.part & (Pos(0, 0, z) * Cylinder(c.insert_inner_r(z) - 0.2, 1.0, align=_BOTTOM))
    assert ring is None or ring._wrapped is None or not ring.solids()  # noqa: SLF001
    assert built.insert.features.fill_tube is False


def test_insert_prints_on_column_and_cover_closed(built, checks):
    """REQ-016 / REQ-017 / REQ-011: insert stands on the column plate, smooth funnel
    (supports only under it); cover floor closed."""
    from cad_project.moss_pole_planter.model import insert_print_oriented

    ins = insert_print_oriented(built.insert.part)
    assert abs(ins.bounding_box().min.Z) < 1e-6
    assert checks["funnel_smooth_underside"].status == "passed"
    assert checks["insert_supports_only_under_funnel"].status == "passed"
    assert checks["cover_holds_drainage"].status == "passed"
    assert checks["funnel_soil_side_slope"].actual == pytest.approx(p.value("funnel_soil_slope_deg"),
                                                                    abs=0.5)


_V2_REPORT = (Path(__file__).resolve().parents[2]
              / "output/moss-pole-planter/releases/v2.0.0/reports/validation-report.json")


@pytest.mark.skipif(not _V2_REPORT.exists(), reason="release v2.0.0 archive not present")
def test_untouched_parts_match_v2(built):
    """REQ-019: the twist cover (v2.1.0) and later changes (v3: stem/sieve, v4: leaf windows in
    the segment) leave the insert, reservoir and lid identical to release v2.0.0."""
    old = json.loads(_V2_REPORT.read_text(encoding="utf-8"))["parts"]
    now = print_oriented_parts(built)
    for name in ("insert", "reservoir", "lid"):
        ref, m = old[name]["model"], measure(now[name])
        assert m.volume_mm3 == pytest.approx(ref["volume_mm3"], rel=1e-6), name
        assert m.surface_area_mm2 == pytest.approx(ref["surface_area_mm2"], rel=1e-6), name
        bb = ref["bounding_box_mm"]
        assert (m.bounding_box_mm.x_mm, m.bounding_box_mm.y_mm, m.bounding_box_mm.z_mm) == (
            pytest.approx(bb["x"], abs=1e-3), pytest.approx(bb["y"], abs=1e-3),
            pytest.approx(bb["z"], abs=1e-3)), name
    cover = measure(now["cover"])
    assert cover.volume_mm3 > old["cover"]["model"]["volume_mm3"]   # twist relief adds material


def test_stem_and_sieve_declared(built):
    """REQ-021 / REQ-022 / REQ-024: the stem has no openings, declared sieve holes match the
    geometry; the sieve prints flat."""
    st = built.dimensions.stem
    assert built.stem.features.window_count == 0
    assert built.sieve.features.sieve_hole_count == len(st.sieve_holes) > 0
    bb = built.sieve.part.bounding_box()
    assert pytest.approx(0.0, abs=1e-6) == bb.min.Z
    assert pytest.approx(st.sieve_thickness_mm, abs=1e-6) == bb.size.Z


def test_leaf_window_outline_is_self_supporting():
    """REQ-023: the leaf outline is closed, centred, and its tip + tilt stays within the limit;
    a steeper tilt is refused (see test_infeasible_specs_are_refused)."""
    L, W, tilt = p.value("window_length"), p.value("window_width"), p.value("window_tilt_deg")
    pts = p.leaf_outline(L, W, tilt)
    us, vs = [u for u, _ in pts], [v for _, v in pts]
    assert max(us) + min(us) == pytest.approx(0.0, abs=1e-9)
    assert max(vs) + min(vs) == pytest.approx(0.0, abs=1e-9)
    assert p.leaf_tip_overhang_deg(L, W, tilt) <= p.value("max_overhang_angle_deg")
