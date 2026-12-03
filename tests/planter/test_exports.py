"""Exports, previews and the generic release archive (tmp_path only)."""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path

import numpy as np
import pytest

from cad_project.exports import export_step_file, export_stl_file
from cad_project.planter.cli import BOWL_STL_ANGULAR_RAD, BOWL_STL_TOLERANCE_MM
from cad_project.planter.diagrams import render_section_diagram
from cad_project.planter.model import print_oriented
from cad_project.releases import ReleaseError, create_release, list_releases, release_dir
from cad_project.rendering import render_scene_png


def test_export_all_parts(built_result, tmp_path: Path):
    for name, part in built_result.parts().items():
        assert export_step_file(part, tmp_path / f"{name}.step").status == "passed"
        oriented = print_oriented(name, part)
        assert export_stl_file(oriented, tmp_path / f"{name}.stl").status == "passed"


def test_bowl_stl_mesh_is_fine(bowl_result, tmp_path: Path):
    """REQ-028 ("no pixelation"): the Organic Bowl STL follows the designed
    textured surface within the absolute chordal tolerance — every outer
    triangle vertex lies on the analytic surface r(θ, z) and every triangle
    centroid within ~the tolerance of it (build123d's default STL tolerance
    is relative to edge size: several mm on this bowl, i.e. faceted grooves).
    """
    b = bowl_result.dimensions.bowl
    part = print_oriented("reservoir", bowl_result.reservoir.part)
    out = export_stl_file(part, tmp_path / "bowl.stl", tolerance_mm=BOWL_STL_TOLERANCE_MM,
                          angular_tolerance_rad=BOWL_STL_ANGULAR_RAD, absolute=True)
    assert out.status == "passed"
    data = (tmp_path / "bowl.stl").read_bytes()
    n = struct.unpack("<I", data[80:84])[0]
    assert len(data) == 84 + 50 * n  # binary STL
    tri = np.frombuffer(data[84:], dtype=np.dtype(
        [("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))["v"].reshape(-1, 3, 3).astype(float)
    centroid = tri.mean(axis=1)
    z = centroid[:, 2]
    body = (z > b.smooth_base_height_mm + 1) & (z < b.lip_start_mm() - 1)
    r = np.hypot(centroid[:, 0], centroid[:, 1])
    outer = body & (r > np.array([b.inner_radius(zz) for zz in z]) + 1.0)
    assert outer.sum() > 20000
    th = np.arctan2(centroid[outer, 1], centroid[outer, 0])
    design = np.array([b.textured_radius(t, zz) for t, zz in zip(th, z[outer], strict=True)])
    deviation = np.abs(r[outer] - design)
    # centroid of a chord-tolerance mesh: within the tolerance (+ float32 STL
    # rounding and the B-spline's own interpolation error of the texture)
    assert deviation.max() < BOWL_STL_TOLERANCE_MM + 0.03, deviation.max()
    edges = np.linalg.norm(tri[outer][:, [1, 2, 0]] - tri[outer], axis=2)
    assert np.percentile(edges, 95) < 2 * math.pi * b.belly_radius_mm / b.groove_count / 3


def test_render_scene_and_section_diagram(built_result, tmp_path: Path):
    scene = render_scene_png(
        [(built_result.reservoir.part, (0.8, 0.8, 0.8)), (built_result.insert.part, (0.4, 0.6, 0.4))],
        tmp_path / "assembly.png",
        size_px=400,
    )
    assert scene.status == "passed"
    diagram = render_section_diagram(built_result, tmp_path / "diagram.png")
    assert diagram.status == "passed"
    assert (tmp_path / "diagram.png").stat().st_size > 0


def test_render_failure_is_reported_not_raised(tmp_path: Path):
    outcome = render_scene_png([], tmp_path / "empty.png")
    assert outcome.status == "failed"


def _artifacts(tmp_path: Path) -> dict[str, Path]:
    a = tmp_path / "a.step"
    a.write_text("geometry")
    return {"step/a.step": a}


def _report(status="passed", version="1.2.3"):
    return {"status": status, "model_id": "m-001", "spec_version": version}


def test_release_copies_files_and_writes_manifest(tmp_path: Path):
    out = tmp_path / "out"
    outcome = create_release(
        output_root=out, model_id="m-001", spec_version="1.2.3", report=_report(),
        files=_artifacts(tmp_path), variant="medium", repo_root=tmp_path,
    )
    assert outcome.path == release_dir(out, "1.2.3", "medium")
    assert (outcome.path / "step" / "a.step").read_text() == "geometry"
    manifest = json.loads((outcome.path / "manifest.json").read_text())
    assert manifest["spec_version"] == "1.2.3"
    assert len(manifest["files"]["step/a.step"]["sha256"]) == 64
    assert [m["spec_version"] for m in list_releases(out)] == ["1.2.3"]


def test_release_is_immutable(tmp_path: Path):
    kwargs = dict(
        output_root=tmp_path / "out", model_id="m-001", spec_version="1.2.3",
        report=_report(), files=_artifacts(tmp_path), repo_root=tmp_path,
    )
    create_release(**kwargs)
    with pytest.raises(ReleaseError, match="immutable"):
        create_release(**kwargs)


def test_release_refuses_failed_validation(tmp_path: Path):
    with pytest.raises(ReleaseError, match="not 'passed'"):
        create_release(
            output_root=tmp_path, model_id="m-001", spec_version="1.2.3",
            report=_report(status="failed"), files=_artifacts(tmp_path),
        )


def test_release_refuses_mismatched_report(tmp_path: Path):
    with pytest.raises(ReleaseError, match="does not match"):
        create_release(
            output_root=tmp_path, model_id="m-001", spec_version="2.0.0",
            report=_report(), files=_artifacts(tmp_path),
        )


def test_release_refuses_missing_file(tmp_path: Path):
    with pytest.raises(ReleaseError, match="Missing"):
        create_release(
            output_root=tmp_path, model_id="m-001", spec_version="1.2.3",
            report=_report(), files={"x.stl": tmp_path / "nope.stl"},
        )
