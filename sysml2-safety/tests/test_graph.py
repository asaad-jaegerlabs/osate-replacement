"""Tests for connection graph construction."""

import pytest

from sysml2_safety.model.loader import load_safety_model
from sysml2_safety.model.graph import build_connection_graph, find_node_by_name


@pytest.fixture
def flight_model(models_dir):
    return load_safety_model(models_dir / "flight_control.sysml")


@pytest.fixture
def flight_graph(flight_model):
    return build_connection_graph(flight_model)


def test_graph_has_parts_as_nodes(flight_graph):
    node_names = {data["name"] for _, data in flight_graph.nodes(data=True)}
    assert "adc" in node_names
    assert "fc" in node_names
    assert "backupFc" in node_names
    assert "actuator" in node_names


def test_graph_has_connections_as_edges(flight_graph):
    adc_node = find_node_by_name(flight_graph, "adc")
    successors = list(flight_graph.successors(adc_node))
    successor_names = {flight_graph.nodes[s]["name"] for s in successors}
    assert "fc" in successor_names
    assert "backupFc" in successor_names


def test_graph_edge_data_has_connection_name(flight_graph):
    adc_node = find_node_by_name(flight_graph, "adc")
    fc_node = find_node_by_name(flight_graph, "fc")
    edge_data = flight_graph.get_edge_data(adc_node, fc_node)
    assert edge_data is not None
    assert "connection_name" in edge_data


def test_graph_predecessors(flight_graph):
    actuator_node = find_node_by_name(flight_graph, "actuator")
    predecessors = list(flight_graph.predecessors(actuator_node))
    pred_names = {flight_graph.nodes[p]["name"] for p in predecessors}
    assert "fc" in pred_names
    assert "backupFc" in pred_names


def test_graph_node_has_failure_modes(flight_graph):
    fc_node = find_node_by_name(flight_graph, "fc")
    data = flight_graph.nodes[fc_node]
    assert "degraded" in data["failure_modes"]
    assert "failed" in data["failure_modes"]


def test_graph_node_has_attributes(flight_graph):
    adc_node = find_node_by_name(flight_graph, "adc")
    data = flight_graph.nodes[adc_node]
    assert data["attributes"]["processingDelay_ms"] == pytest.approx(5.0)
    assert data["attributes"]["power_watts"] == pytest.approx(15.0)


def test_graph_node_has_definition_name(flight_graph):
    fc_node = find_node_by_name(flight_graph, "fc")
    assert flight_graph.nodes[fc_node]["definition_name"] == "FlightController"
    backup_node = find_node_by_name(flight_graph, "backupFc")
    assert flight_graph.nodes[backup_node]["definition_name"] == "FlightController"


def test_graph_edge_count(flight_graph):
    assert flight_graph.number_of_edges() == 4
