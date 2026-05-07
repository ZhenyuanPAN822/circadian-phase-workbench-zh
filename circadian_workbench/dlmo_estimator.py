"""DLMO estimation from chronotype + 7-day mid-sleep timing.

Reference: Burgess, H. J., Savic, N., Sletten, T., Roach, G., Gilbert, S. S., and Dawson, D.
(2003). The relationship between the dim light melatonin onset and sleep on a regular schedule
in young healthy adults. J Biol Rhythms, 18, 318-322.

Simplified linear regression using chronotype + average mid-sleep.
"""

from __future__ import annotations

import statistics

from .log_parser import mid_sleep_hours, average_mid_sleep
from .models import PhaseEstimate


# Coefficients calibrated to literature consensus:
# DLMO is typically ~7 hours before mid-sleep for healthy adults; chronotype shifts it slightly.
# Burgess 2003 found mid-sleep on regular schedule predicts DLMO with ~+/-1.5h error.

ALPHA = -7.0  # base offset: mid-sleep - 7h = approx DLMO
BETA_MEQ = 0.04  # per MEQ point, morning types have slightly later DLMO relative to mid-sleep
SE_BASELINE_HOURS = 1.5


def estimate_dlmo(nights, chronotype):
    """Estimate DLMO hours since midnight from sleep nights and chronotype.

    Returns PhaseEstimate with confidence label per data quality.
    """
    if not nights:
        return PhaseEstimate(
            dlmo_hours_since_midnight=22.0,
            confidence="LOW",
            standard_error_hours=3.0,
        )
    avg_mid = average_mid_sleep(nights)
    # Variance in mid-sleep across nights affects confidence
    if len(nights) >= 2:
        mids = [mid_sleep_hours(n) for n in nights]
        stdev_h = statistics.stdev(mids)
    else:
        stdev_h = 0.0

    # Simple regression: DLMO = avg_mid + ALPHA + BETA_MEQ * (meq - 50)
    dlmo = avg_mid + ALPHA + BETA_MEQ * (chronotype.meq_score - 50.0)
    dlmo = dlmo % 24.0

    # Confidence label
    if len(nights) >= 7 and stdev_h <= 1.0:
        confidence = "HIGH"
        se = SE_BASELINE_HOURS * 0.7
    elif len(nights) >= 5 and stdev_h <= 2.0:
        confidence = "MEDIUM"
        se = SE_BASELINE_HOURS
    else:
        confidence = "LOW"
        se = SE_BASELINE_HOURS * 1.5

    return PhaseEstimate(
        dlmo_hours_since_midnight=round(dlmo, 2),
        confidence=confidence,
        standard_error_hours=round(se, 2),
    )
