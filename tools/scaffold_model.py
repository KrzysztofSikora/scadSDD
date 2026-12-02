"""Create the standard skeleton of a new independent model.

    python tools/scaffold_model.py lamp-shade --model-id lamp-shade-001 --title "Lamp Shade"

Creates specs/<name>/ (spec.md, parameters.yaml, constraints.md,
decisions.md, requirements.yaml), src/cad_project/<pkg>/ (parameters,
model, validation, cli) and tests/<pkg>/ — with **no engineering values**:
parameters.yaml has an empty list and the loader refuses to build until
the spec is filled (SpecificationError). Prints the Makefile / CLAUDE.md /
.gitignore snippets to add (and the tools/_models.py entry) instead of
editing shared files. Refuses to overwrite anything.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

try:
    from tools._models import REPO_ROOT
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tools._models import REPO_ROOT

_NAME = re.compile(r"^[a-z][a-z0-9-]*[a-z0-9]$")

PARAMETERS_YAML = """# Machine-readable parameter source for "{title}".
# THIS FILE IS THE AUTHORITATIVE SOURCE OF TRUTH FOR ALL NUMERIC VALUES.
# Every entry: id, name, value, unit, tolerance, description.
# Values are added only from the user's requirements (requirements.yaml),
# never guessed.

project:
  name: "{title}"
  model_id: "{model_id}"
  spec_version: "0.1.0"
  units: "mm"

parameters: []
"""

SPEC_MD = """# Specyfikacja modelu CAD: {title}

> **Ten plik jest źródłem prawdy dla wymagań.** Patrz `.claude/CLAUDE.md`.

## Metadane

| Pole                  | Wartość                          |
|------------------------|-----------------------------------|
| Nazwa projektu        | {title} |
| Identyfikator modelu  | `{model_id}` |
| Wersja specyfikacji   | `0.1.0`                           |
| Jednostki             | milimetry (mm)                    |

## Opis funkcjonalny

TODO — z wymagań użytkownika (`requirements.yaml`).

## Parametry

Dosłowna kopia `parameters.yaml` (generowana: `python tools/spec_sync.py {name} --write`):

```yaml
```

## Geometria

TODO

## Reguły

TODO

## Oczekiwane wyniki

TODO

## Definition of Done

* Spec, `parameters.yaml` i kopia są zgodne; `check_requirements.py {name}` = OK.
* Pipeline `all` kończy się `status: passed`.
"""

REQUIREMENTS_YAML = """# Requirements ledger for {model_id} — see .claude/skills/requirements-ledger.
# status: active | superseded | open-conflict
# verified_by: ["test:tests/<pkg>/<file>.py::<function>", "check:<validation check id>"]
model_id: "{model_id}"
requirements: []
"""

PARAMETERS_PY = '''"""Single source of truth for "{title}" — loads specs/{name}/parameters.yaml."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from cad_project.parameters import SpecificationError

REPO_ROOT = Path(__file__).resolve().parents[3]
PARAMETERS_YAML_PATH = REPO_ROOT / "specs" / "{name}" / "parameters.yaml"
SPEC_MD_PATH = REPO_ROOT / "specs" / "{name}" / "spec.md"

# Add every id the model needs; the loader refuses a spec that lacks one.
_REQUIRED_PARAMETER_IDS: set[str] = set()


def load_parameters_yaml(path: Path = PARAMETERS_YAML_PATH) -> dict[str, Any]:
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    ids = {{p["id"] for p in doc.get("parameters") or []}}
    missing = _REQUIRED_PARAMETER_IDS - ids
    if missing:
        raise SpecificationError(
            f"{{path}}: missing required parameter id(s) {{sorted(missing)}}. "
            "Refusing to guess values for missing engineering parameters."
        )
    return doc


_DOCUMENT = load_parameters_yaml()
MODEL_ID: str = _DOCUMENT["project"]["model_id"]
SPEC_VERSION: str = _DOCUMENT["project"]["spec_version"]


def check_engineering_preconditions() -> None:
    if not _DOCUMENT.get("parameters"):
        raise SpecificationError(
            "specs/{name}/parameters.yaml has no parameters yet — fill the spec first."
        )
'''

MODEL_PY = '''"""Build123d geometry for "{title}". Never exports or renders."""

from __future__ import annotations

from cad_project.{pkg} import parameters as p


def build_model():  # noqa: ANN201 - return a frozen dataclass with Part(s) + features
    p.check_engineering_preconditions()
    raise NotImplementedError("Geometry not implemented yet (skill cad-generator).")
'''

TEST_PY = '''"""Spec compliance for "{title}"."""

from __future__ import annotations

import yaml

from cad_project.{pkg} import parameters as p


def test_spec_md_fenced_yaml_matches_parameters_yaml():
    text = p.SPEC_MD_PATH.read_text(encoding="utf-8")
    start = text.index("```yaml") + len("```yaml")
    end = text.index("```", start)
    assert yaml.safe_load(text[start:end]) == yaml.safe_load(
        p.PARAMETERS_YAML_PATH.read_text(encoding="utf-8")
    )
'''


def plan(root: Path, name: str, model_id: str, title: str) -> dict[Path, str]:
    pkg = name.replace("-", "_")
    fmt = {"name": name, "pkg": pkg, "model_id": model_id, "title": title}
    from tools import spec_sync  # local import: avoids a cycle at module import

    spec = SPEC_MD.format(**fmt)
    params = PARAMETERS_YAML.format(**fmt)
    spec = spec.replace("```yaml\n```", "```yaml\n" + spec_sync.mirror_body(params) + "```")
    return {
        root / "specs" / name / "parameters.yaml": params,
        root / "specs" / name / "spec.md": spec,
        root / "specs" / name / "constraints.md": f"# Ograniczenia — {title}\n\nTODO\n",
        root / "specs" / name / "decisions.md": f"# Log decyzji projektowych — {title}\n",
        root / "specs" / name / "requirements.yaml": REQUIREMENTS_YAML.format(**fmt),
        root / "src" / "cad_project" / pkg / "__init__.py": f'"""{title} ({model_id})."""\n',
        root / "src" / "cad_project" / pkg / "parameters.py": PARAMETERS_PY.format(**fmt),
        root / "src" / "cad_project" / pkg / "model.py": MODEL_PY.format(**fmt),
        root / "tests" / pkg / "__init__.py": "",
        root / "tests" / pkg / "test_spec_compliance.py": TEST_PY.format(**fmt),
    }


def main(argv: list[str] | None = None, root: Path = REPO_ROOT) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("name", help="kebab-case, e.g. lamp-shade")
    ap.add_argument("--model-id", required=True)
    ap.add_argument("--title", required=True)
    args = ap.parse_args(argv)
    if not _NAME.match(args.name):
        print(f"Invalid name {args.name!r}: use kebab-case [a-z0-9-].")
        return 1
    files = plan(root, args.name, args.model_id, args.title)
    existing = [p for p in files if p.exists()]
    if existing:
        print("Refusing to overwrite:", *[str(p.relative_to(root)) for p in existing], sep="\n  ")
        return 1
    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        print(f"  created  {path.relative_to(root)}")
    pkg = args.name.replace("-", "_")
    print("\nAdd manually (shared files are never edited by this tool):")
    print(f'  tools/_models.py:  "{args.name}": ModelPaths(..., root / "specs" / "{args.name}", '
          f'root / "output" / "{args.name}", "output/{args.name}/reports/validation-report.json")')
    print(f"  Makefile:          {args.name}-all: $(VENV_PYTHON) -m cad_project.{pkg}.cli all")
    print(f"  .gitignore:        output/{args.name}/logs/*")
    print("  .claude/CLAUDE.md: row in the 'Modele w tym repozytorium' table")
    return 0


if __name__ == "__main__":
    sys.exit(main())
