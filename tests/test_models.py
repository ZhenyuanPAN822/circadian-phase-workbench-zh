"""Tests for dataclasses."""

from __future__ import annotations

from circadian_workbench.models import (
    SleepNight,
    ChronotypeProfile,
    LightBlock,
    PhaseEstimate,
    ProtocolDay,
    ProtocolOutput,
)


def test_sleep_night_frozen():
    n = SleepNight(date="2026-01-01", sleep_onset="23:00", sleep_end="07:00")
    assert n.date == "2026-01-01"


def test_chronotype_profile_default_breakdown():
    c = ChronotypeProfile(meq_score=50.0)
    assert c.breakdown == ()


def test_protocol_output_to_dict_round_trip():
    pe = PhaseEstimate(dlmo_hours_since_midnight=22.0, confidence="MEDIUM", standard_error_hours=1.5)
    day = ProtocolDay(
        date="2026-01-01",
        bright_blocks=(("08:00", "10:00"),),
        avoid_blocks=(("22:00", "23:30"),),
        rationale="test",
        confidence="MEDIUM",
    )
    out = ProtocolOutput(
        use_case="analyze_week",
        phase_estimate=pe,
        misalignment_direction="NONE",
        misalignment_magnitude_hours=0.0,
        days=(day,),
        citations=("c1",),
        warnings=(),
    )
    d = out.to_dict()
    assert d["use_case"] == "analyze_week"
    assert d["misalignment"]["direction"] == "NONE"
    assert d["days"][0]["date"] == "2026-01-01"
    assert d["citations"] == ["c1"]
    assert d["integration_stable"] is True
