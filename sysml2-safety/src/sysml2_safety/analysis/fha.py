"""Functional Hazard Assessment (FHA).

Collects @hazard requirements, classifies per MIL-STD-882E risk matrix,
auto-derives DAL from severity when not explicit, and checks mitigation
status via redundancy in the connection graph.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import networkx as nx
import syside

from sysml2_safety.model.queries import find_hazards, get_metadata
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
    """Get the name of the hazard's subject.

    In SysML v2, the subject is a ReferenceUsage that redefines
    RequirementCheck::subj. Its name matches the referenced part.
    """
    for oe in hazard_el.owned_elements:
        if isinstance(oe, syside.ReferenceUsage):
            for red in oe.owned_redefinitions:
                rf = red.redefined_feature
                if rf and rf.name == "subj":
                    return oe.name or "unknown"
    return "unknown"


def _get_doc(element: syside.Element) -> str:
    """Extract documentation string from element."""
    try:
        for doc in element.documentation:
            if hasattr(doc, "body"):
                return doc.body
    except Exception:
        pass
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
