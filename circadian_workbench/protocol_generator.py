"""Light protocol generator: maps phase delta to per-day bright/avoid schedule.

Reference: Khalsa, S. B. S., Jewett, M. E., Cajochen, C., and Czeisler, C. A. (2003).
A phase response curve to single bright light pulses in human subjects. J Physiol, 549, 945-952.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from .models import ProtocolDay


MAX_DAILY_SHIFT_HOURS = 1.0


def determine_misalignment(current_dlmo, target_dlmo):
    """Return (direction, magnitude_hours)."""
    delta = target_dlmo - current_dlmo
    if delta > 12:
        delta -= 24
    if delta < -12:
        delta += 24
    if abs(delta) < 0.25:
        return "NONE", 0.0
    if delta > 0:
        return "DELAY", delta
    return "ADVANCE", -delta


def generate_protocol(start_date, current_dlmo, direction, magnitude_hours, days, confidence_label):
    """Generate per-day protocol days.

    For ADVANCE: bright light in the morning (post-DLMO+1h to +3h), avoid light evening pre-DLMO.
    For DELAY: bright light in the evening (pre-DLMO -3h to -1h), avoid light early morning.
    For NONE: minimal-adjustment protocol with default daylight bright + pre-bedtime avoid.
    """
    base = datetime.strptime(start_date, "%Y-%m-%d")
    out = []
    remaining = magnitude_hours
    cumulative_shift = 0.0
    for i in range(days):
        d = base + timedelta(days=i)
        date_str = d.strftime("%Y-%m-%d")
        shift_today = min(MAX_DAILY_SHIFT_HOURS, max(0.0, remaining))
        cumulative_shift += shift_today
        remaining = max(0.0, remaining - MAX_DAILY_SHIFT_HOURS)
        if direction == "ADVANCE":
            # Bright light shortly after biological wake (DLMO + ~7-9h) advances phase (Khalsa 2003).
            bright_start_h = (current_dlmo + 7.0 - cumulative_shift) % 24
            bright_end_h = (bright_start_h + 2.0) % 24
            # Avoid light pre-DLMO (DLMO -2h to DLMO) prevents phase delay.
            avoid_start_h = (current_dlmo - 2.0 - cumulative_shift) % 24
            avoid_end_h = (current_dlmo + 0.5 - cumulative_shift) % 24
            rationale = (
                f"第 {i+1} 天:将相位提前 {shift_today:.1f} 小时。"
                f"在 {_h_str(bright_start_h)}(DLMO 后 7 小时)接受亮光以提前相位(Khalsa 2003)。"
                f"在 {_h_str(avoid_start_h)}(DLMO 之前)避光,防止相位继续推迟。"
            )
        elif direction == "DELAY":
            # Bright light pre-DLMO (DLMO -2h to DLMO+1h) delays phase (Khalsa 2003).
            bright_start_h = (current_dlmo - 2.0 + cumulative_shift) % 24
            bright_end_h = (bright_start_h + 2.0) % 24
            # Avoid light shortly after biological wake (DLMO + ~7h) prevents phase advance.
            avoid_start_h = (current_dlmo + 7.0 + cumulative_shift) % 24
            avoid_end_h = (current_dlmo + 9.0 + cumulative_shift) % 24
            rationale = (
                f"第 {i+1} 天:将相位推迟 {shift_today:.1f} 小时。"
                f"在 {_h_str(bright_start_h)}(DLMO 之前)接受亮光以推迟相位(Khalsa 2003)。"
                f"在 {_h_str(avoid_start_h)}(DLMO 后 7 小时)避光,防止相位过早提前。"
            )
        else:
            # Minimal-adjustment: daylight bright (DLMO + 9h to DLMO + 17h roughly = morning to mid-afternoon).
            bright_start_h = (current_dlmo + 9.5) % 24
            bright_end_h = (current_dlmo + 17.5) % 24
            # Avoid light around DLMO band (DLMO -1.5h to DLMO + 0.5h).
            avoid_start_h = (current_dlmo - 1.5) % 24
            avoid_end_h = (current_dlmo + 0.5) % 24
            rationale = (
                f"第 {i+1} 天:无需大幅调整。"
                f"白天接受亮光({_h_str(bright_start_h)}-{_h_str(bright_end_h)}),"
                f"睡前在 DLMO 附近避光(Burgess 2003)。"
            )
        out.append(ProtocolDay(
            date=date_str,
            bright_blocks=((_h_str(bright_start_h), _h_str(bright_end_h)),),
            avoid_blocks=((_h_str(avoid_start_h), _h_str(avoid_end_h)),),
            rationale=rationale,
            confidence=confidence_label,
        ))
    return tuple(out)


def _h_str(h):
    h_int = int(h) % 24
    m_int = int((h - int(h)) * 60)
    if m_int >= 60:
        h_int = (h_int + 1) % 24
        m_int -= 60
    return f"{h_int:02d}:{m_int:02d}"
