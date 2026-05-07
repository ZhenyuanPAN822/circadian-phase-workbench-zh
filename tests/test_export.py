"""Tests for exporters."""

from __future__ import annotations

import json

from circadian_workbench.exporter import to_json, to_markdown
from circadian_workbench.models import (
    ChronotypeProfile,
    PhaseEstimate,
    ProtocolDay,
    ProtocolOutput,
    SleepNight,
)


def _sample_output():
    pe = PhaseEstimate(dlmo_hours_since_midnight=22.0, confidence="MEDIUM", standard_error_hours=1.5)
    days = (
        ProtocolDay(
            date="2026-04-25",
            bright_blocks=(("08:00", "10:00"),),
            avoid_blocks=(("21:00", "22:30"),),
            rationale="Test rationale.",
            confidence="MEDIUM",
        ),
    )
    return ProtocolOutput(
        use_case="analyze_week",
        phase_estimate=pe,
        misalignment_direction="NONE",
        misalignment_magnitude_hours=0.0,
        days=days,
        citations=("Burgess 2003",),
        warnings=("test warning",),
    )


def test_to_markdown_contains_sections():
    md = to_markdown(_sample_output())
    assert "# 个人昼夜节律相位协议" in md
    assert "当前相位估算" in md
    assert "多日光照协议" in md
    assert "文献引用" in md
    assert "Burgess 2003" in md
    assert "test warning" in md


def test_to_json_roundtrip():
    j = to_json(_sample_output())
    parsed = json.loads(j)
    assert parsed["version"] == "0.1.0"
    assert parsed["use_case"] == "analyze_week"
    assert parsed["misalignment"]["direction"] == "NONE"
    assert parsed["citations"] == ["Burgess 2003"]
