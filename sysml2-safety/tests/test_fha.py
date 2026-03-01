"""Tests for Functional Hazard Assessment."""

import pytest

from sysml2_safety.model.loader import load_safety_model
from sysml2_safety.model.graph import build_connection_graph
from sysml2_safety.analysis.fha import run_fha


@pytest.fixture
def flight_model(models_dir):
    return load_safety_model(models_dir / "flight_control.sysml")


def test_fha_finds_all_hazards(flight_model):
    graph = build_connection_graph(flight_model)
    results = run_fha(flight_model, graph)
    assert len(results.hazards) >= 2


def test_fha_hazard_properties(flight_model):
    graph = build_connection_graph(flight_model)
    results = run_fha(flight_model, graph)
    h1 = next(h for h in results.hazards if h.hazard_id == "H-1")
    assert h1.severity == "Catastrophic"
    assert h1.dal == "A"
    assert h1.risk_level.name == "ACCEPTABLE"


def test_fha_auto_derives_dal(flight_model):
    graph = build_connection_graph(flight_model)
    results = run_fha(flight_model, graph)
    h2 = next(h for h in results.hazards if h.hazard_id == "H-2")
    assert h2.dal == "B"
    assert h2.dal_auto_derived is True
