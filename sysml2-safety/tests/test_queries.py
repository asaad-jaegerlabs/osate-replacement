"""Tests for model query utilities."""

import pytest

from sysml2_safety.model.loader import load_safety_model
from sysml2_safety.model.queries import (
    find_hazards,
    find_failure_states,
    find_parts,
    find_connections,
    get_metadata,
    get_part_definition_name,
    get_part_attributes,
)


@pytest.fixture
def flight_model(models_dir):
    return load_safety_model(models_dir / "flight_control.sysml")


def test_find_parts(flight_model):
    parts = find_parts(flight_model)
    part_names = [p.name for p in parts]
    assert "adc" in part_names
    assert "fc" in part_names
    assert "backupFc" in part_names
    assert "actuator" in part_names


def test_find_connections(flight_model):
    connections = find_connections(flight_model)
    conn_names = [c.name for c in connections]
    assert "adcToFc" in conn_names
    assert "adcToBackup" in conn_names
    assert "fcToActuator" in conn_names
    assert "backupToActuator" in conn_names


def test_find_hazards(flight_model):
    hazards = find_hazards(flight_model)
    assert len(hazards) >= 2
    hazard_ids = [h.short_name for h in hazards]
    assert "H-1" in hazard_ids
    assert "H-2" in hazard_ids


def test_find_failure_states(flight_model):
    failure_states = find_failure_states(flight_model)
    state_names = [s.name for s in failure_states]
    assert "degraded" in state_names
    assert "failed" in state_names
    assert "stale" in state_names
    assert "jammed" in state_names


def test_get_hazard_metadata(flight_model):
    hazards = find_hazards(flight_model)
    h1 = next(h for h in hazards if h.short_name == "H-1")
    meta = get_metadata(h1, "hazard")
    assert meta["severity"] == "Catastrophic"
    assert meta["likelihood"] == "Extremely Improbable"
    assert meta["phase"] == "Flight"


def test_get_dal_metadata(flight_model):
    hazards = find_hazards(flight_model)
    h1 = next(h for h in hazards if h.short_name == "H-1")
    dal = get_metadata(h1, "dalAssignment")
    assert dal["level"] == "A"


def test_get_part_definition_name(flight_model):
    parts = find_parts(flight_model)
    adc = next(p for p in parts if p.name == "adc")
    assert get_part_definition_name(adc) == "AirDataComputer"

    fc = next(p for p in parts if p.name == "fc")
    assert get_part_definition_name(fc) == "FlightController"

    backup = next(p for p in parts if p.name == "backupFc")
    assert get_part_definition_name(backup) == "FlightController"


def test_get_part_attributes(flight_model):
    parts = find_parts(flight_model)
    adc = next(p for p in parts if p.name == "adc")
    attrs = get_part_attributes(adc)
    assert attrs["processingDelay_ms"] == pytest.approx(5.0)
    assert attrs["power_watts"] == pytest.approx(15.0)
    assert attrs["mass_kg"] == pytest.approx(2.3)
