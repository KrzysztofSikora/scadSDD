"""Spec compliance for "Pokrywka do szklanego wazonu z plexi"."""

from __future__ import annotations

import yaml

from cad_project.vase_lid import parameters as p


def test_spec_md_fenced_yaml_matches_parameters_yaml():
    text = p.SPEC_MD_PATH.read_text(encoding="utf-8")
    start = text.index("```yaml") + len("```yaml")
    end = text.index("```", start)
    assert yaml.safe_load(text[start:end]) == yaml.safe_load(
        p.PARAMETERS_YAML_PATH.read_text(encoding="utf-8")
    )
