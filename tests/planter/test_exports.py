"""Exports, previews and the generic release archive (tmp_path only)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from cad_project.exports import export_step_file, export_stl_file
from cad_project.planter.diagrams import render_section_diagram
from cad_project.planter.model import print_oriented
from cad_project.releases import ReleaseError, create_release, list_releases, release_dir
from cad_project.rendering import render_scene_png


def test_export_all_parts(built_result, tmp_path: Path):
    for name, part in built_result.parts().items():
        assert export_step_file(part, tmp_path / f"{name}.step").status == "passed"
        oriented = print_oriented(name, part)
        assert export_stl_file(oriented, tmp_path / f"{name}.stl").status == "passed"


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
