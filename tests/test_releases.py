"""Release metadata: the git dirty flag reflects source changes only (REQ-018)."""

from __future__ import annotations

import subprocess
from pathlib import Path

from cad_project.releases import _git_state


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


def test_dirty_ignores_generated_output(tmp_path: Path):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@example.invalid")
    _git(tmp_path, "config", "user.name", "t")
    (tmp_path / "src.py").write_text("x = 1\n")
    (tmp_path / "output").mkdir()
    (tmp_path / "output" / "part.stl").write_text("old\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "init")
    (tmp_path / "output" / "part.stl").write_text("regenerated\n")
    (tmp_path / "output" / "new.png").write_text("png\n")
    state = _git_state(tmp_path)
    assert state["dirty"] is False
    (tmp_path / "src.py").write_text("x = 2\n")
    assert _git_state(tmp_path)["dirty"] is True
