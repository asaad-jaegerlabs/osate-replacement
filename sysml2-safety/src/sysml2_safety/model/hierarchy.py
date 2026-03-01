"""Part hierarchy traversal and resource budget rollup.

Walks the SysML v2 part containment tree and sums resource attributes
(power, mass, MIPS, RAM, bandwidth) bottom-up, comparing against
parent capacity attributes.
"""

from __future__ import annotations

import networkx as nx
import syside

from sysml2_safety.model.queries import find_parts, get_part_attributes


_CAPACITY_SUFFIX = "Capacity"


def build_hierarchy(model: syside.Model) -> nx.DiGraph:
    """Build a containment tree from PartUsage ownership."""
    tree = nx.DiGraph()
    parts = find_parts(model)

    for part in parts:
        attrs = get_part_attributes(part)
        tree.add_node(id(part), name=part.name, element=part, attributes=attrs)

    for part in parts:
        for child in parts:
            if child is not part and getattr(child, "owner", None) is part:
                tree.add_edge(id(part), id(child))

    return tree


def rollup_resources(hierarchy: nx.DiGraph) -> list[dict]:
    """Compute resource rollups for all parent parts.

    Returns a list of dicts, one per parent part, with resource
    allocation vs capacity.
    """
    results = []

    for node in hierarchy.nodes:
        children = list(hierarchy.successors(node))
        if not children:
            continue

        node_data = hierarchy.nodes[node]
        parent_attrs = node_data["attributes"]

        # Find capacity attributes on parent
        capacities = {
            k.removesuffix("_" + k.split("_")[-1]).removeprefix(
                k.split("_")[0] + "_" if "_" in k else ""
            ): v
            for k, v in parent_attrs.items()
            if _CAPACITY_SUFFIX.lower() in k.lower()
        }

        # Better approach: find attrs ending with "Capacity_<unit>"
        capacities = {}
        for k, v in parent_attrs.items():
            if _CAPACITY_SUFFIX in k:
                # e.g., powerCapacity_watts -> power_watts
                resource_key = k.replace(_CAPACITY_SUFFIX, "")
                capacities[resource_key] = v

        if not capacities:
            continue

        entry = {"name": node_data["name"], "element": node_data["element"]}

        for resource_key, capacity in capacities.items():
            # Sum this resource across children
            allocated = 0.0
            for child in children:
                child_attrs = hierarchy.nodes[child]["attributes"]
                child_val = child_attrs.get(resource_key, 0.0)
                allocated += child_val

            entry[resource_key] = {
                "allocated": allocated,
                "capacity": capacity,
                "utilization_pct": (allocated / capacity * 100) if capacity > 0 else 0,
                "overallocated": allocated > capacity,
            }

        results.append(entry)

    return results
