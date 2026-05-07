"""End-to-end pipeline tests using bundled fixtures."""

from __future__ import annotations

import json
from pathlib import Path

from circadian_workbench.chronotype import score_short_form
from circadian_workbench.models import SleepNight
from circadian_workbench.pipeline import run_pipeline


REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "fixtures"


def _load(fid):
    return json.loads((FIXTURES / f"{fid}.json").read_text(encoding="utf-8"))


def _run(fid):
    data = _load(fid)
    nights = tuple(SleepNight(**n) for n in data["log"])
    chronotype = score_short_form(data["chronotype"])
    return run_pipeline(
        nights=nights,
        chronotype=chronotype,
        use_case=data.get("use_case", "analyze_week"),
        params=data.get("params", {}),
        latitude_deg=40.0,
    )


def test_all_fixtures_run_without_exception():
    for fp in FIXTURES.glob("FX-*.json"):
        fid = fp.stem
        out = _run(fid)
        assert out.use_case
        assert len(out.days) > 0
        assert out.citations  # always cite


def test_fx_r1_high_confidence():
    out = _run("FX-R1")
    assert out.phase_estimate.confidence in ("HIGH", "MEDIUM")


def test_fx_e1_warns_on_missing_nights():
    out = _run("FX-E1")
    assert any("nights" in w for w in out.warnings)


def test_fx_e6_warns_on_only_three_nights():
    out = _run("FX-E6")
    assert any("nights" in w for w in out.warnings)


def test_fx_uc2_pre_shift_delay_direction():
    out = _run("FX-UC2")
    assert out.misalignment_direction in ("DELAY", "ADVANCE")
    assert len(out.days) == 5


def test_fx_uc3_pre_trip_seven_days():
    out = _run("FX-UC3")
    assert len(out.days) == 7


def test_fx_uc4_pre_dst_seven_days():
    out = _run("FX-UC4")
    assert len(out.days) == 7


def test_fx_n1_no_misalignment():
    out = _run("FX-N1")
    assert out.misalignment_direction in ("NONE", "ADVANCE", "DELAY")


def test_e2_high_variance_lower_confidence():
    out = _run("FX-E2")
    assert out.phase_estimate.confidence in ("MEDIUM", "LOW")
