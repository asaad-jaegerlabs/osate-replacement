"""Shared test fixtures for sysml2-safety."""

import pathlib

import pytest

MODELS_DIR = pathlib.Path(__file__).parent / "models"


@pytest.fixture
def models_dir():
    return MODELS_DIR
