"""Smoke test: run pipeline on all bundled fixtures and report a summary."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main():
    repo_root = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(repo_root))
    from circadian_workbench.chronotype import score_short_form
    from circadian_workbench.exporter import to_json, to_markdown
    from circadian_workbench.models import SleepNight
    from circadian_workbench.pipeline import run_pipeline

    fixtures_dir = repo_root / "fixtures"
    output_dir = repo_root / "sample_outputs"
    output_dir.mkdir(parents=True, exist_ok=True)

    fixture_files = sorted(p for p in fixtures_dir.glob("FX-*.json"))

    summary = {
        "fixtures_analyzed": 0,
        "edge_fixtures_warned": 0,
        "exports_generated": 0,
        "by_id": {},
    }

    for fp in fixture_files:
        data = json.loads(fp.read_text(encoding="utf-8"))
        nights = tuple(SleepNight(**n) for n in data["log"])
        chronotype = score_short_form(data["chronotype"])
        params = data.get("params", {})
        use_case = data.get("use_case", "analyze_week")
        output = run_pipeline(
            nights=nights,
            chronotype=chronotype,
            use_case=use_case,
            params=params,
            latitude_deg=40.0,
        )
        summary["fixtures_analyzed"] += 1
        if output.warnings:
            summary["edge_fixtures_warned"] += 1
        summary["by_id"][data["id"]] = {
            "name": data["name"],
            "use_case": use_case,
            "dlmo_hours": output.phase_estimate.dlmo_hours_since_midnight,
            "confidence": output.phase_estimate.confidence,
            "direction": output.misalignment_direction,
            "magnitude": output.misalignment_magnitude_hours,
            "days": len(output.days),
            "warnings": list(output.warnings),
            "integration_stable": output.integration_stable,
        }

    # Export samples for inspection
    sample = next((d for d in summary["by_id"].keys() if d == "FX-UC1"), None)
    if sample:
        # rerun for the export
        data = json.loads((fixtures_dir / f"{sample}.json").read_text(encoding="utf-8"))
        nights = tuple(SleepNight(**n) for n in data["log"])
        chronotype = score_short_form(data["chronotype"])
        output = run_pipeline(
            nights=nights,
            chronotype=chronotype,
            use_case=data.get("use_case", "analyze_week"),
            params=data.get("params", {}),
            latitude_deg=40.0,
        )
        (output_dir / "sample-protocol.md").write_text(to_markdown(output), encoding="utf-8")
        (output_dir / "sample-protocol.json").write_text(to_json(output), encoding="utf-8")
        summary["exports_generated"] = 2

    (output_dir / "fixture-report.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "fixtures_analyzed": summary["fixtures_analyzed"],
        "edge_fixtures_warned": summary["edge_fixtures_warned"],
        "exports_generated": summary["exports_generated"],
    }))


if __name__ == "__main__":
    main()
