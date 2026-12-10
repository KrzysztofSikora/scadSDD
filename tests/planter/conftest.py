"""Shared fixtures for planter tests: one session-scoped build of the default
variant and one of the Organic Bowl (each build is expensive)."""

from __future__ import annotations

import pytest

from cad_project.planter.model import build_model


@pytest.fixture(scope="session")
def built_result():
    return build_model()


@pytest.fixture(scope="session")
def bowl_result():
    return build_model("organic-bowl")


@pytest.fixture(scope="session")
def petal_result():
    return build_model("petal-crown")


@pytest.fixture(scope="session")
def rose_result():
    return build_model("rose")


@pytest.fixture(scope="session")
def rose_bloom_result():
    return build_model("rose-bloom")
