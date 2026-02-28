# SysML v2 Safety Analysis CI/CD — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build the `sysml2-safety` Python package that performs FHA, FTA, FMEA, latency, and resource budget analyses on SysML v2 models, with GitHub Actions CI/CD integration.

**Architecture:** Monolithic Python package using SySide Automator to parse `.sysml` files, networkx for connection graph traversal, and click for CLI. Inference-first design — safety semantics inferred from model topology, minimal `@metadata` annotations required.

**Tech Stack:** Python 3.12, SySide Automator (`syside`), networkx, click, pytest, PyYAML, GitHub Actions

---

### Task 1: Package Scaffolding

**Files:**
- Create: `sysml2-safety/pyproject.toml`
- Create: `sysml2-safety/src/sysml2_safety/__init__.py`
- Create: `sysml2-safety/src/sysml2_safety/__main__.py`
- Create: `sysml2-safety/tests/__init__.py`
- Create: `sysml2-safety/tests/conftest.py`

**Step 1: Create directory structure**

```bash
mkdir -p sysml2-safety/src/sysml2_safety/model
mkdir -p sysml2-safety/src/sysml2_safety/analysis
mkdir -p sysml2-safety/src/sysml2_safety/inference
mkdir -p sysml2-safety/src/sysml2_safety/reports
mkdir -p sysml2-safety/src/sysml2_safety/standards
mkdir -p sysml2-safety/src/sysml2_safety/safety_library
mkdir -p sysml2-safety/tests/models
```

**Step 2: Write pyproject.toml**

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "sysml2-safety"
version = "0.1.0"
description = "Safety analysis for SysML v2 models (FHA, FTA, FMEA, latency, resource budgets)"
requires-python = ">=3.12"
dependencies = [
    "syside>=0.8.0",
    "networkx>=3.2",
    "click>=8.1",
    "pyyaml>=6.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-cov>=5.0",
]

[project.scripts]
sysml2-safety = "sysml2_safety.cli:main"

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
```

**Step 3: Write __init__.py**

```python
"""SysML v2 Safety Analysis — inference-first safety analysis for SysML v2 models."""

__version__ = "0.1.0"
```

**Step 4: Write __main__.py**

```python
"""Allow running as python -m sysml2_safety."""

from sysml2_safety.cli import main

main()
```

**Step 5: Write tests/conftest.py**

```python
"""Shared test fixtures for sysml2-safety."""

import pathlib

import pytest

MODELS_DIR = pathlib.Path(__file__).parent / "models"


@pytest.fixture
def models_dir():
    return MODELS_DIR
```

**Step 6: Add __init__.py files for all subpackages**

Empty `__init__.py` in: `model/`, `analysis/`, `inference/`, `reports/`, `standards/`

**Step 7: Verify install**

```bash
cd sysml2-safety
pip install -e ".[dev]"
python -c "import sysml2_safety; print(sysml2_safety.__version__)"
```

Expected: `0.1.0`

**Step 8: Commit**

```bash
git add sysml2-safety/
git commit -m "feat: scaffold sysml2-safety Python package"
```

---

### Task 2: Safety.sysml Library

**Files:**
- Create: `sysml2-safety/src/sysml2_safety/safety_library/Safety.sysml`

**Step 1: Write the Safety metadata library**

```sysml
package Safety {
    doc /* Lightweight safety metadata for inference-first analysis.
         * Users import this package and tag their models minimally.
         * The analysis engine infers everything else from model topology. */

    metadata def hazard {
        doc /* Attach to a requirement to identify it as a hazard. */
        attribute severity : ScalarValues::String;
        attribute likelihood : ScalarValues::String;
        attribute phase : ScalarValues::String;
    }

    metadata def failureState {
        doc /* Tag a state as a failure mode. No attributes needed —
             * the state name becomes the failure mode name. */
    }

    metadata def dalAssignment {
        doc /* Assign a Design Assurance Level (DO-178C/DO-254).
             * If omitted, DAL is auto-derived from hazard severity. */
        attribute level : ScalarValues::String;
    }

    metadata def safetyRelevant {
        doc /* Force-include a port or connection in safety analysis
             * even if inference would skip it. */
    }

    metadata def latencyBudget {
        doc /* Set a maximum end-to-end latency on a flow path endpoint. */
        attribute maxLatency_ms : ScalarValues::Real;
    }

    metadata def failureRate {
        doc /* Optional: attach a failure rate for quantitative FTA. */
        attribute rate_per_hour : ScalarValues::Real;
    }
}
```

**Step 2: Commit**

```bash
git add sysml2-safety/src/sysml2_safety/safety_library/Safety.sysml
git commit -m "feat: add Safety.sysml metadata library"
```

---

### Task 3: Test SysML v2 Models

**Files:**
- Create: `sysml2-safety/tests/models/flight_control.sysml`
- Create: `sysml2-safety/tests/models/simple_redundancy.sysml`
- Create: `sysml2-safety/tests/models/resource_budget.sysml`

**Step 1: Write flight_control.sysml** (primary test model — exercises all analyses)

```sysml
package FlightControlSystem {
    import Safety::*;

    port def SensorPort {
        out attribute airspeed : ScalarValues::Real;
    }

    port def CommandPort {
        in attribute pitchCmd : ScalarValues::Real;
    }

    port def ActuatorPort {
        out attribute deflection : ScalarValues::Real;
    }

    part def AirDataComputer {
        port dataOut : SensorPort;
        attribute processingDelay_ms : ScalarValues::Real = 5.0;
        attribute power_watts : ScalarValues::Real = 15.0;
        attribute mass_kg : ScalarValues::Real = 2.3;

        state def ADCModes {
            state operational;
            state stale {
                @failureState;
            }
        }
    }

    part def FlightController {
        port sensorIn : SensorPort;
        port cmdOut : CommandPort;
        attribute processingDelay_ms : ScalarValues::Real = 10.0;
        attribute power_watts : ScalarValues::Real = 25.0;
        attribute mass_kg : ScalarValues::Real = 1.8;
        attribute mips : ScalarValues::Real = 45.0;
        attribute mipsCapacity : ScalarValues::Real = 100.0;

        state def ControllerModes {
            state active;
            state degraded {
                @failureState;
            }
            state failed {
                @failureState;
            }
            transition active then degraded;
            transition degraded then failed;
        }
    }

    part def Actuator {
        port cmdIn : CommandPort;
        port position : ActuatorPort;
        attribute processingDelay_ms : ScalarValues::Real = 2.0;
        attribute power_watts : ScalarValues::Real = 50.0;
        attribute mass_kg : ScalarValues::Real = 5.0;

        state def ActuatorModes {
            state operational;
            state jammed {
                @failureState;
            }
        }
    }

    part flightControlSystem {
        attribute powerCapacity_watts : ScalarValues::Real = 200.0;
        attribute massCapacity_kg : ScalarValues::Real = 25.0;

        part adc : AirDataComputer;
        part fc : FlightController;
        part backupFc : FlightController;
        part actuator : Actuator;

        connection adcToFc connect adc.dataOut to fc.sensorIn;
        connection adcToBackup connect adc.dataOut to backupFc.sensorIn;
        connection fcToActuator connect fc.cmdOut to actuator.cmdIn;
        connection backupToActuator connect backupFc.cmdOut to actuator.cmdIn;

        requirement <'H-1'> lossOfControl {
            doc /* Loss of aircraft pitch control */
            @hazard {
                severity = "Catastrophic";
                likelihood = "Extremely Improbable";
                phase = "Flight";
            }
            @dalAssignment { level = "A"; }
            subject flightControlSystem;
        }

        requirement <'H-2'> erroneousAirspeed {
            doc /* Erroneous airspeed data provided to flight controller */
            @hazard {
                severity = "Hazardous";
                likelihood = "Remote";
                phase = "Flight";
            }
            subject adc;
        }

        @latencyBudget { maxLatency_ms = 25.0; }
    }
}
```

**Step 2: Write simple_redundancy.sysml** (minimal model for redundancy inference tests)

```sysml
package SimpleRedundancy {
    import Safety::*;

    port def DataPort {
        out attribute value : ScalarValues::Real;
    }

    part def Sensor {
        port dataOut : DataPort;
        state def SensorModes {
            state ok;
            state failed { @failureState; }
        }
    }

    part def Processor {
        port dataIn : DataPort;
        state def ProcessorModes {
            state ok;
            state failed { @failureState; }
        }
    }

    part redundantSystem {
        part sensorA : Sensor;
        part sensorB : Sensor;
        part sensorC : Sensor;
        part processor : Processor;

        connection aToProc connect sensorA.dataOut to processor.dataIn;
        connection bToProc connect sensorB.dataOut to processor.dataIn;
        connection cToProc connect sensorC.dataOut to processor.dataIn;

        requirement <'H-R1'> lossOfData {
            @hazard { severity = "Major"; likelihood = "Remote"; phase = "Operation"; }
            subject processor;
        }
    }
}
```

**Step 3: Write resource_budget.sysml** (tests overallocation detection)

```sysml
package ResourceBudget {
    import Safety::*;

    part def Subsystem {
        attribute power_watts : ScalarValues::Real;
        attribute mass_kg : ScalarValues::Real;
    }

    part system {
        attribute powerCapacity_watts : ScalarValues::Real = 100.0;
        attribute massCapacity_kg : ScalarValues::Real = 10.0;

        part navigation : Subsystem {
            attribute :>> power_watts = 35.0;
            attribute :>> mass_kg = 3.0;
        }
        part communication : Subsystem {
            attribute :>> power_watts = 40.0;
            attribute :>> mass_kg = 4.0;
        }
        part payload : Subsystem {
            attribute :>> power_watts = 30.0;
            attribute :>> mass_kg = 4.5;
        }
    }
}
```

**Step 4: Commit**

```bash
git add sysml2-safety/tests/models/
git commit -m "feat: add test SysML v2 models for safety analysis"
```

---

### Task 4: Model Loader

**Files:**
- Create: `sysml2-safety/src/sysml2_safety/model/loader.py`
- Create: `sysml2-safety/tests/test_loader.py`

**Step 1: Write the failing test**

```python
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
    # Safety library metadata defs should be resolvable
    elements = list(model.elements(syside.Element, include_subtypes=True))
    names = [e.name for e in elements if e.name]
    assert "Safety" in names or any("hazard" in (n or "") for n in names)


def test_load_nonexistent_file_raises():
    with pytest.raises((FileNotFoundError, Exception)):
        load_safety_model("nonexistent.sysml")
```

**Step 2: Run test to verify it fails**

```bash
cd sysml2-safety
pytest tests/test_loader.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'sysml2_safety.model.loader'`

**Step 3: Write implementation**

```python
"""Load SysML v2 models via SySide Automator with Safety library included."""

import pathlib

import syside

_SAFETY_LIBRARY = pathlib.Path(__file__).parent.parent / "safety_library" / "Safety.sysml"


def load_safety_model(
    *model_paths: str | pathlib.Path,
) -> syside.Model:
    """Load SysML v2 model files with the Safety metadata library auto-included.

    Args:
        model_paths: Paths to .sysml files or directories containing them.

    Returns:
        Parsed SySide Model object.

    Raises:
        FileNotFoundError: If a model path doesn't exist.
        RuntimeError: If the model has parse errors.
    """
    paths: list[pathlib.Path] = []

    for p in model_paths:
        p = pathlib.Path(p)
        if not p.exists():
            raise FileNotFoundError(f"Model path not found: {p}")
        if p.is_dir():
            paths.extend(p.glob("**/*.sysml"))
        else:
            paths.append(p)

    # Always include the Safety metadata library
    if _SAFETY_LIBRARY.exists() and _SAFETY_LIBRARY not in paths:
        paths.insert(0, _SAFETY_LIBRARY)

    model, diagnostics = syside.load_model(paths)

    if diagnostics.contains_errors():
        errors = [str(d) for d in diagnostics if d.severity == "error"]
        raise RuntimeError(f"Model has parse errors: {'; '.join(errors)}")

    return model
```

**Step 4: Run test to verify it passes**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_loader.py -v
```

Expected: PASS

**Step 5: Commit**

```bash
git add sysml2-safety/src/sysml2_safety/model/loader.py sysml2-safety/tests/test_loader.py
git commit -m "feat: add model loader with auto-included Safety library"
```

---

### Task 5: Model Queries

**Files:**
- Create: `sysml2-safety/src/sysml2_safety/model/queries.py`
- Create: `sysml2-safety/tests/test_queries.py`

**Step 1: Write the failing test**

```python
"""Tests for model query utilities."""

import pytest

from sysml2_safety.model.loader import load_safety_model
from sysml2_safety.model.queries import (
    find_hazards,
    find_failure_states,
    find_parts,
    find_connections,
    get_metadata,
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
```

**Step 2: Run test to verify it fails**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_queries.py -v
```

Expected: FAIL — module not found

**Step 3: Write implementation**

```python
"""Query utilities for extracting safety-relevant elements from SysML v2 models.

Uses SySide Automator API to find parts, connections, hazards, failure states,
and metadata annotations.
"""

from __future__ import annotations

from typing import Any

import syside


def find_parts(model: syside.Model) -> list:
    """Find all PartUsage elements in the model."""
    return list(model.elements(syside.PartUsage, include_subtypes=True))


def find_connections(model: syside.Model) -> list:
    """Find all ConnectionUsage elements in the model."""
    return list(model.elements(syside.ConnectionUsage, include_subtypes=True))


def find_requirements(model: syside.Model) -> list:
    """Find all RequirementUsage elements in the model."""
    return list(model.elements(syside.RequirementUsage, include_subtypes=True))


def find_state_usages(model: syside.Model) -> list:
    """Find all StateUsage elements in the model."""
    return list(model.elements(syside.StateUsage, include_subtypes=True))


def find_hazards(model: syside.Model) -> list:
    """Find all requirements annotated with @hazard metadata."""
    hazards = []
    for req in find_requirements(model):
        if has_metadata(req, "hazard"):
            hazards.append(req)
    return hazards


def find_failure_states(model: syside.Model) -> list:
    """Find all states annotated with @failureState metadata."""
    failure_states = []
    for state in find_state_usages(model):
        if has_metadata(state, "failureState"):
            failure_states.append(state)
    return failure_states


def has_metadata(element: syside.Element, metadata_name: str) -> bool:
    """Check if an element has a specific metadata annotation."""
    for annotation in element.owned_elements:
        if isinstance(annotation, syside.MetadataUsage):
            if annotation.metadata_definition and annotation.metadata_definition.name == metadata_name:
                return True
    return False


def get_metadata(element: syside.Element, metadata_name: str) -> dict[str, Any]:
    """Extract metadata attribute values from an element's annotation.

    Returns a dict of {attribute_name: value} for the named metadata.
    Returns empty dict if metadata not found.
    """
    for annotation in element.owned_elements:
        if isinstance(annotation, syside.MetadataUsage):
            if annotation.metadata_definition and annotation.metadata_definition.name == metadata_name:
                result = {}
                compiler = syside.Compiler()
                stdlib = syside.Environment.get_default().lib
                for feature in annotation.owned_elements:
                    if isinstance(feature, syside.Feature) and feature.name:
                        expr = feature.feature_value_expression
                        if expr:
                            value, _ = compiler.evaluate(
                                expr=expr, stdlib=stdlib
                            )
                            result[feature.name] = _extract_value(value)
                return result
    return {}


def _extract_value(value: Any) -> Any:
    """Convert a SySide Value to a plain Python value."""
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return value
    # Try string representation as fallback
    return str(value)


def get_owning_part(element: syside.Element) -> syside.Element | None:
    """Walk up the ownership chain to find the containing PartUsage."""
    current = element
    while current is not None:
        if isinstance(current, syside.PartUsage):
            return current
        current = getattr(current, "owner", None)
    return None
```

**Step 4: Run test to verify it passes**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_queries.py -v
```

Expected: PASS

**Step 5: Commit**

```bash
git add sysml2-safety/src/sysml2_safety/model/queries.py sysml2-safety/tests/test_queries.py
git commit -m "feat: add model query utilities for hazards, failure states, metadata"
```

---

### Task 6: Connection Graph Builder

**Files:**
- Create: `sysml2-safety/src/sysml2_safety/model/graph.py`
- Create: `sysml2-safety/tests/test_graph.py`

**Step 1: Write the failing test**

```python
"""Tests for connection graph construction."""

import pytest

from sysml2_safety.model.loader import load_safety_model
from sysml2_safety.model.graph import build_connection_graph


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
    # adc connects to both fc and backupFc
    adc_node = _find_node(flight_graph, "adc")
    successors = list(flight_graph.successors(adc_node))
    successor_names = {flight_graph.nodes[s]["name"] for s in successors}
    assert "fc" in successor_names
    assert "backupFc" in successor_names


def test_graph_edge_data_has_connection_name(flight_graph):
    adc_node = _find_node(flight_graph, "adc")
    fc_node = _find_node(flight_graph, "fc")
    edge_data = flight_graph.get_edge_data(adc_node, fc_node)
    assert edge_data is not None
    assert "connection_name" in edge_data


def test_graph_predecessors(flight_graph):
    actuator_node = _find_node(flight_graph, "actuator")
    predecessors = list(flight_graph.predecessors(actuator_node))
    pred_names = {flight_graph.nodes[p]["name"] for p in predecessors}
    assert "fc" in pred_names
    assert "backupFc" in pred_names


def _find_node(graph, name):
    for node, data in graph.nodes(data=True):
        if data.get("name") == name:
            return node
    raise ValueError(f"Node {name} not found")
```

**Step 2: Run test to verify it fails**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_graph.py -v
```

Expected: FAIL

**Step 3: Write implementation**

```python
"""Build a directed connection graph from SysML v2 model topology.

Nodes = PartUsages (with their attributes, states, metadata).
Edges = ConnectionUsages (with port type info).

This graph is the central data structure for all safety analyses.
"""

from __future__ import annotations

import networkx as nx
import syside

from sysml2_safety.model.queries import (
    find_parts,
    find_connections,
    find_failure_states,
    get_owning_part,
)


def build_connection_graph(model: syside.Model) -> nx.DiGraph:
    """Build a directed graph from model connections.

    Nodes are PartUsage elements. Edges follow connection direction
    (from source port owner to target port owner).
    """
    graph = nx.DiGraph()

    # Add all parts as nodes
    parts = find_parts(model)
    part_index: dict[str, Any] = {}  # element id -> node key

    for part in parts:
        node_key = id(part)
        attrs = _extract_part_attributes(part)
        failure_modes = _get_part_failure_modes(part, model)
        graph.add_node(
            node_key,
            name=part.name,
            element=part,
            attributes=attrs,
            failure_modes=failure_modes,
            definition_name=_get_definition_name(part),
        )
        part_index[id(part)] = node_key

    # Add connections as edges
    connections = find_connections(model)
    for conn in connections:
        source_part, target_part = _resolve_connection_ends(conn, parts)
        if source_part and target_part:
            source_key = part_index.get(id(source_part))
            target_key = part_index.get(id(target_part))
            if source_key is not None and target_key is not None:
                graph.add_edge(
                    source_key,
                    target_key,
                    connection_name=conn.name,
                    element=conn,
                )

    return graph


def _extract_part_attributes(part: syside.Element) -> dict[str, float]:
    """Extract numeric attributes from a part (for resource budget analysis)."""
    attrs = {}
    compiler = syside.Compiler()
    stdlib = syside.Environment.get_default().lib
    for child in part.owned_elements:
        if isinstance(child, syside.AttributeUsage) and child.name:
            expr = child.feature_value_expression
            if expr:
                try:
                    value, report = compiler.evaluate(expr=expr, stdlib=stdlib)
                    if isinstance(value, (int, float)):
                        attrs[child.name] = float(value)
                except Exception:
                    pass
    return attrs


def _get_part_failure_modes(part: syside.Element, model: syside.Model) -> list[str]:
    """Get failure mode names for states in this part tagged @failureState."""
    modes = []
    all_failure_states = find_failure_states(model)
    for state in all_failure_states:
        owning_part = get_owning_part(state)
        if owning_part is not None and id(owning_part) == id(part):
            modes.append(state.name)
    return modes


def _get_definition_name(part: syside.Element) -> str | None:
    """Get the PartDefinition name for redundancy detection."""
    if hasattr(part, "definition") and part.definition:
        defs = part.definition if isinstance(part.definition, list) else [part.definition]
        if defs:
            return defs[0].name
    return None


def _resolve_connection_ends(
    conn: syside.Element, parts: list
) -> tuple[syside.Element | None, syside.Element | None]:
    """Resolve a connection's source and target to their owning parts.

    Connections in SysML v2 connect ports. We walk up from each port
    to find the owning PartUsage.
    """
    ends = list(conn.owned_elements)
    # ConnectionUsage typically has two ends (related features)
    source_part = None
    target_part = None

    if hasattr(conn, "connection_end") and conn.connection_end:
        end_list = list(conn.connection_end)
        if len(end_list) >= 2:
            source_part = _find_owning_part_of_end(end_list[0], parts)
            target_part = _find_owning_part_of_end(end_list[1], parts)

    return source_part, target_part


def _find_owning_part_of_end(end: syside.Element, parts: list) -> syside.Element | None:
    """Find which part owns the port referenced by a connection end."""
    # Walk the reference chain to find the part
    current = end
    while current is not None:
        if isinstance(current, syside.PartUsage) and current in parts:
            return current
        current = getattr(current, "owner", None)
    return None


def find_node_by_name(graph: nx.DiGraph, name: str) -> int | None:
    """Find a node in the graph by its part name."""
    for node, data in graph.nodes(data=True):
        if data.get("name") == name:
            return node
    return None
```

**Step 4: Run test to verify it passes**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_graph.py -v
```

Expected: PASS

**Step 5: Commit**

```bash
git add sysml2-safety/src/sysml2_safety/model/graph.py sysml2-safety/tests/test_graph.py
git commit -m "feat: add connection graph builder from SysML v2 topology"
```

---

### Task 7: Part Hierarchy & Resource Rollup

**Files:**
- Create: `sysml2-safety/src/sysml2_safety/model/hierarchy.py`
- Extend: `sysml2-safety/tests/test_graph.py` (add hierarchy tests)

**Step 1: Write the failing test**

Add to `tests/test_graph.py` or create `tests/test_hierarchy.py`:

```python
"""Tests for part hierarchy traversal and resource rollup."""

import pytest

from sysml2_safety.model.loader import load_safety_model
from sysml2_safety.model.hierarchy import build_hierarchy, rollup_resources


@pytest.fixture
def resource_model(models_dir):
    return load_safety_model(models_dir / "resource_budget.sysml")


def test_build_hierarchy(resource_model):
    hierarchy = build_hierarchy(resource_model)
    # system should have 3 children
    system_node = next(n for n in hierarchy if hierarchy.nodes[n]["name"] == "system")
    children = list(hierarchy.successors(system_node))
    assert len(children) == 3


def test_rollup_resources(resource_model):
    hierarchy = build_hierarchy(resource_model)
    rollups = rollup_resources(hierarchy)
    # system power: 35 + 40 + 30 = 105, capacity = 100 → overallocated
    system_entry = next(r for r in rollups if r["name"] == "system")
    assert system_entry["power_watts"]["allocated"] == pytest.approx(105.0)
    assert system_entry["power_watts"]["capacity"] == pytest.approx(100.0)
    assert system_entry["power_watts"]["overallocated"] is True
    # system mass: 3 + 4 + 4.5 = 11.5, capacity = 10 → overallocated
    assert system_entry["mass_kg"]["allocated"] == pytest.approx(11.5)
    assert system_entry["mass_kg"]["overallocated"] is True
```

**Step 2: Run test to verify it fails**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_hierarchy.py -v
```

**Step 3: Write implementation**

```python
"""Part hierarchy traversal and resource budget rollup.

Walks the SysML v2 part containment tree and sums resource attributes
(power, mass, MIPS, RAM, bandwidth) bottom-up, comparing against
parent capacity attributes.
"""

from __future__ import annotations

import re

import networkx as nx
import syside

from sysml2_safety.model.queries import find_parts


# Convention: <resource>Capacity is the budget limit for <resource>
_CAPACITY_SUFFIX = "Capacity"
_RESOURCE_PATTERN = re.compile(r"^(.+?)(?:Capacity)?$")


def build_hierarchy(model: syside.Model) -> nx.DiGraph:
    """Build a containment tree from PartUsage ownership."""
    tree = nx.DiGraph()
    parts = find_parts(model)

    for part in parts:
        attrs = _extract_numeric_attrs(part)
        tree.add_node(id(part), name=part.name, element=part, attributes=attrs)

    for part in parts:
        for child in parts:
            if child is not part and _is_direct_child(child, part):
                tree.add_edge(id(part), id(child))

    return tree


def rollup_resources(hierarchy: nx.DiGraph) -> list[dict]:
    """Compute resource rollups for all parent parts.

    Returns a list of dicts, one per parent part, with resource
    allocation vs capacity.
    """
    results = []

    for node in hierarchy.nodes:
        children = list(hierarchy.successors(node))
        if not children:
            continue

        node_data = hierarchy.nodes[node]
        parent_attrs = node_data["attributes"]

        # Find capacity attributes on parent
        capacities = {
            k.removesuffix(_CAPACITY_SUFFIX): v
            for k, v in parent_attrs.items()
            if k.endswith(_CAPACITY_SUFFIX)
        }

        if not capacities:
            continue

        entry = {"name": node_data["name"], "element": node_data["element"]}

        for resource, capacity in capacities.items():
            # Sum this resource across children
            allocated = 0.0
            for child in children:
                child_attrs = hierarchy.nodes[child]["attributes"]
                child_val = child_attrs.get(resource, 0.0)
                allocated += child_val

            resource_key = f"{resource}"
            # Find the original attribute name with units
            for attr_name in parent_attrs:
                if attr_name.startswith(resource) and not attr_name.endswith(_CAPACITY_SUFFIX):
                    resource_key = attr_name
                    break
            else:
                # Use the capacity key to derive the resource attr name
                for cap_key in parent_attrs:
                    if cap_key == f"{resource}{_CAPACITY_SUFFIX}" or cap_key == f"{resource}Capacity_{_get_unit(cap_key)}":
                        resource_key = resource
                        break

            entry[resource_key] = {
                "allocated": allocated,
                "capacity": capacity,
                "utilization_pct": (allocated / capacity * 100) if capacity > 0 else 0,
                "overallocated": allocated > capacity,
            }

        results.append(entry)

    return results


def _extract_numeric_attrs(part: syside.Element) -> dict[str, float]:
    """Extract all numeric attribute values from a part."""
    attrs = {}
    compiler = syside.Compiler()
    stdlib = syside.Environment.get_default().lib
    for child in part.owned_elements:
        if isinstance(child, syside.AttributeUsage) and child.name:
            expr = child.feature_value_expression
            if expr:
                try:
                    value, _ = compiler.evaluate(expr=expr, stdlib=stdlib)
                    if isinstance(value, (int, float)):
                        attrs[child.name] = float(value)
                except Exception:
                    pass
    return attrs


def _is_direct_child(child: syside.Element, parent: syside.Element) -> bool:
    """Check if child is directly owned by parent."""
    return getattr(child, "owner", None) is parent


def _get_unit(attr_name: str) -> str:
    """Extract unit suffix from attribute name like 'power_watts'."""
    parts = attr_name.split("_")
    return parts[-1] if len(parts) > 1 else ""
```

**Step 4: Run test to verify it passes**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_hierarchy.py -v
```

**Step 5: Commit**

```bash
git add sysml2-safety/src/sysml2_safety/model/hierarchy.py sysml2-safety/tests/test_hierarchy.py
git commit -m "feat: add part hierarchy traversal and resource rollup"
```

---

### Task 8: Inference — Failure Modes

**Files:**
- Create: `sysml2-safety/src/sysml2_safety/inference/failure_modes.py`
- Create: `sysml2-safety/tests/test_inference.py`

**Step 1: Write the failing test**

```python
"""Tests for inference engine."""

import pytest

from sysml2_safety.model.loader import load_safety_model
from sysml2_safety.model.graph import build_connection_graph, find_node_by_name
from sysml2_safety.inference.failure_modes import extract_failure_modes


@pytest.fixture
def flight_model(models_dir):
    return load_safety_model(models_dir / "flight_control.sysml")


@pytest.fixture
def flight_graph(flight_model):
    return build_connection_graph(flight_model)


def test_extract_failure_modes(flight_graph):
    modes = extract_failure_modes(flight_graph)
    # Should find failure modes for adc, fc, backupFc, actuator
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
```

**Step 2: Run test to verify it fails**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_inference.py -v
```

**Step 3: Write implementation**

```python
"""Extract failure modes from the connection graph.

Failure modes come from states tagged @failureState. Parts without
state machines get an inferred binary failure mode (operational/failed).
"""

from __future__ import annotations

import networkx as nx


def extract_failure_modes(graph: nx.DiGraph) -> list[dict]:
    """Extract failure modes for all parts in the graph.

    Returns list of dicts with keys:
        part_name, part_node, mode_name, definition_name
    """
    modes = []

    for node, data in graph.nodes(data=True):
        part_name = data.get("name", "unknown")
        definition_name = data.get("definition_name")
        failure_modes = data.get("failure_modes", [])

        if failure_modes:
            for mode_name in failure_modes:
                modes.append({
                    "part_name": part_name,
                    "part_node": node,
                    "mode_name": mode_name,
                    "definition_name": definition_name,
                })
        else:
            # Infer binary failure model for parts without state machines
            modes.append({
                "part_name": part_name,
                "part_node": node,
                "mode_name": "failed",
                "definition_name": definition_name,
                "inferred": True,
            })

    return modes
```

**Step 4: Run test, verify pass, commit**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_inference.py -v
git add sysml2-safety/src/sysml2_safety/inference/failure_modes.py sysml2-safety/tests/test_inference.py
git commit -m "feat: add failure mode extraction from graph"
```

---

### Task 9: Inference — Redundancy Detection

**Files:**
- Create: `sysml2-safety/src/sysml2_safety/inference/redundancy.py`
- Extend: `sysml2-safety/tests/test_inference.py`

**Step 1: Write the failing test**

```python
# Add to tests/test_inference.py

from sysml2_safety.inference.redundancy import detect_redundancy, GateType


@pytest.fixture
def redundancy_model(models_dir):
    return load_safety_model(models_dir / "simple_redundancy.sysml")


@pytest.fixture
def redundancy_graph(redundancy_model):
    return build_connection_graph(redundancy_model)


def test_detect_redundancy_triple_sensor(redundancy_graph):
    """Three sensors feeding one processor = AND gate (all must fail)."""
    processor_node = find_node_by_name(redundancy_graph, "processor")
    result = detect_redundancy(redundancy_graph, processor_node)
    assert result.gate_type == GateType.AND
    assert result.redundancy_count == 3


def test_detect_no_redundancy_single_path(flight_graph):
    """ADC is single source = OR gate (single point of failure)."""
    fc_node = find_node_by_name(flight_graph, "fc")
    result = detect_redundancy(flight_graph, fc_node)
    # fc has only one predecessor (adc), so it's OR (single path)
    # But wait — fc itself is one of two FCs feeding actuator
    # The redundancy is at the actuator level, not fc level
    adc_node = find_node_by_name(flight_graph, "adc")
    result_adc = detect_redundancy(flight_graph, adc_node)
    # adc has no predecessors — it's a source
    assert result_adc.gate_type == GateType.SOURCE


def test_redundant_flight_controllers(flight_graph):
    """Two FCs feeding actuator from same definition = AND gate."""
    actuator_node = find_node_by_name(flight_graph, "actuator")
    result = detect_redundancy(flight_graph, actuator_node)
    assert result.gate_type == GateType.AND
    assert result.redundancy_count == 2
```

**Step 2: Run test to verify it fails**

**Step 3: Write implementation**

```python
"""Detect redundancy patterns in the connection graph.

Redundancy determines fault tree gate types:
- Multiple predecessors of same PartDefinition → AND gate (all must fail)
- Single predecessor → OR gate (any failure propagates)
- No predecessors → SOURCE (input boundary)
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import networkx as nx


class GateType(Enum):
    AND = "AND"      # Redundant paths — all must fail
    OR = "OR"        # Single path — any failure propagates
    SOURCE = "SOURCE"  # No predecessors — boundary input
    VOTING = "VOTING"  # N-of-M voting (future)


@dataclass
class RedundancyResult:
    gate_type: GateType
    redundancy_count: int
    predecessor_groups: dict[str, list[int]]  # definition_name → [node_keys]


def detect_redundancy(graph: nx.DiGraph, node: int) -> RedundancyResult:
    """Analyze the redundancy of inputs to a node.

    Groups predecessors by their PartDefinition. If multiple predecessors
    share the same definition, they're considered redundant (AND gate).
    """
    predecessors = list(graph.predecessors(node))

    if not predecessors:
        return RedundancyResult(
            gate_type=GateType.SOURCE,
            redundancy_count=0,
            predecessor_groups={},
        )

    # Group predecessors by their definition name
    groups: dict[str, list[int]] = {}
    for pred in predecessors:
        def_name = graph.nodes[pred].get("definition_name", f"_unknown_{pred}")
        groups.setdefault(def_name, []).append(pred)

    # Determine gate type
    max_group_size = max(len(g) for g in groups.values())

    if max_group_size > 1:
        gate_type = GateType.AND
    elif len(predecessors) > 1:
        # Multiple predecessors but different definitions — still AND
        # (diverse redundancy)
        gate_type = GateType.AND
    else:
        gate_type = GateType.OR

    return RedundancyResult(
        gate_type=gate_type,
        redundancy_count=len(predecessors),
        predecessor_groups=groups,
    )
```

**Step 4: Run test, verify pass, commit**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_inference.py -v
git add sysml2-safety/src/sysml2_safety/inference/redundancy.py sysml2-safety/tests/test_inference.py
git commit -m "feat: add redundancy detection with AND/OR gate inference"
```

---

### Task 10: Inference — Propagation Paths & Flow Paths

**Files:**
- Create: `sysml2-safety/src/sysml2_safety/inference/propagation.py`
- Create: `sysml2-safety/src/sysml2_safety/inference/flow_paths.py`

**Step 1: Write the failing test**

```python
# Add to tests/test_inference.py

from sysml2_safety.inference.propagation import find_backward_paths
from sysml2_safety.inference.flow_paths import find_end_to_end_paths


def test_backward_paths_from_actuator(flight_graph):
    """Backward from actuator should reach adc via both fc and backupFc."""
    actuator_node = find_node_by_name(flight_graph, "actuator")
    paths = find_backward_paths(flight_graph, actuator_node)
    # Should have paths through fc and backupFc back to adc
    assert len(paths) >= 2
    for path in paths:
        path_names = [flight_graph.nodes[n]["name"] for n in path]
        assert path_names[-1] == "actuator"
        assert "adc" in path_names


def test_end_to_end_paths(flight_graph):
    """Find sensor-to-actuator paths."""
    paths = find_end_to_end_paths(flight_graph)
    assert len(paths) >= 2  # Two paths: adc→fc→actuator, adc→backupFc→actuator
    for path in paths:
        path_names = [flight_graph.nodes[n]["name"] for n in path]
        assert path_names[0] == "adc"  # source
        assert path_names[-1] == "actuator"  # sink
```

**Step 2: Run test to verify it fails**

**Step 3: Write propagation.py**

```python
"""Infer error propagation paths by traversing the connection graph.

Backward traversal: from a target node, find all paths back to source nodes.
Used by FTA to build fault trees.
"""

from __future__ import annotations

import networkx as nx


def find_backward_paths(
    graph: nx.DiGraph, target_node: int, max_depth: int = 10
) -> list[list[int]]:
    """Find all paths from source nodes to the target by backward traversal.

    Returns list of paths, each path is a list of node keys from source to target.
    """
    paths = []
    _backward_dfs(graph, target_node, [target_node], paths, max_depth)
    return [list(reversed(p)) for p in paths]


def _backward_dfs(
    graph: nx.DiGraph,
    current: int,
    current_path: list[int],
    all_paths: list[list[int]],
    max_depth: int,
) -> None:
    predecessors = list(graph.predecessors(current))

    if not predecessors or len(current_path) > max_depth:
        # Reached a source node or depth limit
        if len(current_path) > 1:
            all_paths.append(list(current_path))
        return

    for pred in predecessors:
        if pred not in current_path:  # Avoid cycles
            current_path.append(pred)
            _backward_dfs(graph, pred, current_path, all_paths, max_depth)
            current_path.pop()


def find_forward_paths(
    graph: nx.DiGraph, source_node: int, max_depth: int = 10
) -> list[list[int]]:
    """Find all paths from a source node to sink nodes by forward traversal.

    Used by FMEA for fault impact analysis.
    """
    paths = []
    _forward_dfs(graph, source_node, [source_node], paths, max_depth)
    return paths


def _forward_dfs(
    graph: nx.DiGraph,
    current: int,
    current_path: list[int],
    all_paths: list[list[int]],
    max_depth: int,
) -> None:
    successors = list(graph.successors(current))

    if not successors or len(current_path) > max_depth:
        if len(current_path) > 1:
            all_paths.append(list(current_path))
        return

    for succ in successors:
        if succ not in current_path:
            current_path.append(succ)
            _forward_dfs(graph, succ, current_path, all_paths, max_depth)
            current_path.pop()
```

**Step 4: Write flow_paths.py**

```python
"""Extract end-to-end flow paths for latency analysis.

Source nodes: parts with no predecessors (sensor inputs).
Sink nodes: parts with no successors (actuator outputs).
"""

from __future__ import annotations

import networkx as nx


def find_end_to_end_paths(graph: nx.DiGraph) -> list[list[int]]:
    """Find all paths from source nodes to sink nodes."""
    sources = [n for n in graph.nodes if graph.in_degree(n) == 0]
    sinks = [n for n in graph.nodes if graph.out_degree(n) == 0]

    paths = []
    for source in sources:
        for sink in sinks:
            for path in nx.all_simple_paths(graph, source, sink):
                paths.append(path)

    return paths


def compute_path_latency(graph: nx.DiGraph, path: list[int]) -> float:
    """Sum processing delays along a path.

    Looks for 'processingDelay_ms' in each node's attributes and
    'transferDelay_ms' on edges.
    """
    total = 0.0
    for node in path:
        attrs = graph.nodes[node].get("attributes", {})
        total += attrs.get("processingDelay_ms", 0.0)

    for i in range(len(path) - 1):
        edge_data = graph.get_edge_data(path[i], path[i + 1])
        if edge_data:
            total += edge_data.get("transferDelay_ms", 0.0)

    return total
```

**Step 5: Run test, verify pass, commit**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_inference.py -v
git add sysml2-safety/src/sysml2_safety/inference/
git commit -m "feat: add propagation path and flow path inference"
```

---

### Task 11: Standards Module

**Files:**
- Create: `sysml2-safety/src/sysml2_safety/standards/severity.py`
- Create: `sysml2-safety/src/sysml2_safety/standards/dal.py`
- Create: `sysml2-safety/src/sysml2_safety/standards/risk_matrix.py`
- Create: `sysml2-safety/tests/test_standards.py`

**Step 1: Write the failing test**

```python
"""Tests for standards classification modules."""

from sysml2_safety.standards.severity import Severity, parse_severity
from sysml2_safety.standards.dal import derive_dal, DAL
from sysml2_safety.standards.risk_matrix import assess_risk, RiskLevel


def test_parse_severity():
    assert parse_severity("Catastrophic") == Severity.CATASTROPHIC
    assert parse_severity("Hazardous") == Severity.HAZARDOUS
    assert parse_severity("Major") == Severity.MAJOR
    assert parse_severity("Minor") == Severity.MINOR
    assert parse_severity("No Safety Effect") == Severity.NO_SAFETY_EFFECT


def test_derive_dal():
    assert derive_dal(Severity.CATASTROPHIC) == DAL.A
    assert derive_dal(Severity.HAZARDOUS) == DAL.B
    assert derive_dal(Severity.MAJOR) == DAL.C
    assert derive_dal(Severity.MINOR) == DAL.D
    assert derive_dal(Severity.NO_SAFETY_EFFECT) == DAL.E


def test_risk_matrix():
    result = assess_risk("Catastrophic", "Extremely Improbable")
    assert result.level == RiskLevel.ACCEPTABLE
    assert result.risk_index is not None

    result = assess_risk("Catastrophic", "Frequent")
    assert result.level == RiskLevel.UNACCEPTABLE
```

**Step 2: Run test to verify it fails**

**Step 3: Write severity.py**

```python
"""Severity classification per MIL-STD-882E and ARP4761."""

from __future__ import annotations

from enum import IntEnum


class Severity(IntEnum):
    CATASTROPHIC = 1
    HAZARDOUS = 2       # ARP4761: "Hazardous/Severe-Major"
    MAJOR = 3
    MINOR = 4
    NO_SAFETY_EFFECT = 5

    @property
    def mil_std_882e_code(self) -> str:
        return {1: "I", 2: "II", 3: "III", 4: "IV"}[self.value] if self.value < 5 else "—"

    @property
    def arp4761_label(self) -> str:
        return {
            1: "Catastrophic",
            2: "Hazardous/Severe-Major",
            3: "Major",
            4: "Minor",
            5: "No Safety Effect",
        }[self.value]


_SEVERITY_ALIASES: dict[str, Severity] = {
    "catastrophic": Severity.CATASTROPHIC,
    "hazardous": Severity.HAZARDOUS,
    "hazardous/severe-major": Severity.HAZARDOUS,
    "severe-major": Severity.HAZARDOUS,
    "major": Severity.MAJOR,
    "minor": Severity.MINOR,
    "no safety effect": Severity.NO_SAFETY_EFFECT,
    "no effect": Severity.NO_SAFETY_EFFECT,
    "none": Severity.NO_SAFETY_EFFECT,
}


def parse_severity(text: str) -> Severity:
    key = text.strip().lower()
    if key in _SEVERITY_ALIASES:
        return _SEVERITY_ALIASES[key]
    raise ValueError(f"Unknown severity: {text!r}")
```

**Step 4: Write dal.py**

```python
"""Design Assurance Level (DAL) per DO-178C/DO-254."""

from __future__ import annotations

from enum import IntEnum

from sysml2_safety.standards.severity import Severity


class DAL(IntEnum):
    A = 1  # Catastrophic
    B = 2  # Hazardous
    C = 3  # Major
    D = 4  # Minor
    E = 5  # No Safety Effect


_SEVERITY_TO_DAL = {
    Severity.CATASTROPHIC: DAL.A,
    Severity.HAZARDOUS: DAL.B,
    Severity.MAJOR: DAL.C,
    Severity.MINOR: DAL.D,
    Severity.NO_SAFETY_EFFECT: DAL.E,
}


def derive_dal(severity: Severity) -> DAL:
    """Derive DAL from severity per ARP4761 → DO-178C mapping."""
    return _SEVERITY_TO_DAL[severity]


def parse_dal(text: str) -> DAL:
    return DAL[text.strip().upper()]
```

**Step 5: Write risk_matrix.py**

```python
"""MIL-STD-882E risk assessment matrix."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from sysml2_safety.standards.severity import parse_severity, Severity


class RiskLevel(Enum):
    UNACCEPTABLE = "Unacceptable"
    UNDESIRABLE = "Undesirable"
    ACCEPTABLE_WITH_REVIEW = "Acceptable with Review"
    ACCEPTABLE = "Acceptable"


class Likelihood(Enum):
    FREQUENT = "A"
    PROBABLE = "B"
    OCCASIONAL = "C"
    REMOTE = "D"
    IMPROBABLE = "E"
    EXTREMELY_IMPROBABLE = "F"  # ARP4761 extension


_LIKELIHOOD_ALIASES: dict[str, Likelihood] = {
    "frequent": Likelihood.FREQUENT,
    "probable": Likelihood.PROBABLE,
    "occasional": Likelihood.OCCASIONAL,
    "remote": Likelihood.REMOTE,
    "improbable": Likelihood.IMPROBABLE,
    "extremely improbable": Likelihood.EXTREMELY_IMPROBABLE,
    "extremely_improbable": Likelihood.EXTREMELY_IMPROBABLE,
}


# MIL-STD-882E Table A-II Risk Assessment Matrix
# Rows: Severity (I-IV), Columns: Likelihood (A-F)
_RISK_MATRIX: dict[tuple[int, str], RiskLevel] = {
    # Severity I (Catastrophic)
    (1, "A"): RiskLevel.UNACCEPTABLE,
    (1, "B"): RiskLevel.UNACCEPTABLE,
    (1, "C"): RiskLevel.UNACCEPTABLE,
    (1, "D"): RiskLevel.UNDESIRABLE,
    (1, "E"): RiskLevel.ACCEPTABLE_WITH_REVIEW,
    (1, "F"): RiskLevel.ACCEPTABLE,
    # Severity II (Hazardous/Critical)
    (2, "A"): RiskLevel.UNACCEPTABLE,
    (2, "B"): RiskLevel.UNACCEPTABLE,
    (2, "C"): RiskLevel.UNDESIRABLE,
    (2, "D"): RiskLevel.UNDESIRABLE,
    (2, "E"): RiskLevel.ACCEPTABLE_WITH_REVIEW,
    (2, "F"): RiskLevel.ACCEPTABLE,
    # Severity III (Major/Marginal)
    (3, "A"): RiskLevel.UNACCEPTABLE,
    (3, "B"): RiskLevel.UNDESIRABLE,
    (3, "C"): RiskLevel.UNDESIRABLE,
    (3, "D"): RiskLevel.ACCEPTABLE_WITH_REVIEW,
    (3, "E"): RiskLevel.ACCEPTABLE,
    (3, "F"): RiskLevel.ACCEPTABLE,
    # Severity IV (Minor/Negligible)
    (4, "A"): RiskLevel.UNDESIRABLE,
    (4, "B"): RiskLevel.ACCEPTABLE_WITH_REVIEW,
    (4, "C"): RiskLevel.ACCEPTABLE_WITH_REVIEW,
    (4, "D"): RiskLevel.ACCEPTABLE,
    (4, "E"): RiskLevel.ACCEPTABLE,
    (4, "F"): RiskLevel.ACCEPTABLE,
}


@dataclass
class RiskAssessment:
    severity: Severity
    likelihood: Likelihood
    level: RiskLevel
    risk_index: str  # e.g. "1A", "2D"


def assess_risk(severity_text: str, likelihood_text: str) -> RiskAssessment:
    severity = parse_severity(severity_text)
    likelihood = _parse_likelihood(likelihood_text)

    sev_code = severity.value if severity.value <= 4 else 4
    risk_level = _RISK_MATRIX.get(
        (sev_code, likelihood.value),
        RiskLevel.ACCEPTABLE,
    )
    risk_index = f"{sev_code}{likelihood.value}"

    return RiskAssessment(
        severity=severity,
        likelihood=likelihood,
        level=risk_level,
        risk_index=risk_index,
    )


def _parse_likelihood(text: str) -> Likelihood:
    key = text.strip().lower()
    if key in _LIKELIHOOD_ALIASES:
        return _LIKELIHOOD_ALIASES[key]
    raise ValueError(f"Unknown likelihood: {text!r}")
```

**Step 6: Run test, verify pass, commit**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_standards.py -v
git add sysml2-safety/src/sysml2_safety/standards/ sysml2-safety/tests/test_standards.py
git commit -m "feat: add MIL-STD-882E severity, DAL, and risk matrix"
```

---

### Task 12: FHA Analysis

**Files:**
- Create: `sysml2-safety/src/sysml2_safety/analysis/fha.py`
- Create: `sysml2-safety/tests/test_fha.py`

**Step 1: Write the failing test**

```python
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
    assert h1.risk_level.name == "ACCEPTABLE"  # Catastrophic + Extremely Improbable


def test_fha_auto_derives_dal(flight_model):
    graph = build_connection_graph(flight_model)
    results = run_fha(flight_model, graph)
    h2 = next(h for h in results.hazards if h.hazard_id == "H-2")
    # H-2 has no explicit DAL → should be auto-derived from Hazardous → B
    assert h2.dal == "B"
```

**Step 2: Run test to verify it fails**

**Step 3: Write implementation**

```python
"""Functional Hazard Assessment (FHA).

Collects @hazard requirements, classifies per MIL-STD-882E risk matrix,
auto-derives DAL from severity when not explicit, and checks mitigation
status via redundancy in the connection graph.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import networkx as nx
import syside

from sysml2_safety.model.queries import find_hazards, get_metadata, find_node_by_element
from sysml2_safety.model.graph import find_node_by_name
from sysml2_safety.inference.redundancy import detect_redundancy, GateType
from sysml2_safety.standards.severity import parse_severity
from sysml2_safety.standards.dal import derive_dal
from sysml2_safety.standards.risk_matrix import assess_risk, RiskLevel


@dataclass
class HazardEntry:
    hazard_id: str
    description: str
    severity: str
    likelihood: str
    phase: str
    risk_level: RiskLevel
    risk_index: str
    dal: str
    dal_auto_derived: bool
    subject_name: str
    mitigated: bool
    mitigation_notes: str


@dataclass
class FHAResult:
    hazards: list[HazardEntry] = field(default_factory=list)


def run_fha(model: syside.Model, graph: nx.DiGraph) -> FHAResult:
    """Run Functional Hazard Assessment on the model."""
    result = FHAResult()
    hazard_elements = find_hazards(model)

    for hazard_el in hazard_elements:
        meta = get_metadata(hazard_el, "hazard")
        dal_meta = get_metadata(hazard_el, "dalAssignment")

        severity_text = meta.get("severity", "Minor")
        likelihood_text = meta.get("likelihood", "Remote")
        phase = meta.get("phase", "")

        risk = assess_risk(severity_text, likelihood_text)

        # DAL: explicit or auto-derived
        if dal_meta and "level" in dal_meta:
            dal = dal_meta["level"]
            dal_auto = False
        else:
            severity_enum = parse_severity(severity_text)
            dal = derive_dal(severity_enum).name
            dal_auto = True

        # Check mitigation via redundancy
        subject_name = _get_subject_name(hazard_el)
        mitigated, mitigation_notes = _check_mitigation(graph, subject_name)

        hazard_id = hazard_el.short_name or hazard_el.name or "unknown"
        description = _get_doc(hazard_el)

        result.hazards.append(HazardEntry(
            hazard_id=hazard_id,
            description=description,
            severity=severity_text,
            likelihood=likelihood_text,
            phase=phase,
            risk_level=risk.level,
            risk_index=risk.risk_index,
            dal=dal,
            dal_auto_derived=dal_auto,
            subject_name=subject_name,
            mitigated=mitigated,
            mitigation_notes=mitigation_notes,
        ))

    return result


def _get_subject_name(hazard_el: syside.Element) -> str:
    """Get the name of the hazard's subject."""
    if hasattr(hazard_el, "subject") and hazard_el.subject:
        subj = hazard_el.subject
        if hasattr(subj, "name") and subj.name:
            return subj.name
    return "unknown"


def _get_doc(element: syside.Element) -> str:
    """Extract documentation string from element."""
    if hasattr(element, "documentation") and element.documentation:
        docs = element.documentation
        if isinstance(docs, list) and docs:
            return str(docs[0])
        return str(docs)
    return ""


def _check_mitigation(graph: nx.DiGraph, subject_name: str) -> tuple[bool, str]:
    """Check if the hazard subject has redundancy mitigation."""
    node = find_node_by_name(graph, subject_name)
    if node is None:
        return False, "Subject not found in connection graph"

    # Check if this node's inputs are redundant
    redundancy = detect_redundancy(graph, node)
    if redundancy.gate_type == GateType.AND:
        return True, f"Redundant inputs ({redundancy.redundancy_count}x)"

    # Check if this node has redundant successors (i.e., it IS redundant)
    for succ in graph.successors(node):
        succ_redundancy = detect_redundancy(graph, succ)
        if succ_redundancy.gate_type == GateType.AND:
            return True, f"Part of redundant group feeding {graph.nodes[succ]['name']}"

    return False, "No redundancy detected"
```

Note: You may need to add a `find_node_by_element` helper to `queries.py` or adapt the subject resolution. The SySide API for `subject` on requirements may differ — adjust during implementation.

**Step 4: Run test, verify pass, commit**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_fha.py -v
git add sysml2-safety/src/sysml2_safety/analysis/fha.py sysml2-safety/tests/test_fha.py
git commit -m "feat: add FHA analysis with risk matrix and DAL derivation"
```

---

### Task 13: FTA Analysis

**Files:**
- Create: `sysml2-safety/src/sysml2_safety/analysis/fta.py`
- Create: `sysml2-safety/tests/test_fta.py`

**Step 1: Write the failing test**

```python
"""Tests for Fault Tree Analysis."""

import pytest

from sysml2_safety.model.loader import load_safety_model
from sysml2_safety.model.graph import build_connection_graph
from sysml2_safety.analysis.fta import run_fta, FaultTreeNode, GateType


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
    # Top event should be the hazard
    assert h1_tree.root.name == "H-1"
    # Should have children (gate nodes or basic events)
    assert len(h1_tree.root.children) > 0


def test_fta_minimal_cut_sets(flight_model):
    graph = build_connection_graph(flight_model)
    results = run_fta(flight_model, graph)
    h1_tree = next(t for t in results.fault_trees if t.hazard_id == "H-1")
    # With dual FCs, single FC failure should NOT be a cut set
    # ADC failure IS a single point of failure (feeds both FCs)
    cut_sets = h1_tree.minimal_cut_sets
    assert any(len(cs) == 1 for cs in cut_sets)  # ADC single point
    spofs = h1_tree.single_points_of_failure
    assert any("adc" in spof.lower() for spof in spofs)


def test_fta_triple_redundancy(redundancy_model):
    graph = build_connection_graph(redundancy_model)
    results = run_fta(redundancy_model, graph)
    tree = results.fault_trees[0]
    # With triple sensors, minimum cut set order should be 3
    min_order = min(len(cs) for cs in tree.minimal_cut_sets)
    assert min_order == 3
```

**Step 2: Run test to verify it fails**

**Step 3: Write implementation**

```python
"""Fault Tree Analysis (FTA).

Builds fault trees by backward traversal from hazard subjects through
the connection graph. Gate types are inferred from redundancy.
Computes minimal cut sets via MOCUS algorithm.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations

import networkx as nx
import syside

from sysml2_safety.model.queries import find_hazards, get_metadata
from sysml2_safety.model.graph import find_node_by_name
from sysml2_safety.inference.redundancy import detect_redundancy, GateType


@dataclass
class FaultTreeNode:
    name: str
    node_type: str  # "gate" or "basic_event"
    gate_type: GateType | None = None
    children: list[FaultTreeNode] = field(default_factory=list)
    part_name: str | None = None
    failure_mode: str | None = None


@dataclass
class FaultTree:
    hazard_id: str
    hazard_description: str
    root: FaultTreeNode
    minimal_cut_sets: list[list[str]] = field(default_factory=list)
    single_points_of_failure: list[str] = field(default_factory=list)


@dataclass
class FTAResult:
    fault_trees: list[FaultTree] = field(default_factory=list)


def run_fta(model: syside.Model, graph: nx.DiGraph) -> FTAResult:
    """Run Fault Tree Analysis for all hazards in the model."""
    result = FTAResult()
    hazard_elements = find_hazards(model)

    for hazard_el in hazard_elements:
        hazard_id = hazard_el.short_name or hazard_el.name or "unknown"
        description = str(getattr(hazard_el, "documentation", "") or "")

        subject_name = _get_subject_name(hazard_el)
        subject_node = find_node_by_name(graph, subject_name)

        if subject_node is None:
            continue

        root = FaultTreeNode(
            name=hazard_id,
            node_type="gate",
            gate_type=GateType.OR,  # Top event: any contributing failure
        )

        _build_tree(graph, subject_node, root, visited=set())

        tree = FaultTree(
            hazard_id=hazard_id,
            hazard_description=description,
            root=root,
        )

        # Compute minimal cut sets
        basic_events = _collect_basic_events(root)
        tree.minimal_cut_sets = _compute_minimal_cut_sets(root)
        tree.single_points_of_failure = [
            cs[0] for cs in tree.minimal_cut_sets if len(cs) == 1
        ]

        result.fault_trees.append(tree)

    return result


def _build_tree(
    graph: nx.DiGraph,
    node: int,
    parent: FaultTreeNode,
    visited: set[int],
) -> None:
    """Recursively build fault tree by backward traversal."""
    if node in visited:
        return
    visited.add(node)

    node_data = graph.nodes[node]
    part_name = node_data.get("name", "unknown")
    failure_modes = node_data.get("failure_modes", [])

    # Add basic events for this node's failure modes
    for mode in failure_modes:
        event = FaultTreeNode(
            name=f"{part_name}.{mode}",
            node_type="basic_event",
            part_name=part_name,
            failure_mode=mode,
        )
        parent.children.append(event)

    # If no explicit failure modes, add inferred binary failure
    if not failure_modes:
        event = FaultTreeNode(
            name=f"{part_name}.failed",
            node_type="basic_event",
            part_name=part_name,
            failure_mode="failed",
        )
        parent.children.append(event)

    # Recurse into predecessors
    predecessors = list(graph.predecessors(node))
    if predecessors:
        redundancy = detect_redundancy(graph, node)

        gate = FaultTreeNode(
            name=f"input_to_{part_name}",
            node_type="gate",
            gate_type=redundancy.gate_type,
        )
        parent.children.append(gate)

        for pred in predecessors:
            _build_tree(graph, pred, gate, visited)


def _collect_basic_events(node: FaultTreeNode) -> list[str]:
    """Collect all basic event names from the tree."""
    events = []
    if node.node_type == "basic_event":
        events.append(node.name)
    for child in node.children:
        events.extend(_collect_basic_events(child))
    return events


def _compute_minimal_cut_sets(root: FaultTreeNode) -> list[list[str]]:
    """Compute minimal cut sets using a simplified MOCUS approach."""
    raw_sets = _expand_gate(root)
    # Minimize: remove supersets
    minimal = []
    sorted_sets = sorted(raw_sets, key=len)
    for cs in sorted_sets:
        cs_set = set(cs)
        if not any(existing.issubset(cs_set) for existing in [set(m) for m in minimal]):
            minimal.append(sorted(cs))
    return minimal


def _expand_gate(node: FaultTreeNode) -> list[list[str]]:
    """Expand a fault tree node into cut sets."""
    if node.node_type == "basic_event":
        return [[node.name]]

    child_sets = [_expand_gate(child) for child in node.children]
    if not child_sets:
        return []

    if node.gate_type == GateType.OR or node.gate_type == GateType.SOURCE:
        # OR gate: union of all child cut sets
        result = []
        for cs in child_sets:
            result.extend(cs)
        return result
    elif node.gate_type == GateType.AND:
        # AND gate: cross-product of child cut sets
        result = child_sets[0]
        for next_sets in child_sets[1:]:
            new_result = []
            for existing in result:
                for new in next_sets:
                    new_result.append(sorted(set(existing + new)))
            result = new_result
        return result
    else:
        # Default to OR
        result = []
        for cs in child_sets:
            result.extend(cs)
        return result


def _get_subject_name(hazard_el: syside.Element) -> str:
    if hasattr(hazard_el, "subject") and hazard_el.subject:
        subj = hazard_el.subject
        if hasattr(subj, "name") and subj.name:
            return subj.name
    return "unknown"
```

**Step 4: Run test, verify pass, commit**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_fta.py -v
git add sysml2-safety/src/sysml2_safety/analysis/fta.py sysml2-safety/tests/test_fta.py
git commit -m "feat: add FTA with backward traversal and minimal cut sets"
```

---

### Task 14: FMEA Analysis

**Files:**
- Create: `sysml2-safety/src/sysml2_safety/analysis/fmea.py`
- Create: `sysml2-safety/tests/test_fmea.py`

**Step 1: Write the failing test**

```python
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
    # Should have entries for adc.stale, fc.degraded, fc.failed, etc.
    part_modes = {(e.part_name, e.failure_mode) for e in results.entries}
    assert ("adc", "stale") in part_modes
    assert ("actuator", "jammed") in part_modes


def test_fmea_traces_effects(flight_model):
    graph = build_connection_graph(flight_model)
    results = run_fmea(flight_model, graph)
    # ADC stale should propagate to fc and actuator
    adc_entry = next(e for e in results.entries if e.part_name == "adc" and e.failure_mode == "stale")
    assert len(adc_entry.effects_chain) > 0
    affected_parts = [effect["part_name"] for effect in adc_entry.effects_chain]
    assert "fc" in affected_parts or "actuator" in affected_parts
```

**Step 2: Run test to verify it fails**

**Step 3: Write implementation**

```python
"""Failure Mode and Effects Analysis (FMEA).

Forward-propagates each failure mode through the connection graph
to determine local, next-level, and system-level effects.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import networkx as nx
import syside

from sysml2_safety.inference.failure_modes import extract_failure_modes
from sysml2_safety.inference.propagation import find_forward_paths
from sysml2_safety.model.queries import find_hazards, get_metadata
from sysml2_safety.model.graph import find_node_by_name


@dataclass
class FMEAEntry:
    part_name: str
    failure_mode: str
    local_effect: str
    effects_chain: list[dict]
    system_effect: str
    severity: str
    matched_hazard_id: str | None


@dataclass
class FMEAResult:
    entries: list[FMEAEntry] = field(default_factory=list)


def run_fmea(model: syside.Model, graph: nx.DiGraph) -> FMEAResult:
    """Run FMEA by forward-propagating each failure mode."""
    result = FMEAResult()
    failure_modes = extract_failure_modes(graph)
    hazards = _build_hazard_map(model, graph)

    for fm in failure_modes:
        part_node = fm["part_node"]
        part_name = fm["part_name"]
        mode_name = fm["mode_name"]

        # Forward propagate
        paths = find_forward_paths(graph, part_node)
        effects_chain = []

        for path in paths:
            for node in path[1:]:  # skip the source itself
                node_data = graph.nodes[node]
                effects_chain.append({
                    "part_name": node_data["name"],
                    "effect": f"Receives propagated {mode_name} from {part_name}",
                })

        # Determine system-level effect
        system_effect = "Unknown"
        severity = "Minor"
        matched_hazard = None

        # Check if any endpoint matches a hazard subject
        endpoint_names = set()
        for path in paths:
            if path:
                endpoint_data = graph.nodes[path[-1]]
                endpoint_names.add(endpoint_data["name"])

        for hz_name, hz_info in hazards.items():
            if hz_info["subject"] in endpoint_names or hz_info["subject"] == part_name:
                system_effect = hz_info.get("description", f"Contributes to {hz_name}")
                severity = hz_info.get("severity", "Minor")
                matched_hazard = hz_name
                break

        local_effect = f"{part_name} enters {mode_name} state"

        result.entries.append(FMEAEntry(
            part_name=part_name,
            failure_mode=mode_name,
            local_effect=local_effect,
            effects_chain=effects_chain,
            system_effect=system_effect,
            severity=severity,
            matched_hazard_id=matched_hazard,
        ))

    return result


def _build_hazard_map(model: syside.Model, graph: nx.DiGraph) -> dict:
    hazard_map = {}
    for h in find_hazards(model):
        hid = h.short_name or h.name or "unknown"
        meta = get_metadata(h, "hazard")
        subject_name = "unknown"
        if hasattr(h, "subject") and h.subject:
            subj = h.subject
            if hasattr(subj, "name"):
                subject_name = subj.name
        hazard_map[hid] = {
            "subject": subject_name,
            "severity": meta.get("severity", "Minor"),
            "description": str(getattr(h, "documentation", "") or ""),
        }
    return hazard_map
```

**Step 4: Run test, verify pass, commit**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_fmea.py -v
git add sysml2-safety/src/sysml2_safety/analysis/fmea.py sysml2-safety/tests/test_fmea.py
git commit -m "feat: add FMEA with forward propagation and hazard matching"
```

---

### Task 15: Latency Analysis

**Files:**
- Create: `sysml2-safety/src/sysml2_safety/analysis/latency.py`
- Create: `sysml2-safety/tests/test_latency.py`

**Step 1: Write the failing test**

```python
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
    assert len(results.paths) >= 2  # adc→fc→actuator, adc→backupFc→actuator


def test_latency_computes_delay(flight_model):
    graph = build_connection_graph(flight_model)
    results = run_latency_analysis(flight_model, graph)
    for path in results.paths:
        # adc(5) + fc(10) + actuator(2) = 17ms
        assert path.total_latency_ms == pytest.approx(17.0)


def test_latency_budget_check(flight_model):
    graph = build_connection_graph(flight_model)
    results = run_latency_analysis(flight_model, graph)
    # Budget is 25ms, total is 17ms → should pass
    for path in results.paths:
        if path.budget_ms:
            assert path.within_budget is True
```

**Step 2: Run test to verify it fails**

**Step 3: Write implementation**

```python
"""Flow latency analysis.

Finds end-to-end paths, sums processing delays, and checks
against @latencyBudget annotations.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import networkx as nx
import syside

from sysml2_safety.inference.flow_paths import find_end_to_end_paths, compute_path_latency
from sysml2_safety.model.queries import get_metadata


@dataclass
class LatencyPath:
    path_parts: list[str]
    total_latency_ms: float
    budget_ms: float | None
    within_budget: bool | None
    margin_ms: float | None


@dataclass
class LatencyResult:
    paths: list[LatencyPath] = field(default_factory=list)
    violations: list[LatencyPath] = field(default_factory=list)


def run_latency_analysis(
    model: syside.Model, graph: nx.DiGraph
) -> LatencyResult:
    """Run latency analysis on all end-to-end flow paths."""
    result = LatencyResult()

    paths = find_end_to_end_paths(graph)
    budget_ms = _find_latency_budget(model)

    for path in paths:
        total = compute_path_latency(graph, path)
        part_names = [graph.nodes[n]["name"] for n in path]

        within = None
        margin = None
        if budget_ms is not None:
            within = total <= budget_ms
            margin = budget_ms - total

        lp = LatencyPath(
            path_parts=part_names,
            total_latency_ms=total,
            budget_ms=budget_ms,
            within_budget=within,
            margin_ms=margin,
        )
        result.paths.append(lp)

        if within is False:
            result.violations.append(lp)

    return result


def _find_latency_budget(model: syside.Model) -> float | None:
    """Find @latencyBudget metadata anywhere in the model."""
    for element in model.elements(syside.Element, include_subtypes=True):
        meta = get_metadata(element, "latencyBudget")
        if meta and "maxLatency_ms" in meta:
            try:
                return float(meta["maxLatency_ms"])
            except (ValueError, TypeError):
                pass
    return None
```

**Step 4: Run test, verify pass, commit**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_latency.py -v
git add sysml2-safety/src/sysml2_safety/analysis/latency.py sysml2-safety/tests/test_latency.py
git commit -m "feat: add latency analysis with budget checking"
```

---

### Task 16: Resource Budget Analysis

**Files:**
- Create: `sysml2-safety/src/sysml2_safety/analysis/resource_budget.py`
- Create: `sysml2-safety/tests/test_resource_budget.py`

**Step 1: Write the failing test**

```python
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
    # Power: 105/100 = overallocated, Mass: 11.5/10 = overallocated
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
    # 15 + 25 + 25 + 50 = 115, capacity = 200 → OK
    assert power.overallocated is False
```

**Step 2: Run test to verify it fails**

**Step 3: Write implementation**

```python
"""Resource budget analysis.

Hierarchical rollup of resource attributes (power, mass, MIPS, RAM, bandwidth)
with capacity checking and utilization reporting.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import syside

from sysml2_safety.model.hierarchy import build_hierarchy, rollup_resources


@dataclass
class ResourceEntry:
    resource_name: str
    allocated: float
    capacity: float
    utilization_pct: float
    overallocated: bool


@dataclass
class PartBudget:
    part_name: str
    resources: list[ResourceEntry] = field(default_factory=list)


@dataclass
class ResourceBudgetResult:
    budgets: list[PartBudget] = field(default_factory=list)
    violations: list[tuple[str, str, float, float]] = field(default_factory=list)
    warnings: list[tuple[str, str, float]] = field(default_factory=list)


def run_resource_budget(
    model: syside.Model,
    warn_threshold_pct: float = 80.0,
) -> ResourceBudgetResult:
    """Run resource budget analysis on the model."""
    result = ResourceBudgetResult()

    hierarchy = build_hierarchy(model)
    rollups = rollup_resources(hierarchy)

    for rollup in rollups:
        part_name = rollup["name"]
        part_budget = PartBudget(part_name=part_name)

        for key, value in rollup.items():
            if key in ("name", "element") or not isinstance(value, dict):
                continue

            entry = ResourceEntry(
                resource_name=key,
                allocated=value["allocated"],
                capacity=value["capacity"],
                utilization_pct=value["utilization_pct"],
                overallocated=value["overallocated"],
            )
            part_budget.resources.append(entry)

            if entry.overallocated:
                result.violations.append(
                    (part_name, key, entry.allocated, entry.capacity)
                )
            elif entry.utilization_pct >= warn_threshold_pct:
                result.warnings.append(
                    (part_name, key, entry.utilization_pct)
                )

        result.budgets.append(part_budget)

    return result
```

**Step 4: Run test, verify pass, commit**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_resource_budget.py -v
git add sysml2-safety/src/sysml2_safety/analysis/resource_budget.py sysml2-safety/tests/test_resource_budget.py
git commit -m "feat: add resource budget analysis with overallocation detection"
```

---

### Task 17: Report Generators

**Files:**
- Create: `sysml2-safety/src/sysml2_safety/reports/json_export.py`
- Create: `sysml2-safety/src/sysml2_safety/reports/markdown.py`
- Create: `sysml2-safety/src/sysml2_safety/reports/mil_std_882e.py`
- Create: `sysml2-safety/src/sysml2_safety/reports/arp4761.py`
- Create: `sysml2-safety/src/sysml2_safety/reports/do178c.py`
- Create: `sysml2-safety/tests/test_reports.py`

**Step 1: Write the failing test**

```python
"""Tests for report generators."""

import json
import pytest

from sysml2_safety.model.loader import load_safety_model
from sysml2_safety.model.graph import build_connection_graph
from sysml2_safety.analysis.fha import run_fha
from sysml2_safety.analysis.fta import run_fta
from sysml2_safety.analysis.fmea import run_fmea
from sysml2_safety.analysis.latency import run_latency_analysis
from sysml2_safety.analysis.resource_budget import run_resource_budget
from sysml2_safety.reports.json_export import export_json
from sysml2_safety.reports.markdown import generate_summary_markdown
from sysml2_safety.reports.mil_std_882e import generate_mil_std_882e_report
from sysml2_safety.reports.arp4761 import generate_arp4761_report
from sysml2_safety.reports.do178c import generate_do178c_report


@pytest.fixture
def all_results(models_dir):
    model = load_safety_model(models_dir / "flight_control.sysml")
    graph = build_connection_graph(model)
    return {
        "fha": run_fha(model, graph),
        "fta": run_fta(model, graph),
        "fmea": run_fmea(model, graph),
        "latency": run_latency_analysis(model, graph),
        "resource_budget": run_resource_budget(model),
    }


def test_json_export(all_results, tmp_path):
    output = tmp_path / "results.json"
    export_json(all_results, output)
    data = json.loads(output.read_text())
    assert "fha" in data
    assert "fta" in data
    assert "fmea" in data
    assert "latency" in data
    assert "resource_budget" in data


def test_markdown_summary(all_results, tmp_path):
    output = tmp_path / "summary.md"
    generate_summary_markdown(all_results, output)
    content = output.read_text()
    assert "# Safety Analysis Report" in content
    assert "FHA" in content
    assert "FTA" in content


def test_mil_std_882e(all_results, tmp_path):
    output = tmp_path / "mil_std_882e.md"
    generate_mil_std_882e_report(all_results["fha"], output)
    content = output.read_text()
    assert "MIL-STD-882E" in content
    assert "Risk" in content


def test_arp4761(all_results, tmp_path):
    output = tmp_path / "arp4761.md"
    generate_arp4761_report(all_results, output)
    content = output.read_text()
    assert "ARP4761" in content


def test_do178c(all_results, tmp_path):
    output = tmp_path / "do178c.md"
    generate_do178c_report(all_results["fha"], output)
    content = output.read_text()
    assert "DO-178C" in content or "DAL" in content
```

**Step 2: Run test to verify it fails**

**Step 3: Write all five report generators**

Each report generator follows the same pattern: accept analysis results, produce a file. The implementations are straightforward Markdown/JSON generation — the skill is in formatting per-standard. Implement `json_export.py` first (simplest — serializes dataclasses to JSON), then `markdown.py` (summary), then the three standards reports.

Key: use `dataclasses.asdict()` for JSON, and Markdown table formatting for the rest. Each standard report should include the standard's table headers per its specification.

**Step 4: Run test, verify pass, commit**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_reports.py -v
git add sysml2-safety/src/sysml2_safety/reports/ sysml2-safety/tests/test_reports.py
git commit -m "feat: add report generators (JSON, Markdown, MIL-STD-882E, ARP4761, DO-178C)"
```

---

### Task 18: CLI

**Files:**
- Create: `sysml2-safety/src/sysml2_safety/cli.py`
- Create: `sysml2-safety/tests/test_cli.py`

**Step 1: Write the failing test**

```python
"""Tests for CLI entry point."""

from click.testing import CliRunner

from sysml2_safety.cli import main


def test_cli_check(models_dir):
    runner = CliRunner()
    result = runner.invoke(main, ["check", str(models_dir)])
    assert result.exit_code == 0


def test_cli_analyze(models_dir, tmp_path):
    runner = CliRunner()
    result = runner.invoke(main, [
        "analyze", str(models_dir / "flight_control.sysml"),
        "--all", "--format", "json,markdown",
        "--output", str(tmp_path),
    ])
    assert result.exit_code == 0
    assert (tmp_path / "results.json").exists()
    assert (tmp_path / "summary.md").exists()


def test_cli_analyze_specific(models_dir, tmp_path):
    runner = CliRunner()
    result = runner.invoke(main, [
        "analyze", str(models_dir / "flight_control.sysml"),
        "--fha", "--fta",
        "--output", str(tmp_path),
    ])
    assert result.exit_code == 0
```

**Step 2: Run test to verify it fails**

**Step 3: Write implementation**

```python
"""CLI entry point for sysml2-safety.

Usage:
    python -m sysml2_safety check <path>
    python -m sysml2_safety analyze <path> --all --format json,markdown --output reports/
"""

from __future__ import annotations

import pathlib
import sys

import click
import yaml

from sysml2_safety.model.loader import load_safety_model
from sysml2_safety.model.graph import build_connection_graph
from sysml2_safety.analysis.fha import run_fha
from sysml2_safety.analysis.fta import run_fta
from sysml2_safety.analysis.fmea import run_fmea
from sysml2_safety.analysis.latency import run_latency_analysis
from sysml2_safety.analysis.resource_budget import run_resource_budget
from sysml2_safety.reports.json_export import export_json
from sysml2_safety.reports.markdown import generate_summary_markdown
from sysml2_safety.reports.mil_std_882e import generate_mil_std_882e_report
from sysml2_safety.reports.arp4761 import generate_arp4761_report
from sysml2_safety.reports.do178c import generate_do178c_report


@click.group()
def main():
    """SysML v2 Safety Analysis — inference-first safety analysis for SysML v2 models."""
    pass


@main.command()
@click.argument("path", type=click.Path(exists=True))
def check(path: str):
    """Validate safety annotations in SysML v2 models (fast check, no analysis)."""
    try:
        model = load_safety_model(path)
        click.echo(f"Model loaded successfully: {path}")
        # Report annotation summary
        from sysml2_safety.model.queries import find_hazards, find_failure_states
        hazards = find_hazards(model)
        failures = find_failure_states(model)
        click.echo(f"  Hazards found: {len(hazards)}")
        click.echo(f"  Failure states found: {len(failures)}")
        if not hazards:
            click.echo("  WARNING: No @hazard requirements found")
        if not failures:
            click.echo("  WARNING: No @failureState states found")
    except Exception as e:
        click.echo(f"ERROR: {e}", err=True)
        sys.exit(1)


@main.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--all", "run_all", is_flag=True, help="Run all analyses")
@click.option("--fha", is_flag=True, help="Run FHA")
@click.option("--fta", is_flag=True, help="Run FTA")
@click.option("--fmea", is_flag=True, help="Run FMEA")
@click.option("--latency", is_flag=True, help="Run latency analysis")
@click.option("--resource-budget", is_flag=True, help="Run resource budget analysis")
@click.option("--format", "formats", default="json,markdown", help="Output formats (comma-separated)")
@click.option("--standard", "standards", default="", help="Standards to generate (mil-std-882e,arp4761,do-178c)")
@click.option("--output", "output_dir", default="reports", help="Output directory")
@click.option("--config", "config_path", default=None, help="Path to sysml2-safety.yml config")
def analyze(path, run_all, fha, fta, fmea, latency, resource_budget, formats, standards, output_dir, config_path):
    """Run safety analyses on SysML v2 models."""
    output = pathlib.Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    config = _load_config(config_path)

    try:
        model = load_safety_model(path)
        graph = build_connection_graph(model)
    except Exception as e:
        click.echo(f"ERROR loading model: {e}", err=True)
        sys.exit(1)

    results = {}
    analyses = {
        "fha": (fha or run_all, lambda: run_fha(model, graph)),
        "fta": (fta or run_all, lambda: run_fta(model, graph)),
        "fmea": (fmea or run_all, lambda: run_fmea(model, graph)),
        "latency": (latency or run_all, lambda: run_latency_analysis(model, graph)),
        "resource_budget": (resource_budget or run_all, lambda: run_resource_budget(model)),
    }

    for name, (enabled, runner) in analyses.items():
        if enabled:
            click.echo(f"Running {name.upper()}...")
            results[name] = runner()
            click.echo(f"  {name.upper()} complete")

    # Generate outputs
    fmt_list = [f.strip() for f in formats.split(",")]
    std_list = [s.strip() for s in standards.split(",") if s.strip()]

    if "json" in fmt_list:
        export_json(results, output / "results.json")
    if "markdown" in fmt_list:
        generate_summary_markdown(results, output / "summary.md")

    if "mil-std-882e" in std_list and "fha" in results:
        generate_mil_std_882e_report(results["fha"], output / "mil_std_882e.md")
    if "arp4761" in std_list:
        generate_arp4761_report(results, output / "arp4761.md")
    if "do-178c" in std_list and "fha" in results:
        generate_do178c_report(results["fha"], output / "do178c.md")

    click.echo(f"\nReports written to {output}/")

    # Check failure gates
    exit_code = _check_gates(results, config)
    sys.exit(exit_code)


def _load_config(config_path: str | None) -> dict:
    if config_path:
        p = pathlib.Path(config_path)
    else:
        p = pathlib.Path("sysml2-safety.yml")
    if p.exists():
        return yaml.safe_load(p.read_text()) or {}
    return {}


def _check_gates(results: dict, config: dict) -> int:
    """Check configurable failure gates. Return 0 if pass, 1 if fail."""
    gates = config.get("gates", {})
    failed = False

    # FHA gates
    fha_gates = gates.get("fha", {})
    if "fha" in results and fha_gates:
        for h in results["fha"].hazards:
            if fha_gates.get("fail_on_new_catastrophic") and h.severity == "Catastrophic" and not h.mitigated:
                click.echo(f"GATE FAIL: Unmitigated Catastrophic hazard {h.hazard_id}", err=True)
                failed = True
            if fha_gates.get("fail_on_new_hazardous") and h.severity == "Hazardous" and not h.mitigated:
                click.echo(f"GATE FAIL: Unmitigated Hazardous finding {h.hazard_id}", err=True)
                failed = True

    # FTA gates
    fta_gates = gates.get("fta", {})
    if "fta" in results and fta_gates:
        for tree in results["fta"].fault_trees:
            if fta_gates.get("fail_on_single_point_failure") and tree.single_points_of_failure:
                click.echo(f"GATE FAIL: SPOFs in {tree.hazard_id}: {tree.single_points_of_failure}", err=True)
                failed = True
            min_order = fta_gates.get("min_cut_set_order")
            if min_order and tree.minimal_cut_sets:
                actual_min = min(len(cs) for cs in tree.minimal_cut_sets)
                if actual_min < min_order:
                    click.echo(f"GATE FAIL: Cut set order {actual_min} < {min_order} for {tree.hazard_id}", err=True)
                    failed = True

    # Latency gates
    lat_gates = gates.get("latency", {})
    if "latency" in results and lat_gates.get("fail_on_violation"):
        if results["latency"].violations:
            click.echo(f"GATE FAIL: {len(results['latency'].violations)} latency violations", err=True)
            failed = True

    # Resource budget gates
    rb_gates = gates.get("resource_budget", {})
    if "resource_budget" in results and rb_gates.get("fail_on_overallocation"):
        if results["resource_budget"].violations:
            click.echo(f"GATE FAIL: {len(results['resource_budget'].violations)} resource overallocations", err=True)
            failed = True

    return 1 if failed else 0
```

**Step 4: Run test, verify pass, commit**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_cli.py -v
git add sysml2-safety/src/sysml2_safety/cli.py sysml2-safety/tests/test_cli.py
git commit -m "feat: add CLI with analyze, check commands and failure gates"
```

---

### Task 19: GitHub Actions Workflow

**Files:**
- Create: `sysml2-safety/.github/workflows/safety-analysis.yml`
- Create: `sysml2-safety/sysml2-safety.yml` (example config)

**Step 1: Write the workflow**

Use the exact YAML from the design document (Section 3), adding the `SYSIDE_LICENSE_KEY` secret:

```yaml
env:
  SYSIDE_LICENSE_KEY: ${{ secrets.SYSIDE_LICENSE_KEY }}
```

Add this to each job's `env` section.

**Step 2: Write example config**

```yaml
# sysml2-safety.yml — Failure gate configuration
gates:
  fha:
    fail_on_new_catastrophic: true
    fail_on_new_hazardous: true
  fta:
    fail_on_single_point_failure: true
    min_cut_set_order: 2
  latency:
    fail_on_violation: true
  resource_budget:
    fail_on_overallocation: true
    warn_threshold_pct: 80
```

**Step 3: Commit**

```bash
git add sysml2-safety/.github/ sysml2-safety/sysml2-safety.yml
git commit -m "feat: add GitHub Actions CI/CD workflow and config"
```

---

### Task 20: Integration Test — Full Pipeline

**Files:**
- Create: `sysml2-safety/tests/test_integration.py`

**Step 1: Write integration test**

```python
"""End-to-end integration test — runs the full pipeline."""

import json
import pytest

from click.testing import CliRunner
from sysml2_safety.cli import main


def test_full_pipeline(models_dir, tmp_path):
    """Run analyze --all on flight_control model and verify all outputs."""
    runner = CliRunner()
    result = runner.invoke(main, [
        "analyze", str(models_dir / "flight_control.sysml"),
        "--all",
        "--format", "json,markdown",
        "--output", str(tmp_path),
    ])
    assert result.exit_code == 0

    # Verify JSON output
    data = json.loads((tmp_path / "results.json").read_text())
    assert "fha" in data
    assert len(data["fha"]["hazards"]) >= 2
    assert "fta" in data
    assert len(data["fta"]["fault_trees"]) >= 1
    assert "fmea" in data
    assert len(data["fmea"]["entries"]) >= 1
    assert "latency" in data
    assert len(data["latency"]["paths"]) >= 2
    assert "resource_budget" in data

    # Verify Markdown output
    summary = (tmp_path / "summary.md").read_text()
    assert "H-1" in summary
    assert "H-2" in summary


def test_full_pipeline_with_gates(models_dir, tmp_path):
    """Test that failure gates trigger non-zero exit."""
    config = tmp_path / "config.yml"
    config.write_text("""
gates:
  fta:
    fail_on_single_point_failure: true
""")
    runner = CliRunner()
    result = runner.invoke(main, [
        "analyze", str(models_dir / "flight_control.sysml"),
        "--all",
        "--config", str(config),
        "--output", str(tmp_path / "out"),
    ])
    # ADC is a single point of failure → should fail
    assert result.exit_code == 1
    assert "GATE FAIL" in result.output or "GATE FAIL" in (result.stderr or "")
```

**Step 2: Run test, verify pass, commit**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest tests/test_integration.py -v
git add sysml2-safety/tests/test_integration.py
git commit -m "feat: add end-to-end integration tests"
```

---

### Task 21: Run Full Test Suite & Final Verification

**Step 1: Run all tests**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" pytest --tb=short -v
```

Expected: All tests pass.

**Step 2: Run the CLI manually**

```bash
cd sysml2-safety
SYSIDE_LICENSE_KEY="1491FB-1A2EA8-E9FC7C-A42A28-45446C-V3" python -m sysml2_safety analyze tests/models/flight_control.sysml --all --format json,markdown --output /tmp/safety-reports
cat /tmp/safety-reports/summary.md
```

Verify the output looks correct.

**Step 3: Final commit**

```bash
git add -A
git commit -m "chore: final cleanup and verification"
```
