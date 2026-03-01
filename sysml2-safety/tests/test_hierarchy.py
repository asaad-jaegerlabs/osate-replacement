"""Tests for part hierarchy traversal and resource rollup."""

import pytest

from sysml2_safety.model.loader import load_safety_model
from sysml2_safety.model.hierarchy import build_hierarchy, rollup_resources


@pytest.fixture
def resource_model(models_dir):
    return load_safety_model(models_dir / "resource_budget.sysml")


def test_build_hierarchy(resource_model):
    hierarchy = build_hierarchy(resource_model)
    system_node = next(n for n in hierarchy if hierarchy.nodes[n]["name"] == "system")
    children = list(hierarchy.successors(system_node))
    assert len(children) == 3


def test_rollup_resources(resource_model):
    hierarchy = build_hierarchy(resource_model)
    rollups = rollup_resources(hierarchy)
    system_entry = next(r for r in rollups if r["name"] == "system")
    # Power: 35+40+30=105, capacity=100
    power_key = next(k for k in system_entry if "power" in k and isinstance(system_entry[k], dict))
    assert system_entry[power_key]["allocated"] == pytest.approx(105.0)
    assert system_entry[power_key]["capacity"] == pytest.approx(100.0)
    assert system_entry[power_key]["overallocated"] is True
    # Mass: 3+4+4.5=11.5, capacity=10
    mass_key = next(k for k in system_entry if "mass" in k and isinstance(system_entry[k], dict))
    assert system_entry[mass_key]["allocated"] == pytest.approx(11.5)
    assert system_entry[mass_key]["overallocated"] is True
