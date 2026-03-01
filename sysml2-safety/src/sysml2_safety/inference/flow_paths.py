"""Extract end-to-end flow paths for latency analysis.

Source nodes: parts with no predecessors (sensor inputs).
Sink nodes: parts with no successors (actuator outputs).
"""

from __future__ import annotations

import networkx as nx


def find_end_to_end_paths(graph: nx.DiGraph) -> list[list[int]]:
    """Find all paths from source nodes to sink nodes."""
    sources = [n for n in graph.nodes
              if graph.in_degree(n) == 0 and graph.out_degree(n) > 0]
    sinks = [n for n in graph.nodes
             if graph.out_degree(n) == 0 and graph.in_degree(n) > 0]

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
