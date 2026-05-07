"""Tests that the bundled CSV examples ingest with their respective presets."""

from __future__ import annotations

from pathlib import Path

from circadian_workbench.log_parser import parse_csv, parse_manual


REPO_ROOT = Path(__file__).resolve().parents[1]
CSV_DIR = REPO_ROOT / "fixtures" / "csv_examples"


def test_oura_csv_ingests():
    text = (CSV_DIR / "sample-oura.csv").read_text(encoding="utf-8")
    nights = parse_csv(text, "OURA")
    assert len(nights) == 7
    assert nights[0].sleep_onset == "23:30"


def test_whoop_csv_ingests():
    text = (CSV_DIR / "sample-whoop.csv").read_text(encoding="utf-8")
    nights = parse_csv(text, "WHOOP")
    assert len(nights) == 7


def test_garmin_csv_ingests():
    text = (CSV_DIR / "sample-garmin.csv").read_text(encoding="utf-8")
    nights = parse_csv(text, "GARMIN")
    assert len(nights) == 7


def test_fitbit_csv_ingests():
    text = (CSV_DIR / "sample-fitbit.csv").read_text(encoding="utf-8")
    nights = parse_csv(text, "FITBIT")
    assert len(nights) == 7


def test_apple_csv_ingests():
    text = (CSV_DIR / "sample-apple.csv").read_text(encoding="utf-8")
    nights = parse_csv(text, "APPLE")
    assert len(nights) == 7


def test_manual_log_ingests():
    text = (CSV_DIR / "sample-manual.txt").read_text(encoding="utf-8")
    nights = parse_manual(text)
    assert len(nights) == 7
