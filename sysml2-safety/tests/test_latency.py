"""Tests for flow latency analysis."""

import pytest

from sysml2_safety.model.loader import load_safety_model
from sysml2_safety.model.graph import build_connection_graph
from sysml2_safety.analysis.latency import run_latency_analysis


@pytest.fixture
def flight_model(models_dir):
    return load_safety_model(models_dir / "flight_control.sysml")


def test_latency_finds_paths(flight_model):
    graph = build_connection_graph(flight_model)
    results = run_latency_analysis(flight_model, graph)
    assert len(results.paths) >= 2


def test_latency_computes_delay(flight_model):
    graph = build_connection_graph(flight_model)
    results = run_latency_analysis(flight_model, graph)
    for path in results.paths:
        # adc(5) + fc/backupFc(10) + actuator(2) = 17ms
        assert path.total_latency_ms == pytest.approx(17.0)


def test_latency_budget_check(flight_model):
    graph = build_connection_graph(flight_model)
    results = run_latency_analysis(flight_model, graph)
    for path in results.paths:
        if path.budget_ms:
            assert path.within_budget is True
