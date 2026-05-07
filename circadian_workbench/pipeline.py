"""End-to-end pipeline orchestrator."""

from __future__ import annotations

from datetime import datetime, timedelta

from .dlmo_estimator import estimate_dlmo
from .light_plan import build_default_light_plan
from .log_parser import parse_csv, parse_manual
from .models import ChronotypeProfile, ProtocolOutput
from .oscillator import (
    initial_state_from_dlmo,
    integrate,
    light_function_from_blocks,
    predicted_dlmo_from_state,
)
from .protocol_generator import determine_misalignment, generate_protocol


CITATIONS = (
    "Burgess, H. J. et al. (2003). The relationship between the dim light melatonin onset "
    "and sleep on a regular schedule in young healthy adults. J Biol Rhythms, 18, 318-322.",
    "Roenneberg, T. et al. (2007). Epidemiology of the human circadian clock. Sleep Med Reviews, 11, 429-438.",
    "Forger, D. B., Jewett, M. E., Kronauer, R. E. (1999). A simpler model of the human "
    "circadian pacemaker. J Biol Rhythms, 14, 532-537.",
    "Khalsa, S. B. S., Jewett, M. E., Cajochen, C., Czeisler, C. A. (2003). A phase response "
    "curve to single bright light pulses in human subjects. J Physiol, 549, 945-952.",
)


def _today_iso():
    return datetime.now().strftime("%Y-%m-%d")


def _add_days(date_str, n):
    d = datetime.strptime(date_str, "%Y-%m-%d") + timedelta(days=n)
    return d.strftime("%Y-%m-%d")


def _target_dlmo_for_use_case(use_case, current_dlmo, params):
    """Compute target DLMO based on use case parameters."""
    if use_case == "analyze_week":
        return current_dlmo
    if use_case == "pre_shift":
        # User wants to flip; default 8h delay if night-shift, 8h advance if reverse
        direction = params.get("shift_direction", "delay")
        target = current_dlmo + (8.0 if direction == "delay" else -8.0)
        return target % 24
    if use_case == "pre_trip":
        tz_delta_hours = params.get("tz_delta_hours", 0)
        target = current_dlmo + tz_delta_hours
        return target % 24
    if use_case == "pre_dst":
        spring = params.get("spring_forward", True)
        target = current_dlmo + (-1.0 if spring else 1.0)
        return target % 24
    return current_dlmo


def run_pipeline(nights, chronotype, use_case, params=None, light_blocks=None, latitude_deg=40.0):
    """Run full pipeline. Returns ProtocolOutput.

    Args:
        nights: tuple of SleepNight
        chronotype: ChronotypeProfile
        use_case: one of analyze_week/pre_shift/pre_trip/pre_dst
        params: dict of use-case-specific parameters
        light_blocks: optional tuple of LightBlock; defaults built from latitude
        latitude_deg: latitude for default light plan
    """
    if params is None:
        params = {}
    warnings = []
    if not nights:
        warnings.append("No sleep nights provided; using fallback DLMO ~22:00.")
    if len(nights) < 5:
        warnings.append(f"Only {len(nights)} nights provided; confidence reduced.")
    phase = estimate_dlmo(nights, chronotype)

    # Determine protocol days and start date
    protocol_days_count = {"analyze_week": 7, "pre_shift": 5, "pre_trip": 7, "pre_dst": 7}.get(use_case, 7)
    if nights:
        last_date = nights[-1].date
        start_date = _add_days(last_date, 1)
    else:
        start_date = _today_iso()

    # Build light blocks if not provided
    if light_blocks is None or len(light_blocks) == 0:
        light_blocks = build_default_light_plan(start_date, protocol_days_count, latitude_deg)

    # Compute target DLMO and misalignment
    target_dlmo = _target_dlmo_for_use_case(use_case, phase.dlmo_hours_since_midnight, params)
    direction, magnitude = determine_misalignment(phase.dlmo_hours_since_midnight, target_dlmo)

    # Run oscillator forward to verify integration stability
    initial = initial_state_from_dlmo(phase.dlmo_hours_since_midnight)
    light_fn = light_function_from_blocks(light_blocks, start_date)
    final_state, stable, _ = integrate(initial, light_fn, total_hours=protocol_days_count * 24, dt=0.1)
    if not stable:
        warnings.append("Oscillator integration flagged instability; output clipped.")
    predicted_end_dlmo = predicted_dlmo_from_state(final_state)

    # Generate protocol days
    days = generate_protocol(
        start_date=start_date,
        current_dlmo=phase.dlmo_hours_since_midnight,
        direction=direction,
        magnitude_hours=magnitude,
        days=protocol_days_count,
        confidence_label=phase.confidence,
    )

    # Persist warnings about scope
    if chronotype.meq_score < 28 or chronotype.meq_score > 78:
        warnings.append("MEQ outside typical adult range; results conservative.")
    return ProtocolOutput(
        use_case=use_case,
        phase_estimate=phase,
        misalignment_direction=direction,
        misalignment_magnitude_hours=round(magnitude, 2),
        days=days,
        citations=CITATIONS,
        warnings=tuple(warnings),
        integration_stable=stable,
    )


def parse_log_text(text, tracker_key):
    if tracker_key.upper() == "MANUAL":
        return parse_manual(text)
    return parse_csv(text, tracker_key)
