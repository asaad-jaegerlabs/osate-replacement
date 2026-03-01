"""Severity classification per MIL-STD-882E and ARP4761."""

from __future__ import annotations

from enum import IntEnum


class Severity(IntEnum):
    CATASTROPHIC = 1
    HAZARDOUS = 2       # ARP4761: "Hazardous/Severe-Major"
    MAJOR = 3
    MINOR = 4
    NO_SAFETY_EFFECT = 5

    @property
    def mil_std_882e_code(self) -> str:
        return {1: "I", 2: "II", 3: "III", 4: "IV"}.get(self.value, "—")

    @property
    def arp4761_label(self) -> str:
        return {
            1: "Catastrophic",
            2: "Hazardous/Severe-Major",
            3: "Major",
            4: "Minor",
            5: "No Safety Effect",
        }[self.value]


_SEVERITY_ALIASES: dict[str, Severity] = {
    "catastrophic": Severity.CATASTROPHIC,
    "hazardous": Severity.HAZARDOUS,
    "hazardous/severe-major": Severity.HAZARDOUS,
    "severe-major": Severity.HAZARDOUS,
    "major": Severity.MAJOR,
    "minor": Severity.MINOR,
    "no safety effect": Severity.NO_SAFETY_EFFECT,
    "no effect": Severity.NO_SAFETY_EFFECT,
    "none": Severity.NO_SAFETY_EFFECT,
}


def parse_severity(text: str) -> Severity:
    key = text.strip().lower()
    if key in _SEVERITY_ALIASES:
        return _SEVERITY_ALIASES[key]
    raise ValueError(f"Unknown severity: {text!r}")
