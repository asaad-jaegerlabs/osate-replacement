"""Fault Tree Analysis (FTA).

Builds fault trees by backward traversal from hazard subjects through
the connection graph. Gate types are inferred from redundancy.
Computes minimal cut sets via MOCUS algorithm.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import networkx as nx
import syside

from sysml2_safety.model.queries import find_hazards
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
        description = _get_doc(hazard_el)

        subject_name = _get_subject_name(hazard_el)
        subject_node = find_node_by_name(graph, subject_name)

        if subject_node is None:
            continue

        root = FaultTreeNode(
            name=hazard_id,
            node_type="gate",
            gate_type=GateType.OR,
        )

        subj_in = graph.in_degree(subject_node)
        subj_out = graph.out_degree(subject_node)

        if subj_in == 0 and subj_out == 0:
            # Isolated container (e.g. flightControlSystem): trace from sinks
            sinks = [n for n in graph.nodes
                     if graph.out_degree(n) == 0 and graph.in_degree(n) > 0]
            for sink in sinks:
                _build_tree(graph, sink, root)
        else:
            # Trace upstream from subject; skip subject's own failure modes
            # if it has predecessors (the subject defines WHAT fails, upstream
            # tells us WHY).
            predecessors = list(graph.predecessors(subject_node))
            if predecessors:
                redundancy = detect_redundancy(graph, subject_node)
                gate = FaultTreeNode(
                    name=f"input_to_{graph.nodes[subject_node].get('name', 'subject')}",
                    node_type="gate",
                    gate_type=redundancy.gate_type,
                )
                root.children.append(gate)
                for pred in predecessors:
                    _build_tree(graph, pred, gate)
            else:
                # Source node: include its own failure modes
                _build_tree(graph, subject_node, root)

        tree = FaultTree(
            hazard_id=hazard_id,
            hazard_description=description,
            root=root,
        )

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
) -> None:
    """Build fault tree node with proper OR gate per component.

    Each component contributes an OR gate: it can fail due to its own
    hardware failure OR due to loss of its inputs.  No visited set is
    used because shared nodes (e.g. a single sensor feeding redundant
    controllers) must appear in every branch for correct cut-set math.
    The connection graph is a DAG so cycles are impossible.
    """
    node_data = graph.nodes[node]
    part_name = node_data.get("name", "unknown")
    failure_modes = node_data.get("failure_modes", [])
    predecessors = list(graph.predecessors(node))

    # OR gate: this part fails for any of these reasons
    node_gate = FaultTreeNode(
        name=f"{part_name}_fails",
        node_type="gate",
        gate_type=GateType.OR,
    )

    # Own hardware failure modes
    for mode in failure_modes:
        node_gate.children.append(FaultTreeNode(
            name=f"{part_name}.{mode}",
            node_type="basic_event",
            part_name=part_name,
            failure_mode=mode,
        ))

    if not failure_modes and not predecessors:
        node_gate.children.append(FaultTreeNode(
            name=f"{part_name}.failed",
            node_type="basic_event",
            part_name=part_name,
            failure_mode="failed",
        ))

    # Upstream input failures
    if predecessors:
        redundancy = detect_redundancy(graph, node)
        input_gate = FaultTreeNode(
            name=f"input_to_{part_name}",
            node_type="gate",
            gate_type=redundancy.gate_type,
        )
        node_gate.children.append(input_gate)
        for pred in predecessors:
            _build_tree(graph, pred, input_gate)

    # Flatten single-child OR gates
    if len(node_gate.children) == 1:
        parent.children.append(node_gate.children[0])
    else:
        parent.children.append(node_gate)


def _compute_minimal_cut_sets(root: FaultTreeNode) -> list[list[str]]:
    """Compute minimal cut sets using a simplified MOCUS approach."""
    raw_sets = _expand_gate(root)
    # Minimize: remove supersets
    minimal = []
    sorted_sets = sorted(raw_sets, key=len)
    for cs in sorted_sets:
        cs_set = set(cs)
        if not any(set(m).issubset(cs_set) for m in minimal):
            minimal.append(sorted(cs))
    return minimal


def _expand_gate(node: FaultTreeNode) -> list[list[str]]:
    """Expand a fault tree node into cut sets."""
    if node.node_type == "basic_event":
        return [[node.name]]

    child_sets = [_expand_gate(child) for child in node.children]
    if not child_sets:
        return []

    if node.gate_type in (GateType.OR, GateType.SOURCE):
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
        result = []
        for cs in child_sets:
            result.extend(cs)
        return result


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
