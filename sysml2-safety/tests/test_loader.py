"""Tests for SysML v2 model loading via SySide Automator."""

import pytest
import syside

from sysml2_safety.model.loader import load_safety_model


def test_load_flight_control_model(models_dir):
    model = load_safety_model(models_dir / "flight_control.sysml")
    assert model is not None
    parts = list(model.elements(syside.PartUsage, include_subtypes=True))
    assert len(parts) > 0


def test_load_model_includes_safety_library(models_dir):
    model = load_safety_model(models_dir / "flight_control.sysml")
    elements = list(model.elements(syside.Element, include_subtypes=True))
    names = [e.name for e in elements if e.name]
    assert "Safety" in names or any("hazard" in (n or "") for n in names)


def test_load_nonexistent_file_raises():
    with pytest.raises((FileNotFoundError, Exception)):
        load_safety_model("nonexistent.sysml")


def test_load_directory(models_dir):
    model = load_safety_model(models_dir)
    assert model is not None
    parts = list(model.elements(syside.PartUsage, include_subtypes=True))
    # Should have parts from all models in the directory
    assert len(parts) > 5
