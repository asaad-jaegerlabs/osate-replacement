"""Tests for inference engine."""

import pytest

from sysml2_safety.model.loader import load_safety_model
from sysml2_safety.model.graph import build_connection_graph, find_node_by_name
from sysml2_safety.inference.failure_modes import extract_failure_modes
from sysml2_safety.inference.redundancy import detect_redundancy, GateType
from sysml2_safety.inference.propagation import find_backward_paths
from sysml2_safety.inference.flow_paths import find_end_to_end_paths


@pytest.fixture
def flight_model(models_dir):
    return load_safety_model(models_dir / "flight_control.sysml")


@pytest.fixture
def flight_graph(flight_model):
    return build_connection_graph(flight_model)


@pytest.fixture
def redundancy_model(models_dir):
    return load_safety_model(models_dir / "simple_redundancy.sysml")


@pytest.fixture
def redundancy_graph(redundancy_model):
    return build_connection_graph(redundancy_model)


# --- Failure Modes ---

def test_extract_failure_modes(flight_graph):
    modes = extract_failure_modes(flight_graph)
    part_names_with_modes = {m["part_name"] for m in modes}
    assert "adc" in part_names_with_modes
    assert "fc" in part_names_with_modes
    assert "actuator" in part_names_with_modes


def test_failure_mode_names(flight_graph):
    modes = extract_failure_modes(flight_graph)
    adc_modes = [m for m in modes if m["part_name"] == "adc"]
    assert any(m["mode_name"] == "stale" for m in adc_modes)

    fc_modes = [m for m in modes if m["part_name"] == "fc"]
    assert any(m["mode_name"] == "degraded" for m in fc_modes)
    assert any(m["mode_name"] == "failed" for m in fc_modes)


# --- Redundancy ---

def test_detect_redundancy_triple_sensor(redundancy_graph):
    processor_node = find_node_by_name(redundancy_graph, "processor")
    result = detect_redundancy(redundancy_graph, processor_node)
    assert result.gate_type == GateType.AND
    assert result.redundancy_count == 3


def test_detect_no_redundancy_source(flight_graph):
    adc_node = find_node_by_name(flight_graph, "adc")
    result = detect_redundancy(flight_graph, adc_node)
    assert result.gate_type == GateType.SOURCE


def test_redundant_flight_controllers(flight_graph):
    actuator_node = find_node_by_name(flight_graph, "actuator")
    result = detect_redundancy(flight_graph, actuator_node)
    assert result.gate_type == GateType.AND
    assert result.redundancy_count == 2


# --- Propagation ---

def test_backward_paths_from_actuator(flight_graph):
    actuator_node = find_node_by_name(flight_graph, "actuator")
    paths = find_backward_paths(flight_graph, actuator_node)
    assert len(paths) >= 2
    for path in paths:
        path_names = [flight_graph.nodes[n]["name"] for n in path]
        assert path_names[-1] == "actuator"
        assert "adc" in path_names


# --- Flow Paths ---

def test_end_to_end_paths(flight_graph):
    paths = find_end_to_end_paths(flight_graph)
    assert len(paths) >= 2
    for path in paths:
        path_names = [flight_graph.nodes[n]["name"] for n in path]
        assert path_names[0] == "adc"
        assert path_names[-1] == "actuator"
