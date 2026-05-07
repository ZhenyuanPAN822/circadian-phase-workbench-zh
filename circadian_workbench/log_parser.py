"""Sleep log parser supporting tracker CSV presets and manual log."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timedelta

from .models import SleepNight
from .presets import get_preset


def parse_csv(text, preset_key):
    preset = get_preset(preset_key)
    reader = csv.DictReader(io.StringIO(text))
    nights = []
    for row in reader:
        if not row:
            continue
        date_raw = row.get(preset.date_column, "").strip()
        onset_raw = row.get(preset.onset_column, "").strip()
        end_raw = row.get(preset.end_column, "").strip()
        if not (date_raw and onset_raw and end_raw):
            continue
        date_str, onset_hhmm = _parse_iso(onset_raw, preset.time_format, fallback_date=date_raw)
        _, end_hhmm = _parse_iso(end_raw, preset.time_format, fallback_date=date_raw)
        if not date_str:
            date_str = date_raw[:10] if len(date_raw) >= 10 else date_raw
        nights.append(SleepNight(
            date=date_str,
            sleep_onset=onset_hhmm,
            sleep_end=end_hhmm,
        ))
    return tuple(nights)


def parse_manual(text):
    """Parse manual log textarea: lines `YYYY-MM-DD HH:MM HH:MM`."""
    nights = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 3:
            continue
        date_str, onset, end = parts[0], parts[1], parts[2]
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            continue
        if not _valid_hhmm(onset) or not _valid_hhmm(end):
            continue
        nights.append(SleepNight(
            date=date_str,
            sleep_onset=onset,
            sleep_end=end,
        ))
    return tuple(nights)


def _parse_iso(raw, time_format, fallback_date):
    if time_format == "iso":
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            date_str = dt.strftime("%Y-%m-%d")
            hhmm = dt.strftime("%H:%M")
            return date_str, hhmm
        except ValueError:
            pass
    if time_format == "hhmm":
        if _valid_hhmm(raw):
            return fallback_date[:10], raw
    if " " in raw:
        parts = raw.split()
        date_str = parts[0]
        hhmm = parts[1] if len(parts) > 1 else "00:00"
        if _valid_hhmm(hhmm):
            return date_str, hhmm
    return fallback_date[:10], "00:00"


def _valid_hhmm(s):
    if len(s) != 5 or s[2] != ":":
        return False
    try:
        h = int(s[:2])
        m = int(s[3:])
    except ValueError:
        return False
    return 0 <= h < 24 and 0 <= m < 60


def mid_sleep_hours(night):
    """Return mid-sleep hour-since-midnight for the wake date."""
    onset_h, onset_m = int(night.sleep_onset[:2]), int(night.sleep_onset[3:])
    end_h, end_m = int(night.sleep_end[:2]), int(night.sleep_end[3:])
    onset_minutes = onset_h * 60 + onset_m
    end_minutes = end_h * 60 + end_m
    if onset_minutes >= 12 * 60:
        onset_minutes -= 24 * 60
    duration = end_minutes - onset_minutes
    if duration <= 0:
        duration += 24 * 60
    mid_minutes = (onset_minutes + duration / 2) % (24 * 60)
    return mid_minutes / 60.0


def average_mid_sleep(nights):
    if not nights:
        return None
    return sum(mid_sleep_hours(n) for n in nights) / len(nights)
