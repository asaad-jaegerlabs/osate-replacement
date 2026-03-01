"""Tests for Fault Tree Analysis."""

import pytest

from sysml2_safety.model.loader import load_safety_model
from sysml2_safety.model.graph import build_connection_graph
from sysml2_safety.analysis.fta import run_fta


@pytest.fixture
def flight_model(models_dir):
    return load_safety_model(models_dir / "flight_control.sysml")


@pytest.fixture
def redundancy_model(models_dir):
    return load_safety_model(models_dir / "simple_redundancy.sysml")


def test_fta_generates_tree(flight_model):
    graph = build_connection_graph(flight_model)
    results = run_fta(flight_model, graph)
    assert len(results.fault_trees) >= 1


def test_fta_tree_structure(flight_model):
    graph = build_connection_graph(flight_model)
    results = run_fta(flight_model, graph)
    h1_tree = next(t for t in results.fault_trees if t.hazard_id == "H-1")
    assert h1_tree.root.name == "H-1"
    assert len(h1_tree.root.children) > 0


def test_fta_minimal_cut_sets(flight_model):
    graph = build_connection_graph(flight_model)
    results = run_fta(flight_model, graph)
    h1_tree = next(t for t in results.fault_trees if t.hazard_id == "H-1")
    cut_sets = h1_tree.minimal_cut_sets
    assert any(len(cs) == 1 for cs in cut_sets)
    spofs = h1_tree.single_points_of_failure
    assert any("adc" in spof.lower() for spof in spofs)


def test_fta_triple_redundancy(redundancy_model):
    graph = build_connection_graph(redundancy_model)
    results = run_fta(redundancy_model, graph)
    tree = results.fault_trees[0]
    min_order = min(len(cs) for cs in tree.minimal_cut_sets)
    assert min_order == 3
