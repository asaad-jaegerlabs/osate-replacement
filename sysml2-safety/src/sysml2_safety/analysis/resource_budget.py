"""Resource budget analysis.

Hierarchical rollup of resource attributes (power, mass, MIPS, RAM, bandwidth)
with capacity checking and utilization reporting.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import syside

from sysml2_safety.model.hierarchy import build_hierarchy, rollup_resources


@dataclass
class ResourceEntry:
    resource_name: str
    allocated: float
    capacity: float
    utilization_pct: float
    overallocated: bool


@dataclass
class PartBudget:
    part_name: str
    resources: list[ResourceEntry] = field(default_factory=list)


@dataclass
class ResourceBudgetResult:
    budgets: list[PartBudget] = field(default_factory=list)
    violations: list[tuple[str, str, float, float]] = field(default_factory=list)
    warnings: list[tuple[str, str, float]] = field(default_factory=list)


def run_resource_budget(
    model: syside.Model,
    warn_threshold_pct: float = 80.0,
) -> ResourceBudgetResult:
    """Run resource budget analysis on the model."""
    result = ResourceBudgetResult()

    hierarchy = build_hierarchy(model)
    rollups = rollup_resources(hierarchy)

    for rollup in rollups:
        part_name = rollup["name"]
        part_budget = PartBudget(part_name=part_name)

        for key, value in rollup.items():
            if key in ("name", "element") or not isinstance(value, dict):
                continue

            entry = ResourceEntry(
                resource_name=key,
                allocated=value["allocated"],
                capacity=value["capacity"],
                utilization_pct=value["utilization_pct"],
                overallocated=value["overallocated"],
            )
            part_budget.resources.append(entry)

            if entry.overallocated:
                result.violations.append(
                    (part_name, key, entry.allocated, entry.capacity)
                )
            elif entry.utilization_pct >= warn_threshold_pct:
                result.warnings.append(
                    (part_name, key, entry.utilization_pct)
                )

        result.budgets.append(part_budget)

    return result
