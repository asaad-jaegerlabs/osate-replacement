"""Infer error propagation paths by traversing the connection graph.

Backward traversal: from a target node, find all paths back to source nodes.
Used by FTA to build fault trees.

Forward traversal: from a source node, find all paths to sink nodes.
Used by FMEA for fault impact analysis.
"""

from __future__ import annotations

import networkx as nx


def find_backward_paths(
    graph: nx.DiGraph, target_node: int, max_depth: int = 10
) -> list[list[int]]:
    """Find all paths from source nodes to the target by backward traversal.

    Returns list of paths, each path is a list of node keys from source to target.
    """
    paths: list[list[int]] = []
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
        if len(current_path) > 1:
            all_paths.append(list(current_path))
        return

    for pred in predecessors:
        if pred not in current_path:
            current_path.append(pred)
            _backward_dfs(graph, pred, current_path, all_paths, max_depth)
            current_path.pop()


def find_forward_paths(
    graph: nx.DiGraph, source_node: int, max_depth: int = 10
) -> list[list[int]]:
    """Find all paths from a source node to sink nodes by forward traversal.

    Used by FMEA for fault impact analysis.
    """
    paths: list[list[int]] = []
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
