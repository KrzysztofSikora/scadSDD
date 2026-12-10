"""Where each model's spec, sources and reports live (single registry)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class ModelPaths:
    key: str
    specs: Path
    output: Path
    reports_glob: str  # relative to REPO_ROOT

    @property
    def parameters_yaml(self) -> Path:
        return self.specs / "parameters.yaml"

    @property
    def spec_md(self) -> Path:
        return self.specs / "spec.md"

    @property
    def decisions_md(self) -> Path:
        return self.specs / "decisions.md"

    @property
    def requirements_yaml(self) -> Path:
        return self.specs / "requirements.yaml"


def models(root: Path = REPO_ROOT) -> dict[str, ModelPaths]:
    return {
        "bracket": ModelPaths("bracket", root / "specs", root / "output",
                              "output/reports/validation-report.json"),
        "rifle-mount": ModelPaths("rifle-mount", root / "specs" / "rifle-mount",
                                  root / "output" / "rifle-mount",
                                  "output/rifle-mount/reports/validation-report.json"),
        "planter": ModelPaths("planter", root / "specs" / "planter", root / "output" / "planter",
                              "output/planter/*/reports/validation-report.json"),
        "pipe-cover": ModelPaths("pipe-cover", root / "specs" / "pipe-cover",
                                 root / "output" / "pipe-cover",
                                 "output/pipe-cover/reports/validation-report.json"),
        "moss-pole-planter": ModelPaths("moss-pole-planter", root / "specs" / "moss-pole-planter",
                                        root / "output" / "moss-pole-planter",
                                        "output/moss-pole-planter/reports/validation-report.json"),
        "pipe-rosette": ModelPaths("pipe-rosette", root / "specs" / "pipe-rosette",
                                   root / "output" / "pipe-rosette",
                                   "output/pipe-rosette/reports/validation-report.json"),
        "vase-lid": ModelPaths("vase-lid", root / "specs" / "vase-lid", root / "output" / "vase-lid",
                               "output/vase-lid/reports/validation-report.json"),
        "aquarium-lid": ModelPaths("aquarium-lid", root / "specs" / "aquarium-lid", root / "output" / "aquarium-lid",
                                   "output/aquarium-lid/reports/validation-report.json"),
        "vase-filter": ModelPaths("vase-filter", root / "specs" / "vase-filter", root / "output" / "vase-filter",
                                  "output/vase-filter/reports/validation-report.json"),
        "flower-wave-vase": ModelPaths("flower-wave-vase", root / "specs" / "flower-wave-vase",
                                       root / "output" / "flower-wave-vase",
                                       "output/flower-wave-vase/reports/validation-report.json"),
    }


def get(key: str, root: Path = REPO_ROOT) -> ModelPaths:
    registry = models(root)
    if key not in registry:
        raise SystemExit(f"Unknown model '{key}'. Known: {sorted(registry)}")
    return registry[key]
