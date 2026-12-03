"""Deterministic process tools (tools/*.py) on throw-away copies in tmp_path."""

from __future__ import annotations

import datetime as dt
import shutil
from pathlib import Path

import yaml
from tools import check_print_scale, check_requirements, scaffold_model, spec_bump, spec_sync
from tools._models import REPO_ROOT


def _version(root: Path) -> tuple[int, int, int]:
    doc = yaml.safe_load((root / "specs/planter/parameters.yaml").read_text(encoding="utf-8"))
    major, minor, patch = (int(x) for x in doc["project"]["spec_version"].split("."))
    return major, minor, patch


def _copy_planter_specs(tmp: Path) -> Path:
    dst = tmp / "specs" / "planter"
    shutil.copytree(REPO_ROOT / "specs" / "planter", dst)
    (tmp / "output" / "planter").mkdir(parents=True)
    return tmp


def test_real_specs_are_in_sync():
    for model in ("bracket", "rifle-mount", "planter"):
        assert spec_sync.main([model, "--check"]) == 0


def test_spec_sync_detects_and_repairs_drift(tmp_path: Path):
    root = _copy_planter_specs(tmp_path)
    params = root / "specs" / "planter" / "parameters.yaml"
    old = ".".join(map(str, _version(root)))
    params.write_text(params.read_text(encoding="utf-8").replace(
        f'spec_version: "{old}"', f'spec_version: "{old}9"'), encoding="utf-8")
    assert spec_sync.main(["planter", "--check"], root=root) == 1
    assert spec_sync.main(["planter", "--write"], root=root) == 0
    assert spec_sync.main(["planter", "--check"], root=root) == 0


def test_bump_levels():
    assert spec_bump.bumped((3, 0, 0), "major") == (4, 0, 0)
    assert spec_bump.bumped((3, 1, 4), "minor") == (3, 2, 0)
    assert spec_bump.bumped((3, 1, 4), "patch") == (3, 1, 5)


def test_spec_bump_updates_version_mirror_and_decisions(tmp_path: Path):
    root = _copy_planter_specs(tmp_path)
    major, minor, _ = _version(root)
    new = f"{major}.{minor + 1}.0"
    rc = spec_bump.main(["planter", "minor", "--reason", "nowy wariant", "--req", "REQ-002"],
                        root=root, today=dt.date(2026, 12, 2))
    assert rc == 0
    doc = yaml.safe_load((root / "specs/planter/parameters.yaml").read_text(encoding="utf-8"))
    assert doc["project"]["spec_version"] == new
    assert spec_sync.main(["planter", "--check"], root=root) == 0
    spec = (root / "specs/planter/spec.md").read_text(encoding="utf-8")
    assert f"`{new}`" in spec
    decisions = (root / "specs/planter/decisions.md").read_text(encoding="utf-8")
    assert f"## 2026-12-02 — v{new} — nowy wariant" in decisions
    assert "REQ-002" in decisions


def test_spec_bump_requires_a_requirement_and_refuses_released_version(tmp_path: Path):
    root = _copy_planter_specs(tmp_path)
    assert spec_bump.main(["planter", "major", "--reason", "x"], root=root) == 1
    (root / f"output/planter/releases/v{_version(root)[0] + 1}.0.0").mkdir(parents=True)
    assert spec_bump.main(["planter", "major", "--reason", "x", "--req", "REQ-1"], root=root) == 1


def _ledger(**req) -> dict:
    base = {"id": "REQ-001", "text": "t", "source": "s", "status": "active"}
    base.update(req)
    return {"model_id": "m", "requirements": [base]}


def test_ledger_active_requirement_must_be_verified():
    problems, _ = check_requirements.verify(_ledger(), REPO_ROOT, [])
    assert any("not verified" in p for p in problems)


def test_ledger_resolves_tests_and_checks():
    ok_test = "test:tests/test_process_tools.py::test_bump_levels"
    report = {"checks": [{"id": "c1", "status": "passed"}], "variant": {"id": "v"}}
    problems, _ = check_requirements.verify(
        _ledger(verified_by=[ok_test, "check:c1"]), REPO_ROOT, [report])
    assert problems == []
    problems, _ = check_requirements.verify(
        _ledger(verified_by=["test:tests/test_process_tools.py::nope", "check:c2"]),
        REPO_ROOT, [report])
    assert len(problems) == 2


def test_ledger_skips_checks_declared_not_applicable():
    ran = {"checks": [{"id": "c1", "status": "passed"}], "variant": {"id": "a"}}
    skipped = {"checks": [], "variant": {"id": "b"}, "not_applicable_checks": {"c1": "why"}}
    silent = {"checks": [], "variant": {"id": "c"}}
    led = _ledger(verified_by=["check:c1"])
    assert check_requirements.verify(led, REPO_ROOT, [ran, skipped])[0] == []
    problems, _ = check_requirements.verify(led, REPO_ROOT, [ran, silent])
    assert any("missing" in p for p in problems)
    problems, _ = check_requirements.verify(led, REPO_ROOT, [skipped])
    assert any("not applicable in any report" in p for p in problems)


def test_ledger_open_conflict_blocks():
    _, questions = check_requirements.verify(
        _ledger(status="open-conflict", conflicts_with=["REQ-002"], question="A czy B?"),
        REPO_ROOT, [])
    assert questions and "A czy B?" in questions[0]


def test_ledger_superseded_must_point_to_active():
    ledger = _ledger(status="superseded", superseded_by="REQ-404")
    problems, _ = check_requirements.verify(ledger, REPO_ROOT, [])
    assert any("superseded_by" in p for p in problems)


def test_planter_ledger_is_well_formed():
    """Structure only (no reports): every active entry names its verification."""
    ledger = yaml.safe_load((REPO_ROOT / "specs/planter/requirements.yaml").read_text("utf-8"))
    for r in ledger["requirements"]:
        assert r["status"] in check_requirements.STATUSES
        if r["status"] == "active":
            assert r.get("verified_by"), r["id"]
            for ref in r["verified_by"]:
                if ref.startswith("test:"):
                    assert check_requirements._test_exists(REPO_ROOT, ref[5:]), ref


def test_scaffold_creates_skeleton_and_refuses_overwrite(tmp_path: Path):
    args = ["lamp-shade", "--model-id", "lamp-shade-001", "--title", "Lamp Shade"]
    assert scaffold_model.main(args, root=tmp_path) == 0
    params = tmp_path / "specs/lamp-shade/parameters.yaml"
    spec = tmp_path / "specs/lamp-shade/spec.md"
    assert yaml.safe_load(params.read_text("utf-8"))["parameters"] == []
    assert spec_sync.in_sync(params, spec)
    assert (tmp_path / "src/cad_project/lamp_shade/model.py").exists()
    assert scaffold_model.main(args, root=tmp_path) == 1


def test_print_scale_lint_covers_every_model():
    assert check_print_scale.lint() == []
    assert set(check_print_scale.SCALE_LOCKED) == set(check_print_scale.models())


def test_print_scale_rejects_the_shrunk_planter_print():
    # 21.95 % in the slicer: 0.5 mm clearance → 0.11 mm, insert did not fit.
    (fit,) = check_print_scale.locked_dimensions("planter")
    assert fit.param_id == "fit_clearance"
    assert abs(fit.effective(0.2195) - 0.5 * 0.2195) < 1e-9
    assert not fit.allowed(0.2195)
    assert fit.allowed(1.0)
    assert check_print_scale.main(["planter", "--scale", "21.95"]) == 1
    assert check_print_scale.main(["planter", "--scale", "1.0"]) == 0


def test_print_scale_range_comes_from_spec_tolerance():
    dims = check_print_scale.locked_dimensions("planter")
    lo, hi = check_print_scale.allowed_range(dims)
    fit = dims[0]
    assert abs(lo - (1 - fit.tolerance / fit.value)) < 1e-9
    assert abs(hi - (1 + fit.tolerance / fit.value)) < 1e-9


def test_print_scale_lint_flags_an_undeclared_clearance(tmp_path: Path):
    shutil.copytree(REPO_ROOT / "specs", tmp_path / "specs")
    p = tmp_path / "specs" / "planter" / "parameters.yaml"
    p.write_text(p.read_text(encoding="utf-8").replace(
        "  - id: fit_clearance", "  - id: lid_clearance\n    value: 0.3\n    unit: mm\n"
        "  - id: fit_clearance", 1), encoding="utf-8")
    assert any("lid_clearance" in x for x in check_print_scale.lint(tmp_path))
