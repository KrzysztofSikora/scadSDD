from __future__ import annotations

import pytest

from cad_project.pipe_rosette.validation import build_all, run_checks


@pytest.fixture(scope="session")
def built():
    """All outline × profile combinations (~1 s)."""
    return build_all()


@pytest.fixture(scope="session")
def checks(built):
    return {c.id: c for c in run_checks(built)}
