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
    hazards = _build_hazard_map(model)

    for fm in failure_modes:
        part_node = fm["part_node"]
        part_name = fm["part_name"]
        mode_name = fm["mode_name"]

        paths = find_forward_paths(graph, part_node)
        effects_chain = []

        for path in paths:
            for node in path[1:]:
                node_data = graph.nodes[node]
                effects_chain.append({
                    "part_name": node_data["name"],
                    "effect": f"Receives propagated {mode_name} from {part_name}",
                })

        system_effect = "Unknown"
        severity = "Minor"
        matched_hazard = None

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


def _build_hazard_map(model: syside.Model) -> dict:
    hazard_map = {}
    for h in find_hazards(model):
        hid = h.short_name or h.name or "unknown"
        meta = get_metadata(h, "hazard")
        subject_name = _get_subject_name(h)
        description = _get_doc(h)
        hazard_map[hid] = {
            "subject": subject_name,
            "severity": meta.get("severity", "Minor"),
            "description": description,
        }
    return hazard_map


def _get_subject_name(hazard_el: syside.Element) -> str:
    for oe in hazard_el.owned_elements:
        if isinstance(oe, syside.ReferenceUsage):
            for red in oe.owned_redefinitions:
                rf = red.redefined_feature
                if rf and rf.name == "subj":
                    return oe.name or "unknown"
    return "unknown"


def _get_doc(element: syside.Element) -> str:
    try:
        for doc in element.documentation:
            if hasattr(doc, "body"):
                return doc.body
    except Exception:
        pass
    return ""
