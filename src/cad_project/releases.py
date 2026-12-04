"""Frozen, versioned file archive of a model's generated artifacts.

Generic (works for every model in the repository). ``create_release``
copies the files of a **passed** validation run into
``<model output root>/releases/v<spec_version>[/<variant>]/`` together with
a ``manifest.json`` (model id, spec version, variant, git commit, SHA-256
of every file). A release is immutable: an existing release directory is
never overwritten — publishing changed geometry requires bumping
``spec_version`` in the model's ``parameters.yaml`` (see
``specs/planter/decisions.md``, "Wersjonowanie: archiwum plików").

The live build output (``output/<model>/...``) keeps being overwritten by
every build; only ``releases/`` is frozen.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cad_project.parameters import REPO_ROOT

MANIFEST_NAME = "manifest.json"
_SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


class ReleaseError(RuntimeError):
    """A release cannot be created (failed validation, existing version, ...)."""


@dataclass(frozen=True)
class ReleaseOutcome:
    path: Path
    manifest: dict[str, Any]


def release_dir(output_root: Path, spec_version: str, variant: str | None = None) -> Path:
    base = output_root / "releases" / f"v{spec_version}"
    return base / variant if variant else base


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


#: pipeline outputs (STEP/STL/PNG/reports/releases) — not source code
GENERATED_DIR = "output"


def _git_state(repo_root: Path) -> dict[str, Any]:
    """Best-effort git commit and dirty flag (``None`` outside a git checkout)."""
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=repo_root, capture_output=True, text=True, check=True
        ).stdout.strip()
        # generated files under output/ are rewritten by the pipeline that
        # precedes every release — only source changes make a release dirty
        status = subprocess.run(
            ["git", "status", "--porcelain", "--", ".", f":(exclude){GENERATED_DIR}"],
            cwd=repo_root, capture_output=True, text=True, check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return {"commit": None, "dirty": None}
    return {"commit": commit, "dirty": bool(status.strip())}


def create_release(
    *,
    output_root: Path,
    model_id: str,
    spec_version: str,
    report: Mapping[str, Any],
    files: Mapping[str, Path],
    variant: str | None = None,
    repo_root: Path = REPO_ROOT,
) -> ReleaseOutcome:
    """Archive ``files`` (archive name -> source path) as an immutable release.

    Raises :class:`ReleaseError` if the validation ``report`` did not pass,
    belongs to another model/version, a file is missing, or this version
    (and variant) was already released.
    """
    if not _SEMVER.match(spec_version):
        raise ReleaseError(f"spec_version '{spec_version}' is not MAJOR.MINOR.PATCH.")
    if report.get("status") != "passed":
        raise ReleaseError(
            f"Refusing to release {model_id} v{spec_version}: validation status is "
            f"'{report.get('status')}', not 'passed'."
        )
    if report.get("model_id") != model_id or report.get("spec_version") != spec_version:
        raise ReleaseError(
            "Validation report does not match the release "
            f"(report: {report.get('model_id')} v{report.get('spec_version')}, "
            f"release: {model_id} v{spec_version})."
        )
    missing = [str(src) for src in files.values() if not src.is_file() or src.stat().st_size == 0]
    if missing:
        raise ReleaseError(f"Missing or empty artifact(s), run the full pipeline first: {missing}")

    target = release_dir(output_root, spec_version, variant)
    if target.exists():
        raise ReleaseError(
            f"Release {target} already exists and is immutable. Bump spec_version in the "
            "model's parameters.yaml to publish changed geometry."
        )

    tmp = target.with_name(target.name + ".tmp")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    try:
        entries = {}
        for name, src in sorted(files.items()):
            dest = tmp / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            entries[name] = {"sha256": _sha256(dest), "size_bytes": dest.stat().st_size}
        manifest = {
            "model_id": model_id,
            "spec_version": spec_version,
            "variant": variant,
            "released_at": datetime.now(UTC).isoformat(),
            "git": _git_state(repo_root),
            "validation_status": report.get("status"),
            "files": entries,
        }
        (tmp / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        tmp.rename(target)
    except Exception:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return ReleaseOutcome(path=target, manifest=manifest)


def list_releases(output_root: Path) -> list[dict[str, Any]]:
    """All manifests under ``output_root/releases``, sorted by path."""
    root = output_root / "releases"
    if not root.exists():
        return []
    return [
        json.loads(m.read_text(encoding="utf-8")) | {"path": str(m.parent)}
        for m in sorted(root.rglob(MANIFEST_NAME))
    ]
