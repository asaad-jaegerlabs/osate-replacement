"""Detect redundancy patterns in the connection graph.

Redundancy determines fault tree gate types:
- Multiple predecessors of same PartDefinition -> AND gate (all must fail)
- Single predecessor -> OR gate (any failure propagates)
- No predecessors -> SOURCE (input boundary)
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import networkx as nx


class GateType(Enum):
    AND = "AND"        # Redundant paths - all must fail
    OR = "OR"          # Single path - any failure propagates
    SOURCE = "SOURCE"  # No predecessors - boundary input
    VOTING = "VOTING"  # N-of-M voting (future)


@dataclass
class RedundancyResult:
    gate_type: GateType
    redundancy_count: int
    predecessor_groups: dict[str, list[int]]  # definition_name -> [node_keys]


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

    max_group_size = max(len(g) for g in groups.values())

    if max_group_size > 1:
        gate_type = GateType.AND
    elif len(predecessors) > 1:
        # Multiple predecessors but different definitions - diverse redundancy
        gate_type = GateType.AND
    else:
        gate_type = GateType.OR

    return RedundancyResult(
        gate_type=gate_type,
        redundancy_count=len(predecessors),
        predecessor_groups=groups,
    )
