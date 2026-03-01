"""Tests for FMEA / Fault Impact analysis."""

import pytest

from sysml2_safety.model.loader import load_safety_model
from sysml2_safety.model.graph import build_connection_graph
from sysml2_safety.analysis.fmea import run_fmea


@pytest.fixture
def flight_model(models_dir):
    return load_safety_model(models_dir / "flight_control.sysml")


def test_fmea_covers_all_failure_modes(flight_model):
    graph = build_connection_graph(flight_model)
    results = run_fmea(flight_model, graph)
    part_modes = {(e.part_name, e.failure_mode) for e in results.entries}
    assert ("adc", "stale") in part_modes
    assert ("actuator", "jammed") in part_modes


def test_fmea_traces_effects(flight_model):
    graph = build_connection_graph(flight_model)
    results = run_fmea(flight_model, graph)
    adc_entry = next(e for e in results.entries if e.part_name == "adc" and e.failure_mode == "stale")
    assert len(adc_entry.effects_chain) > 0
    affected_parts = [effect["part_name"] for effect in adc_entry.effects_chain]
    assert "fc" in affected_parts or "actuator" in affected_parts
