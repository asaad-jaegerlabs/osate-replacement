"""Flow latency analysis.

Finds end-to-end paths, sums processing delays, and checks
against @latencyBudget annotations.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import networkx as nx
import syside

from sysml2_safety.inference.flow_paths import find_end_to_end_paths, compute_path_latency
from sysml2_safety.model.queries import get_metadata, find_parts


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
    """Find @latencyBudget metadata on parts in the model."""
    for part in find_parts(model):
        meta = get_metadata(part, "latencyBudget")
        if meta and "maxLatency_ms" in meta:
            try:
                return float(meta["maxLatency_ms"])
            except (ValueError, TypeError):
                pass
    return None
