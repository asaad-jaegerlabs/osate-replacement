"""Tests for resource budget analysis."""

import pytest

from sysml2_safety.model.loader import load_safety_model
from sysml2_safety.analysis.resource_budget import run_resource_budget


@pytest.fixture
def resource_model(models_dir):
    return load_safety_model(models_dir / "resource_budget.sysml")


@pytest.fixture
def flight_model(models_dir):
    return load_safety_model(models_dir / "flight_control.sysml")


def test_detects_overallocation(resource_model):
    results = run_resource_budget(resource_model)
    assert len(results.violations) >= 2


def test_computes_utilization(resource_model):
    results = run_resource_budget(resource_model)
    system = next(r for r in results.budgets if r.part_name == "system")
    power = next(b for b in system.resources if "power" in b.resource_name)
    assert power.utilization_pct == pytest.approx(105.0)
    assert power.overallocated is True


def test_flight_control_within_budget(flight_model):
    results = run_resource_budget(flight_model)
    system = next(r for r in results.budgets if r.part_name == "flightControlSystem")
    power = next(b for b in system.resources if "power" in b.resource_name)
    # 15 + 25 + 25 + 50 = 115, capacity = 200
    assert power.overallocated is False
