"""MIL-STD-882E risk assessment matrix."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from sysml2_safety.standards.severity import parse_severity, Severity


class RiskLevel(Enum):
    UNACCEPTABLE = "Unacceptable"
    UNDESIRABLE = "Undesirable"
    ACCEPTABLE_WITH_REVIEW = "Acceptable with Review"
    ACCEPTABLE = "Acceptable"


class Likelihood(Enum):
    FREQUENT = "A"
    PROBABLE = "B"
    OCCASIONAL = "C"
    REMOTE = "D"
    IMPROBABLE = "E"
    EXTREMELY_IMPROBABLE = "F"  # ARP4761 extension


_LIKELIHOOD_ALIASES: dict[str, Likelihood] = {
    "frequent": Likelihood.FREQUENT,
    "probable": Likelihood.PROBABLE,
    "occasional": Likelihood.OCCASIONAL,
    "remote": Likelihood.REMOTE,
    "improbable": Likelihood.IMPROBABLE,
    "extremely improbable": Likelihood.EXTREMELY_IMPROBABLE,
    "extremely_improbable": Likelihood.EXTREMELY_IMPROBABLE,
}

# MIL-STD-882E Table A-II Risk Assessment Matrix
# Rows: Severity (I-IV), Columns: Likelihood (A-F)
_RISK_MATRIX: dict[tuple[int, str], RiskLevel] = {
    # Severity I (Catastrophic)
    (1, "A"): RiskLevel.UNACCEPTABLE,
    (1, "B"): RiskLevel.UNACCEPTABLE,
    (1, "C"): RiskLevel.UNACCEPTABLE,
    (1, "D"): RiskLevel.UNDESIRABLE,
    (1, "E"): RiskLevel.ACCEPTABLE_WITH_REVIEW,
    (1, "F"): RiskLevel.ACCEPTABLE,
    # Severity II (Hazardous/Critical)
    (2, "A"): RiskLevel.UNACCEPTABLE,
    (2, "B"): RiskLevel.UNACCEPTABLE,
    (2, "C"): RiskLevel.UNDESIRABLE,
    (2, "D"): RiskLevel.UNDESIRABLE,
    (2, "E"): RiskLevel.ACCEPTABLE_WITH_REVIEW,
    (2, "F"): RiskLevel.ACCEPTABLE,
    # Severity III (Major/Marginal)
    (3, "A"): RiskLevel.UNACCEPTABLE,
    (3, "B"): RiskLevel.UNDESIRABLE,
    (3, "C"): RiskLevel.UNDESIRABLE,
    (3, "D"): RiskLevel.ACCEPTABLE_WITH_REVIEW,
    (3, "E"): RiskLevel.ACCEPTABLE,
    (3, "F"): RiskLevel.ACCEPTABLE,
    # Severity IV (Minor/Negligible)
    (4, "A"): RiskLevel.UNDESIRABLE,
    (4, "B"): RiskLevel.ACCEPTABLE_WITH_REVIEW,
    (4, "C"): RiskLevel.ACCEPTABLE_WITH_REVIEW,
    (4, "D"): RiskLevel.ACCEPTABLE,
    (4, "E"): RiskLevel.ACCEPTABLE,
    (4, "F"): RiskLevel.ACCEPTABLE,
}


@dataclass
class RiskAssessment:
    severity: Severity
    likelihood: Likelihood
    level: RiskLevel
    risk_index: str  # e.g. "1A", "2D"


def assess_risk(severity_text: str, likelihood_text: str) -> RiskAssessment:
    severity = parse_severity(severity_text)
    likelihood = _parse_likelihood(likelihood_text)

    sev_code = severity.value if severity.value <= 4 else 4
    risk_level = _RISK_MATRIX.get(
        (sev_code, likelihood.value),
        RiskLevel.ACCEPTABLE,
    )
    risk_index = f"{sev_code}{likelihood.value}"

    return RiskAssessment(
        severity=severity,
        likelihood=likelihood,
        level=risk_level,
        risk_index=risk_index,
    )


def _parse_likelihood(text: str) -> Likelihood:
    key = text.strip().lower()
    if key in _LIKELIHOOD_ALIASES:
        return _LIKELIHOOD_ALIASES[key]
    raise ValueError(f"Unknown likelihood: {text!r}")
