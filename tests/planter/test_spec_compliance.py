"""Consistency between specs/planter/parameters.yaml, spec.md and the code."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from cad_project.exports import ExportOutcome
from cad_project.measurements import measure
from cad_project.parameters import SpecificationError
from cad_project.planter import parameters as p
from cad_project.planter.model import PART_NAMES
from cad_project.planter.validation import build_report, error_report
from cad_project.rendering import RenderOutcome


def test_parameters_yaml_has_required_ids():
    doc = p.load_parameters_yaml()
    assert {e["id"] for e in doc["parameters"]} >= p._REQUIRED_PARAMETER_IDS


def test_spec_md_fenced_yaml_matches_parameters_yaml_exactly():
    assert p.load_spec_md_parameters() == p.load_parameters_yaml()


def test_project_metadata_matches_parameters_yaml():
    doc = p.load_parameters_yaml()
    assert doc["project"]["model_id"] == p.MODEL_ID == "self-watering-planter-001"
    assert doc["project"]["spec_version"] == p.SPEC_VERSION
    assert doc["default_variant"] == p.DEFAULT_VARIANT


def test_module_constants_match_parameters_yaml_independently():
    by_id = {e["id"]: e for e in p.load_parameters_yaml()["parameters"]}
    assert by_id["wall_thickness"]["value"] == p.WALL_THICKNESS_MM
    assert by_id["fit_clearance"]["value"] == p.FIT_CLEARANCE_MM
    assert by_id["fill_tube_inner_diameter"]["value"] == p.FILL_TUBE_INNER_DIAMETER_MM
    assert by_id["max_overhang_angle_deg"]["value"] == p.MAX_OVERHANG_ANGLE_DEG
    assert by_id["wick_column_diameter_max"]["value"] == p.WICK_COLUMN_DIAMETER_MAX_MM
    assert by_id["wick_column_height"]["value"] == p.WICK_COLUMN_HEIGHT_MM
    assert by_id["decor_zone_depth"]["value"] == p.DECOR_ZONE_DEPTH_MM
    assert by_id["funnel_radial_slope_deg"]["value"] == p.FUNNEL_RADIAL_SLOPE_DEG
    assert by_id["funnel_pleat_count"]["value"] == p.FUNNEL_PLEAT_COUNT
    assert by_id["min_soil_depth"]["value"] == p.MIN_SOIL_DEPTH_MM


def test_medium_variant_matches_yaml():
    raw = {v["id"]: v for v in p.load_parameters_yaml()["variants"]}["medium"]
    v = p.get_variant("medium")
    assert v.outer_diameter_mm == raw["outer_diameter"]
    assert v.height_mm == raw["height"]
    assert v.texture.type == raw["texture"]["type"]
    assert v.texture.count == raw["texture"]["count"]


def test_unknown_variant_raises():
    with pytest.raises(SpecificationError, match="Unknown planter variant"):
        p.get_variant("does-not-exist")


def _doc_with(mutator) -> str:
    doc = p.load_parameters_yaml()
    mutator(doc)
    return yaml.safe_dump(doc, allow_unicode=True)


def test_missing_parameter_is_refused():
    text = _doc_with(lambda d: d["parameters"].pop(0))
    with pytest.raises(SpecificationError, match="missing required parameter"):
        p._load_yaml_document(text, "mutated")


def test_unknown_texture_type_is_refused():
    def mutate(d):
        d["variants"][0]["texture"] = {"type": "voronoi-unknown"}

    with pytest.raises(SpecificationError, match="unknown texture type"):
        p._load_yaml_document(_doc_with(mutate), "mutated")


def test_incomplete_texture_is_refused():
    def mutate(d):
        d["variants"][0]["texture"] = {"type": "spiral_ribs", "depth": 1.0}

    with pytest.raises(SpecificationError, match="Refusing to guess"):
        p._load_yaml_document(_doc_with(mutate), "mutated")


def test_default_variant_must_exist():
    def mutate(d):
        d["default_variant"] = "nope"

    with pytest.raises(SpecificationError, match="default_variant"):
        p._load_yaml_document(_doc_with(mutate), "mutated")


def test_report_structure(built_result, tmp_path: Path):
    ok = ExportOutcome(status="passed", path=str(tmp_path / "x"))
    prev = RenderOutcome(status="passed", path=str(tmp_path / "x.png"))
    report = build_report(
        built_result,
        {name: measure(part) for name, part in built_result.parts().items()},
        {name: (ok, ok, prev) for name in PART_NAMES},
        {"assembly": prev},
        include_rebuild_checks=False,
    )
    assert set(report["parts"]) == set(PART_NAMES)
    for key in ("status", "spec_version", "model_id", "variant", "volumes", "parts", "checks", "exports"):
        assert key in report
    assert report["variant"]["id"] == p.DEFAULT_VARIANT
    assert report["status"] == "passed", [c for c in report["checks"] if c["status"] != "passed"]
    for check in report["checks"]:
        for field in ("id", "description", "expected", "actual", "tolerance", "status"):
            assert field in check


def test_error_report_structure():
    report = error_report(RuntimeError("boom"), "all", "medium")
    assert report["status"] == "failed"
    assert "boom" in report["checks"][0]["actual"]
