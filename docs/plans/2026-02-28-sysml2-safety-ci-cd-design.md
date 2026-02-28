# SysML v2 Safety Analysis CI/CD Pipeline — Design Document

**Date:** 2026-02-28
**Status:** Approved
**Standards:** MIL-STD-882E, ARP4761, DO-178C/DO-254

## Overview

A Python package (`sysml2-safety`) built on SySide Automator that performs safety analyses natively on SysML v2 models and runs in GitHub Actions CI/CD. Replaces the AADL/EMV2-based approach in OSATE2 with a SysML v2-native, inference-first design.

### Analyses

| Analysis | Standard | Description |
|----------|----------|-------------|
| FHA | MIL-STD-882E / ARP4761 | Functional Hazard Assessment from `@hazard` requirements |
| FTA | ARP4761 | Fault Tree Analysis via backward connection graph traversal |
| FMEA | ARP4761 | Failure Mode & Effects via forward propagation |
| Latency | General | End-to-end flow latency checking against budgets |
| Resource Budget | General | Hierarchical resource rollup (MIPS, RAM, power, bandwidth) |

### Design Principles

- **Inference-first:** Propagation paths, redundancy, and fault tree logic are inferred from model topology — not explicitly declared
- **Minimal annotation:** Users tag failure states with `@failureState` and write hazards as requirements with `@hazard`. Everything else comes from normal SysML v2 modeling
- **Standards-mapped output:** Reports generated per MIL-STD-882E, ARP4761, and DO-178C formats
- **CI/CD-native:** Batch execution, configurable failure gates, PR comments with delta analysis

## Section 1: SysML v2 Safety Modeling Conventions

### What the tool infers automatically

| What | Inferred From |
|------|---------------|
| Error propagation paths | `connection` topology between `port`s |
| System hierarchy | `part` containment |
| Resource budgets | `attribute` values on parts (mass, power, bandwidth, MIPS, RAM) |
| Flow latency paths | `flow` connections or chained `action`/`succession` |
| Interface types | `port def` types |
| Failure mode candidates | `state` machines with `@failureState` tagged states |

### Safety metadata definitions (shipped with package)

```sysml
package Safety {
    metadata def hazard {
        attribute severity : ScalarValues::String;
        attribute likelihood : ScalarValues::String;
        attribute phase : ScalarValues::String;
    }

    metadata def failureState;
    metadata def dalAssignment {
        attribute level : ScalarValues::String;
    }
    metadata def safetyRelevant;
    metadata def latencyBudget {
        attribute maxLatency_ms : ScalarValues::Real;
    }
}
```

### Example usage in a system model

```sysml
package FlightControlSystem {
    import Safety::*;

    port def SensorPort {
        out attribute airspeed : ISQ::SpeedValue;
    }

    port def CommandPort {
        in attribute pitchCmd : ScalarValues::Real;
    }

    part def FlightController {
        port sensorIn : SensorPort;
        port cmdOut : CommandPort;

        state def ControllerModes {
            state active;
            state degraded { @failureState; }
            state failed   { @failureState; }
            transition active then degraded;
            transition degraded then failed;
        }
    }

    part def AirDataComputer {
        port dataOut : SensorPort;
        attribute processingDelay_ms : ScalarValues::Real = 5.0;

        state def ADCModes {
            state operational;
            state stale { @failureState; }
        }
    }

    part flightControlSystem {
        part adc : AirDataComputer;
        part fc : FlightController;
        part backupFc : FlightController;

        connection adcToFc connect adc.dataOut to fc.sensorIn;
        connection adcToBackup connect adc.dataOut to backupFc.sensorIn;

        requirement def <'H-1'> LossOfControl : Safety::hazard {
            doc /* Loss of aircraft pitch control */
            @hazard { severity = "Catastrophic"; likelihood = "Extremely Improbable"; phase = "Flight"; }
            @dalAssignment { level = "A"; }
            subject flightControlSystem;
        }
    }
}
```

### Inference vs AADL comparison

| Aspect | AADL/EMV2 | This approach |
|--------|-----------|---------------|
| Propagation paths | Explicitly declared | Inferred from connections |
| Error types | Separate type hierarchy | Inferred from port types + failure states |
| Error behavior | Separate state machine syntax | Native SysML v2 state machines + `@failureState` |
| Hazards | EMV2 properties | Native SysML v2 requirements + `@hazard` metadata |
| Resource budgets | AADL property sets | Native SysML v2 attributes with standard rollup |
| Fault tree logic | Explicitly composed | Inferred from topology (redundancy=AND, single=OR) |

## Section 2: Python Package Architecture

### Directory structure

```
sysml2-safety/
├── pyproject.toml
├── src/
│   └── sysml2_safety/
│       ├── __init__.py
│       ├── cli.py                    # Entry point: python -m sysml2_safety
│       ├── model/
│       │   ├── loader.py             # SySide Automator model loading
│       │   ├── graph.py              # Connection graph builder
│       │   ├── hierarchy.py          # Part hierarchy traversal & resource rollup
│       │   └── queries.py            # Find hazards, failure states, etc.
│       ├── analysis/
│       │   ├── fha.py                # Functional Hazard Assessment
│       │   ├── fta.py                # Fault Tree Analysis
│       │   ├── fmea.py               # FMEA / Fault Impact
│       │   ├── latency.py            # Flow latency analysis
│       │   └── resource_budget.py    # Resource budget rollup
│       ├── inference/
│       │   ├── propagation.py        # Infer propagation from connections
│       │   ├── redundancy.py         # Detect redundancy → AND/OR gates
│       │   ├── failure_modes.py      # Extract @failureState modes
│       │   └── flow_paths.py         # Extract end-to-end flow paths
│       ├── reports/
│       │   ├── mil_std_882e.py       # MIL-STD-882E hazard risk matrix
│       │   ├── arp4761.py            # ARP4761 FHA/FTA/FMEA worksheets
│       │   ├── do178c.py             # DO-178C/DO-254 DAL traceability
│       │   ├── json_export.py        # Machine-readable output
│       │   └── markdown.py           # Human-readable reports
│       ├── standards/
│       │   ├── severity.py           # Severity classification mapping
│       │   ├── dal.py                # DAL assignment rules
│       │   └── risk_matrix.py        # MIL-STD-882E risk matrix
│       └── safety_library/
│           └── Safety.sysml          # Metadata defs shipped with package
├── tests/
│   ├── conftest.py
│   ├── models/                       # Test SysML v2 models
│   │   ├── flight_control.sysml
│   │   ├── simple_redundancy.sysml
│   │   └── resource_budget.sysml
│   ├── test_fha.py
│   ├── test_fta.py
│   ├── test_fmea.py
│   ├── test_latency.py
│   ├── test_resource_budget.py
│   └── test_inference.py
└── .github/
    └── workflows/
        └── safety-analysis.yml
```

### Core data flow

```
.sysml files → model/loader (SySide) → model/graph (connection graph)
    → inference/ (propagation, redundancy, failure modes, flow paths)
    → analysis/ (FHA, FTA, FMEA, latency, resource budgets)
    → reports/ (MIL-STD-882E, ARP4761, DO-178C, JSON, Markdown)
    → CI/CD artifacts (PR comments, GitHub Pages)
```

### CLI interface

```bash
python -m sysml2_safety analyze models/ --all
python -m sysml2_safety analyze models/ --fha --fta
python -m sysml2_safety analyze models/ --all --format json,markdown --output reports/
python -m sysml2_safety analyze models/ --all --standard mil-std-882e,arp4761,do-178c --output reports/
python -m sysml2_safety check models/    # Validate annotations only (fast)
```

### Key design decisions

1. `model/graph.py` is the heart — directed graph from connections, built once, shared by all analyses
2. `inference/` is the smart layer — bridges raw model structure and safety semantics
3. `standards/` handles cross-standard mapping (severity, DAL derivation)
4. `Safety.sysml` ships with the package — auto-included in SySide parse path
5. Fail-open validation — `check` warns about missing annotations but doesn't block

## Section 3: CI/CD Pipeline (GitHub Actions)

### Workflow

```yaml
name: Safety Analysis

on:
  push:
    branches: [main]
    paths: ['models/**/*.sysml', 'sysml2-safety/**', '.github/workflows/safety-analysis.yml']
  pull_request:
    paths: ['models/**/*.sysml', 'sysml2-safety/**']

jobs:
  validate:
    name: Validate SysML v2 Models
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }
      - run: pip install syside && pip install ./sysml2-safety
      - run: python -m syside check models/
      - run: python -m sysml2_safety check models/

  analyze:
    name: Run Safety Analyses
    needs: validate
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }
      - run: pip install syside && pip install ./sysml2-safety
      - run: |
          python -m sysml2_safety analyze models/ --all \
            --format json,markdown \
            --standard mil-std-882e,arp4761,do-178c \
            --output reports/
      - uses: actions/upload-artifact@v4
        with: { name: safety-reports, path: reports/ }

  publish:
    name: Publish Reports
    needs: analyze
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/download-artifact@v4
        with: { name: safety-reports, path: reports/ }
      - uses: peaceiris/actions-gh-pages@v4
        with: { github_token: '${{ secrets.GITHUB_TOKEN }}', publish_dir: ./reports }

  pr-comment:
    name: PR Safety Summary
    needs: analyze
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/download-artifact@v4
        with: { name: safety-reports, path: reports/ }
      - uses: marocchino/sticky-pull-request-comment@v2
        with: { path: reports/summary.md }
```

### Pipeline stages

| Stage | Triggers | Fails build if... | Output |
|-------|----------|-------------------|--------|
| validate | Always | .sysml syntax/semantic errors | Pass/fail |
| analyze | After validate | Unmitigated Catastrophic/Hazardous, SPOFs, budget violations | reports/ with JSON + Markdown |
| publish | Main branch only | Never | GitHub Pages |
| pr-comment | PRs only | Never | Sticky PR comment with summary |

### Failure gates (configurable via `sysml2-safety.yml`)

```yaml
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

### PR delta analysis

Compares against `reports/baseline.json` on main branch. Highlights new hazards, changed risk levels, resource utilization trends.

## Section 4: Analysis Engine Details

### 4a. Connection Graph & Inference

- **Graph structure:** Nodes = parts (with attributes, states, metadata). Edges = connections (with port type info). Built with networkx or equivalent.
- **Redundancy detection:** Multiple parts of same `part def` connecting to same downstream → AND gate. Single path → OR gate.
- **Failure mode extraction:** Walk state machines, collect `@failureState` states. Parts without state machines get inferred binary model (operational/failed).

### 4b. FHA

1. Collect all `requirement`s with `@hazard` metadata
2. Extract severity, likelihood, phase, subject
3. Look up MIL-STD-882E risk index
4. Auto-derive DAL if absent (Catastrophic→A, Hazardous→B, Major→C, Minor→D, NoEffect→E)
5. Check subject's redundancy from graph → mitigation status
6. Output: MIL-STD-882E and ARP4761 FHA worksheets

### 4c. FTA

1. Start from hazard's subject part (top-level event)
2. Backward-traverse connection graph
3. At each part: collect `@failureState` as basic events
4. At each junction: AND gate (redundant paths) or OR gate (single path)
5. Compute minimal cut sets (MOCUS algorithm)
6. Compute top-event probability if failure rate attributes exist
7. Output: Fault tree (JSON/Mermaid/SVG), minimal cut sets, SPOF list

### 4d. FMEA / Fault Impact

1. For each `@failureState` on each part: forward-traverse connection graph
2. At each downstream part: determine effect
3. Continue until system boundary or hazard subject
4. Build effects chain: component failure → local → ... → system effect
5. Map system effects to hazards by subject
6. Output: FMEA worksheet (Item, Function, Failure Mode, Local/System Effect, Severity, Detection, Mitigation)

### 4e. Latency Analysis

1. Identify end-to-end paths through connected parts
2. Sum `processingDelay` attributes along each path
3. Add `transferDelay` on connections where present
4. Compare against `@latencyBudget` → flag violations
5. Output: Per-path latency table

### 4f. Resource Budget Analysis

1. Walk part hierarchy bottom-up
2. Sum child resource attributes at each level
3. Compare against parent capacity (`<resource>Capacity` convention)
4. Flag overallocation, warn at configurable threshold
5. Output: Per-resource rollup with utilization percentages

## Out of Scope (YAGNI)

- No graphical fault tree editor
- No real-time model watching
- No SysML v2 model editor or validator (SySide handles that)
- No custom error type hierarchy
- No AADL interop or translation layer

## Dependencies

- **SySide Automator** (Python) — SysML v2 model parsing and querying
- **networkx** — Connection graph representation and traversal
- **click** — CLI framework
- **pytest** — Testing
- **GitHub Actions** — CI/CD runtime

## References

- [SySide Automator docs](https://docs.sensmetry.com/automator/index.html)
- [SySide CI/CD tutorial](https://sensmetry.com/advent-of-sysml-v2-lesson-20-ci-cd-for-sysml-v2-models/)
- [SysML v2 specification (OMG)](https://www.omg.org/sysml/sysmlv2/)
- [SysML v2 Pilot Implementation](https://github.com/Systems-Modeling/SysML-v2-Pilot-Implementation)
- MIL-STD-882E — Standard Practice for System Safety
- SAE ARP4761 — Guidelines for Conducting Safety Assessment Process on Airborne Systems
- RTCA DO-178C — Software Considerations in Airborne Systems
- RTCA DO-254 — Design Assurance Guidance for Airborne Electronic Hardware
