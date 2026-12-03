from __future__ import annotations

import pytest

from cad_project.pipe_cover.model import build_model


@pytest.fixture(scope="session")
def built():
    return build_model()
