from __future__ import annotations

import pytest

from cad_project.flower_wave_vase.model import build_model
from cad_project.flower_wave_vase.validation import run_checks


@pytest.fixture(scope="session")
def built():
    return build_model()


@pytest.fixture(scope="session")
def checks(built):
    return {c.id: c for c in run_checks(built)}
