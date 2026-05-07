"""Tests for chronotype scoring."""

from __future__ import annotations

from circadian_workbench.chronotype import score_short_form, chronotype_label


def test_extreme_morning():
    answers = {q: 5 for q in ("wake_time_freedom", "evening_tiredness", "feel_best_time")}
    answers.update({"alertness_first_half_hour": 4, "best_time_for_hard_work": 4})
    profile = score_short_form(answers)
    assert profile.meq_score == 86.0
    assert chronotype_label(profile.meq_score) == "DEFINITELY_MORNING"


def test_extreme_evening():
    answers = {q: 1 for q in ("wake_time_freedom", "evening_tiredness", "feel_best_time", "alertness_first_half_hour", "best_time_for_hard_work")}
    profile = score_short_form(answers)
    assert profile.meq_score == 16.0
    assert chronotype_label(profile.meq_score) == "DEFINITELY_EVENING"


def test_intermediate():
    answers = {"wake_time_freedom": 3, "alertness_first_half_hour": 2, "evening_tiredness": 3, "best_time_for_hard_work": 2, "feel_best_time": 3}
    profile = score_short_form(answers)
    assert 35 <= profile.meq_score <= 60
    assert chronotype_label(profile.meq_score) in ("INTERMEDIATE", "MODERATELY_EVENING", "MODERATELY_MORNING")


def test_clamping():
    answers = {"wake_time_freedom": 99, "alertness_first_half_hour": -5}
    profile = score_short_form(answers)
    assert 16 <= profile.meq_score <= 86


def test_missing_defaults():
    profile = score_short_form({})
    # all defaults at midpoint produce intermediate
    assert 30 <= profile.meq_score <= 70
