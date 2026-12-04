from __future__ import annotations

import pytest

from cad_project.moss_pole_planter.model import build_model
from cad_project.moss_pole_planter.validation import run_checks


@pytest.fixture(scope="session")
def built():
    """One full build (~15 s) shared by the whole test session."""
    return build_model()


@pytest.fixture(scope="session")
def checks(built):
    """One validation run (~45 s: thread intersections, printability scans)."""
    return {c.id: c for c in run_checks(built)}
