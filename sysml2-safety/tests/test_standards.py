"""Tests for standards classification modules."""

from sysml2_safety.standards.severity import Severity, parse_severity
from sysml2_safety.standards.dal import derive_dal, DAL
from sysml2_safety.standards.risk_matrix import assess_risk, RiskLevel


def test_parse_severity():
    assert parse_severity("Catastrophic") == Severity.CATASTROPHIC
    assert parse_severity("Hazardous") == Severity.HAZARDOUS
    assert parse_severity("Major") == Severity.MAJOR
    assert parse_severity("Minor") == Severity.MINOR
    assert parse_severity("No Safety Effect") == Severity.NO_SAFETY_EFFECT


def test_derive_dal():
    assert derive_dal(Severity.CATASTROPHIC) == DAL.A
    assert derive_dal(Severity.HAZARDOUS) == DAL.B
    assert derive_dal(Severity.MAJOR) == DAL.C
    assert derive_dal(Severity.MINOR) == DAL.D
    assert derive_dal(Severity.NO_SAFETY_EFFECT) == DAL.E


def test_risk_matrix():
    result = assess_risk("Catastrophic", "Extremely Improbable")
    assert result.level == RiskLevel.ACCEPTABLE
    assert result.risk_index is not None

    result = assess_risk("Catastrophic", "Frequent")
    assert result.level == RiskLevel.UNACCEPTABLE
