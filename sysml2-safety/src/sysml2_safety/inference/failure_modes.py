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
            modes.append({
                "part_name": part_name,
                "part_node": node,
                "mode_name": "failed",
                "definition_name": definition_name,
                "inferred": True,
            })

    return modes
