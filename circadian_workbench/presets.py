"""Tracker CSV presets for column mapping."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TrackerPreset:
    name: str
    date_column: str
    onset_column: str
    end_column: str
    time_format: str
    notes: str = ""


PRESETS = {
    "OURA": TrackerPreset(
        name="Oura Ring",
        date_column="date",
        onset_column="bedtime_start",
        end_column="bedtime_end",
        time_format="iso",
        notes="Oura uses ISO8601 with timezone offset.",
    ),
    "WHOOP": TrackerPreset(
        name="Whoop",
        date_column="cycle_start_date",
        onset_column="sleep_onset",
        end_column="sleep_offset",
        time_format="iso",
    ),
    "GARMIN": TrackerPreset(
        name="Garmin Connect",
        date_column="date",
        onset_column="startTime",
        end_column="endTime",
        time_format="iso",
    ),
    "FITBIT": TrackerPreset(
        name="Fitbit",
        date_column="dateOfSleep",
        onset_column="startTime",
        end_column="endTime",
        time_format="iso",
    ),
    "APPLE": TrackerPreset(
        name="Apple Health",
        date_column="date",
        onset_column="inBedStart",
        end_column="inBedEnd",
        time_format="iso",
    ),
    "MANUAL": TrackerPreset(
        name="Manual",
        date_column="date",
        onset_column="onset",
        end_column="end",
        time_format="hhmm",
        notes="Manual log textarea: YYYY-MM-DD HH:MM HH:MM lines.",
    ),
}


def list_preset_keys():
    return list(PRESETS.keys())


def get_preset(key):
    upper = key.upper()
    if upper not in PRESETS:
        raise ValueError(f"Unknown tracker preset: {key}. Known: {list_preset_keys()}")
    return PRESETS[upper]
