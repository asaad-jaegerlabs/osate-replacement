"""Query utilities for extracting safety-relevant elements from SysML v2 models.

Uses SySide Automator API to find parts, connections, hazards, failure states,
and metadata annotations.
"""

from __future__ import annotations

from typing import Any

import syside


def find_parts(model: syside.Model) -> list:
    """Find all PartUsage elements in the model."""
    return list(model.elements(syside.PartUsage, include_subtypes=True))


def find_connections(model: syside.Model) -> list:
    """Find all ConnectionUsage elements in the model."""
    return list(model.elements(syside.ConnectionUsage, include_subtypes=True))


def find_requirements(model: syside.Model) -> list:
    """Find all RequirementUsage elements in the model."""
    return list(model.elements(syside.RequirementUsage, include_subtypes=True))


def find_state_usages(model: syside.Model) -> list:
    """Find all StateUsage elements in the model."""
    return list(model.elements(syside.StateUsage, include_subtypes=True))


def find_hazards(model: syside.Model) -> list:
    """Find all requirements annotated with @hazard metadata."""
    return [req for req in find_requirements(model) if has_metadata(req, "hazard")]


def find_failure_states(model: syside.Model) -> list:
    """Find all states annotated with @failureState metadata."""
    return [s for s in find_state_usages(model) if has_metadata(s, "failureState")]


def has_metadata(element: syside.Element, metadata_name: str) -> bool:
    """Check if an element has a specific metadata annotation."""
    for child in element.owned_elements:
        if isinstance(child, syside.MetadataUsage):
            md = child.metadata_definition
            if md and md.name == metadata_name:
                return True
    return False


def get_metadata(element: syside.Element, metadata_name: str) -> dict[str, Any]:
    """Extract metadata attribute values from an element's annotation.

    Returns a dict of {attribute_name: value} for the named metadata.
    Returns empty dict if metadata not found.
    """
    for child in element.owned_elements:
        if isinstance(child, syside.MetadataUsage):
            md = child.metadata_definition
            if md and md.name == metadata_name:
                result = {}
                compiler = syside.Compiler()
                stdlib = syside.Environment.get_default().lib
                for feat in child.owned_elements:
                    if isinstance(feat, syside.Feature) and feat.name:
                        expr = feat.feature_value_expression
                        if expr:
                            try:
                                value, _ = compiler.evaluate(
                                    expr=expr, stdlib=stdlib
                                )
                                result[feat.name] = _extract_value(value)
                            except Exception:
                                pass
                return result
    return {}


def _extract_value(value: Any) -> Any:
    """Convert a SySide Value to a plain Python value."""
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def get_owning_part_definition(element: syside.Element) -> syside.Element | None:
    """Walk up the ownership chain to find the containing PartDefinition."""
    current = getattr(element, "owner", None)
    while current is not None:
        if isinstance(current, syside.PartDefinition):
            return current
        current = getattr(current, "owner", None)
    return None


def get_owning_part(element: syside.Element) -> syside.Element | None:
    """Walk up the ownership chain to find the containing PartUsage."""
    current = getattr(element, "owner", None)
    while current is not None:
        if isinstance(current, syside.PartUsage):
            return current
        current = getattr(current, "owner", None)
    return None


def get_part_definition_name(part: syside.Element) -> str | None:
    """Get the first PartDefinition name for a PartUsage (for redundancy detection)."""
    if hasattr(part, "definitions"):
        for d in part.definitions:
            if isinstance(d, syside.PartDefinition):
                return d.name
    return None


def get_part_attributes(part: syside.Element) -> dict[str, float]:
    """Extract numeric attribute values from a part (including inherited from definition).

    Uses part.features to get both owned and inherited attributes.
    """
    attrs: dict[str, float] = {}
    compiler = syside.Compiler()
    stdlib = syside.Environment.get_default().lib
    for feat in part.features:
        if isinstance(feat, syside.AttributeUsage) and feat.name:
            expr = feat.feature_value_expression
            if expr:
                try:
                    value, _ = compiler.evaluate(expr=expr, stdlib=stdlib)
                    if isinstance(value, (int, float)):
                        attrs[feat.name] = float(value)
                except Exception:
                    pass
    return attrs
