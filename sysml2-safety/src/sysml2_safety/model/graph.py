"""Build a directed connection graph from SysML v2 model topology.

Nodes = PartUsages (with their attributes, states, metadata).
Edges = ConnectionUsages (with port type info).

This graph is the central data structure for all safety analyses.
"""

from __future__ import annotations

from typing import Any

import networkx as nx
import syside

from sysml2_safety.model.queries import (
    find_parts,
    find_connections,
    find_failure_states,
    get_owning_part_definition,
    get_part_definition_name,
    get_part_attributes,
)


def build_connection_graph(model: syside.Model) -> nx.DiGraph:
    """Build a directed graph from model connections.

    Nodes are PartUsage elements. Edges follow connection direction
    (from source port owner to target port owner).
    """
    graph = nx.DiGraph()

    parts = find_parts(model)
    part_index: dict[int, int] = {}  # id(element) -> node key

    # Build definition-name -> [PartUsage] map for failure mode association
    def_to_usages: dict[str, list] = {}
    for part in parts:
        def_name = get_part_definition_name(part)
        if def_name:
            def_to_usages.setdefault(def_name, []).append(part)

    # Collect failure modes per PartDefinition name
    failure_modes_by_def: dict[str, list[str]] = {}
    for state in find_failure_states(model):
        part_def = get_owning_part_definition(state)
        if part_def and part_def.name:
            failure_modes_by_def.setdefault(part_def.name, []).append(state.name)

    # Add all parts as nodes
    for part in parts:
        node_key = id(part)
        def_name = get_part_definition_name(part)
        failure_modes = failure_modes_by_def.get(def_name, []) if def_name else []
        attrs = get_part_attributes(part)

        graph.add_node(
            node_key,
            name=part.name,
            element=part,
            attributes=attrs,
            failure_modes=failure_modes,
            definition_name=def_name,
        )
        part_index[id(part)] = node_key

    # Add connections as edges
    connections = find_connections(model)
    for conn in connections:
        source_part, target_part = _resolve_connection_ends(conn)
        if source_part is not None and target_part is not None:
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


def _resolve_connection_ends(
    conn: syside.Element,
) -> tuple[Any | None, Any | None]:
    """Resolve a connection's source and target to their owning PartUsages.

    SySide represents `connect adc.dataOut to fc.sensorIn` as:
      connector_ends[0] (source) -> owned_reference_subsetting -> referenced_feature
        -> chaining_features = [PartUsage(adc), PortUsage(dataOut)]
      connector_ends[1] (target) -> owned_reference_subsetting -> referenced_feature
        -> chaining_features = [PartUsage(fc), PortUsage(sensorIn)]

    The first chaining feature is the PartUsage we want.
    """
    source_part = None
    target_part = None

    ends = list(conn.connector_ends)
    if len(ends) >= 2:
        source_part = _extract_part_from_end(ends[0])
        target_part = _extract_part_from_end(ends[1])

    return source_part, target_part


def _extract_part_from_end(end: syside.Element) -> Any | None:
    """Extract the PartUsage from a connector end's feature chaining."""
    ors = end.owned_reference_subsetting
    if ors is None:
        return None

    anon_feature = ors.referenced_feature
    if anon_feature is None:
        return None

    chains = list(anon_feature.chaining_features)
    if chains and isinstance(chains[0], syside.PartUsage):
        return chains[0]

    return None


def find_node_by_name(graph: nx.DiGraph, name: str) -> int | None:
    """Find a node in the graph by its part name."""
    for node, data in graph.nodes(data=True):
        if data.get("name") == name:
            return node
    return None
