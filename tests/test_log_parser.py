"""Tests for log parser."""

from __future__ import annotations

from circadian_workbench.log_parser import parse_csv, parse_manual, mid_sleep_hours, average_mid_sleep
from circadian_workbench.models import SleepNight


def test_parse_manual_basic():
    text = """
2026-04-25 23:30 07:30
2026-04-26 23:45 07:15
"""
    nights = parse_manual(text)
    assert len(nights) == 2
    assert nights[0].sleep_onset == "23:30"
    assert nights[1].date == "2026-04-26"


def test_parse_manual_skips_invalid_lines():
    text = """
# comment
not-a-date 99:99 88:88
2026-04-25 23:30 07:30
short
2026-04-26 abc def
"""
    nights = parse_manual(text)
    assert len(nights) == 1


def test_parse_csv_oura():
    csv_text = "date,bedtime_start,bedtime_end\n2026-04-25,2026-04-25T23:30:00+00:00,2026-04-26T07:30:00+00:00\n"
    nights = parse_csv(csv_text, "OURA")
    assert len(nights) == 1
    assert nights[0].sleep_onset == "23:30"


def test_mid_sleep_hours_late_evening_to_morning():
    n = SleepNight(date="2026-04-25", sleep_onset="23:00", sleep_end="07:00")
    mid = mid_sleep_hours(n)
    # mid-sleep should be ~3:00 in HSM
    assert 2.9 < mid < 3.1


def test_average_mid_sleep_empty():
    assert average_mid_sleep(()) is None
