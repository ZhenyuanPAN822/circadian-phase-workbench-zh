"""MEQ-19 short chronotype quiz scoring.

Reference: Horne, J. A., and Ostberg, O. (1976). A self-assessment questionnaire to determine
morningness-eveningness in human circadian rhythms. International Journal of Chronobiology, 4, 97-110.
"""

from __future__ import annotations

from .models import ChronotypeProfile


SHORT_QUESTIONS = (
    "wake_time_freedom",
    "alertness_first_half_hour",
    "evening_tiredness",
    "best_time_for_hard_work",
    "feel_best_time",
)


SHORT_FORM_WEIGHTS = {
    "wake_time_freedom": (1, 5),
    "alertness_first_half_hour": (1, 4),
    "evening_tiredness": (1, 5),
    "best_time_for_hard_work": (1, 4),
    "feel_best_time": (1, 5),
}


def score_short_form(answers):
    breakdown = []
    raw_total = 0
    for q in SHORT_QUESTIONS:
        lo, hi = SHORT_FORM_WEIGHTS[q]
        answer = answers.get(q)
        if answer is None:
            answer = (lo + hi) // 2
        answer = max(lo, min(hi, answer))
        breakdown.append((q, answer))
        raw_total += answer
    raw_lo = 5
    raw_hi = 23
    meq_score = 16 + (raw_total - raw_lo) * (86 - 16) / (raw_hi - raw_lo)
    return ChronotypeProfile(meq_score=meq_score, breakdown=tuple(breakdown))


def chronotype_label(meq):
    if meq >= 70:
        return "DEFINITELY_MORNING"
    if meq >= 59:
        return "MODERATELY_MORNING"
    if meq >= 42:
        return "INTERMEDIATE"
    if meq >= 31:
        return "MODERATELY_EVENING"
    return "DEFINITELY_EVENING"
