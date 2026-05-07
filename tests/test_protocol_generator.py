"""Tests for protocol generator."""

from __future__ import annotations

from circadian_workbench.protocol_generator import determine_misalignment, generate_protocol


def test_determine_misalignment_none():
    direction, magnitude = determine_misalignment(22.0, 22.0)
    assert direction == "NONE"
    assert magnitude == 0.0


def test_determine_misalignment_advance():
    direction, magnitude = determine_misalignment(22.0, 19.0)
    assert direction == "ADVANCE"
    assert magnitude == 3.0


def test_determine_misalignment_delay():
    direction, magnitude = determine_misalignment(20.0, 23.0)
    assert direction == "DELAY"
    assert magnitude == 3.0


def test_generate_protocol_advance_5_days():
    days = generate_protocol(
        start_date="2026-04-25",
        current_dlmo=22.0,
        direction="ADVANCE",
        magnitude_hours=3.0,
        days=5,
        confidence_label="MEDIUM",
    )
    assert len(days) == 5
    for d in days:
        assert d.bright_blocks
        assert d.avoid_blocks
        assert "shift earlier" in d.rationale or "minimal" in d.rationale


def test_generate_protocol_delay_5_days():
    days = generate_protocol(
        start_date="2026-04-25",
        current_dlmo=22.0,
        direction="DELAY",
        magnitude_hours=2.0,
        days=5,
        confidence_label="MEDIUM",
    )
    assert len(days) == 5
    for d in days:
        assert "shift later" in d.rationale or "minimal" in d.rationale


def test_generate_protocol_none_minimal():
    days = generate_protocol(
        start_date="2026-04-25",
        current_dlmo=22.0,
        direction="NONE",
        magnitude_hours=0.0,
        days=7,
        confidence_label="HIGH",
    )
    assert len(days) == 7
    for d in days:
        assert "minimal" in d.rationale
