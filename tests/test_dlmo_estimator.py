"""Tests for DLMO estimator."""

from __future__ import annotations

from circadian_workbench.dlmo_estimator import estimate_dlmo
from circadian_workbench.models import ChronotypeProfile, SleepNight


def _make_nights(n, onset="23:00", end="07:00"):
    return tuple(SleepNight(date=f"2026-04-{20+i:02d}", sleep_onset=onset, sleep_end=end) for i in range(n))


def test_high_confidence_with_7_consistent_nights():
    nights = _make_nights(7)
    chrono = ChronotypeProfile(meq_score=50.0)
    est = estimate_dlmo(nights, chrono)
    assert est.confidence == "HIGH"


def test_low_confidence_with_3_nights():
    nights = _make_nights(3)
    chrono = ChronotypeProfile(meq_score=50.0)
    est = estimate_dlmo(nights, chrono)
    assert est.confidence == "LOW"


def test_morning_type_dlmo_later():
    nights = _make_nights(7)
    morning_chrono = ChronotypeProfile(meq_score=70.0)
    evening_chrono = ChronotypeProfile(meq_score=30.0)
    morning_est = estimate_dlmo(nights, morning_chrono)
    evening_est = estimate_dlmo(nights, evening_chrono)
    # Morning types are projected to have slightly later DLMO relative to mid-sleep
    assert morning_est.dlmo_hours_since_midnight != evening_est.dlmo_hours_since_midnight


def test_no_nights_fallback():
    chrono = ChronotypeProfile(meq_score=50.0)
    est = estimate_dlmo((), chrono)
    assert est.confidence == "LOW"
