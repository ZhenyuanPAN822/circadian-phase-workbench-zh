"""Dataclasses for the circadian phase pipeline."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SleepNight:
    date: str
    sleep_onset: str
    sleep_end: str
    awake_minutes: int = 0


@dataclass(frozen=True)
class ChronotypeProfile:
    meq_score: float
    breakdown: tuple = ()


@dataclass(frozen=True)
class LightBlock:
    date: str
    bright_blocks: tuple = ()
    avoid_blocks: tuple = ()


@dataclass(frozen=True)
class PhaseEstimate:
    dlmo_hours_since_midnight: float
    confidence: str
    standard_error_hours: float


@dataclass(frozen=True)
class ProtocolDay:
    date: str
    bright_blocks: tuple
    avoid_blocks: tuple
    rationale: str
    confidence: str


@dataclass(frozen=True)
class ProtocolOutput:
    use_case: str
    phase_estimate: PhaseEstimate
    misalignment_direction: str
    misalignment_magnitude_hours: float
    days: tuple
    citations: tuple
    warnings: tuple
    integration_stable: bool = True

    def to_dict(self):
        return {
            "version": "0.1.0",
            "use_case": self.use_case,
            "phase_estimate": {
                "dlmo_hours_since_midnight": self.phase_estimate.dlmo_hours_since_midnight,
                "confidence": self.phase_estimate.confidence,
                "standard_error_hours": self.phase_estimate.standard_error_hours,
            },
            "misalignment": {
                "direction": self.misalignment_direction,
                "magnitude_hours": self.misalignment_magnitude_hours,
            },
            "days": [
                {
                    "date": d.date,
                    "bright_blocks": list(d.bright_blocks),
                    "avoid_blocks": list(d.avoid_blocks),
                    "rationale": d.rationale,
                    "confidence": d.confidence,
                }
                for d in self.days
            ],
            "citations": list(self.citations),
            "warnings": list(self.warnings),
            "integration_stable": self.integration_stable,
        }
