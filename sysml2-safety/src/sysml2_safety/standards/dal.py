"""Design Assurance Level (DAL) per DO-178C/DO-254."""

from __future__ import annotations

from enum import IntEnum

from sysml2_safety.standards.severity import Severity


class DAL(IntEnum):
    A = 1  # Catastrophic
    B = 2  # Hazardous
    C = 3  # Major
    D = 4  # Minor
    E = 5  # No Safety Effect


_SEVERITY_TO_DAL = {
    Severity.CATASTROPHIC: DAL.A,
    Severity.HAZARDOUS: DAL.B,
    Severity.MAJOR: DAL.C,
    Severity.MINOR: DAL.D,
    Severity.NO_SAFETY_EFFECT: DAL.E,
}


def derive_dal(severity: Severity) -> DAL:
    """Derive DAL from severity per ARP4761 -> DO-178C mapping."""
    return _SEVERITY_TO_DAL[severity]


def parse_dal(text: str) -> DAL:
    return DAL[text.strip().upper()]
