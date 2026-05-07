# Personal Circadian Phase Workbench

English | [中文](README.zh-CN.md)

A local-first practice desk that takes a 7-day sleep log + chronotype quiz + planned light schedule, then turns it into a circadian phase estimate, misalignment report, and a multi-day timed light/dark protocol — with citations to published research.

- Bring your own sleep log: Oura, Whoop, Garmin, Fitbit, Apple Health CSV, or hand-typed.
- 5 question MEQ-19 short chronotype quiz, with default-fill.
- Output: per-hour multi-day light protocol with rationale and confidence label.
- Export Markdown or JSON.

```bash
python app.py
# open http://127.0.0.1:8779
```

## Problem

Adults who care about their schedule — shift workers, jet-lag travelers, chronotype-aware self-optimizers — already track their sleep with apps like Oura, Whoop, Garmin, Fitbit, or Apple Health. The trackers tell them they slept "78 out of 100" or that they had "low recovery". They do not say: "your circadian phase is delayed 2.3 hours; here is the seven-day light protocol that pulls it back". That gap is the problem this tool addresses.

## Why Existing Approaches Are Not Enough

Mobile apps in this space are paid, closed, and do not export the protocol as JSON. Generic jet-lag calculators give one-line advice without phase math. Sleep-tracker dashboards stop at score; they do not generate protocol. Research-grade Python notebooks exist on GitHub for circadian oscillator simulation, but they are not packaged for a non-developer to install, drop in their tracker CSV, and walk away with a printable protocol.

## Why This Is Useful

This workbench computes circadian phase using validated published research (Burgess 2003 DLMO regression and Forger Jewett Kronauer 1999 oscillator), generates a per-hour multi-day light/dark protocol grounded in the phase response curve (Khalsa 2003), and labels every output with a confidence band. It runs locally; it does not upload your sleep log; it does not require an account. The protocol is exportable as Markdown or JSON for review.

## What This Project Does

7-day sleep log + chronotype quiz + planned light schedule -> mid-sleep timing -> DLMO estimate -> Kronauer L+P forward simulation -> phase delta vs target -> per-day light/avoid bars + rationale + citations.

The V1 workflow supports:

- Tracker CSV ingestion (Oura, Whoop, Garmin, Fitbit, Apple Health) plus manual log fallback
- MEQ-19 short chronotype quiz with default-fill
- DLMO estimation with confidence band
- Kronauer L+P circadian oscillator forward simulation (RK4)
- Light protocol generation per the phase response curve (1h/day max shift)
- 7-day SVG timeline with bright-light and avoid-light bars
- Markdown and JSON export with citations
- CLI mode for power users

## Key Features

- **Citation-grounded**: every protocol output includes peer-reviewed source citations.
- **Local-first**: nothing is uploaded; the app runs on your machine.
- **Honest uncertainty**: every metric has a HIGH / MEDIUM / LOW confidence label, with the cause shown when reduced.
- **Multi-tracker**: 5 vendor presets plus manual log fallback.
- **Domain-specific UI**: per-hour timeline grid with phase response curve bars, not a generic chart.
- **Pure stdlib**: zero runtime dependencies; one `python app.py` start.

## Demo / Screenshots

Screenshot/GIF will be added before public launch. The local app shows a use case selector, a tracker preset dropdown, an MEQ-19 quiz form, a 7-day SVG timeline, a per-day protocol table, citations, and Markdown / JSON export buttons.

## Quick Start

```bash
python app.py
```

Then open `http://127.0.0.1:8779`, pick a use case ("Analyze my week" / "Plan a shift change" / "Plan a trip" / "Prepare for DST"), paste a sample manual log such as:

```
2026-04-25 23:30 07:30
2026-04-26 23:45 07:15
2026-04-27 23:15 07:45
2026-04-28 00:00 08:00
2026-04-29 23:30 07:30
2026-04-30 23:50 07:20
2026-05-01 23:35 07:35
```

Fill the MEQ-19 quiz, click **Compute protocol**, and view the multi-day light protocol.

For a no-input demo, run:

```bash
python scripts/smoke_test.py
```

This runs the pipeline against all 16 bundled fixtures and writes a sample export to `sample_outputs/sample-protocol.md`.

## CLI Mode

```bash
python app.py --cli --use-case analyze_week --log mylog.txt --tracker MANUAL --out protocol.md
```

CLI flags:

- `--use-case {analyze_week, pre_shift, pre_trip, pre_dst}`
- `--log path/to/log` — sleep log file (CSV or manual format)
- `--tracker {OURA, WHOOP, GARMIN, FITBIT, APPLE, MANUAL}`
- `--quiz path/to/quiz.json` — MEQ-19 short answers (optional; defaults to intermediate)
- `--latitude 40.0`
- `--shift-direction {delay, advance}` (for `pre_shift`)
- `--tz-delta-hours 6.0` (for `pre_trip`)
- `--spring-forward` (for `pre_dst`)
- `--format {markdown, json}`
- `--out path/to/output`

## Example Input / Output

Example input: average adult, intermediate chronotype, 7-night log.

Example output (extract):

```
Use case: Analyze your week
DLMO ~20:28 (confidence: HIGH, SE +/-1.05 h)
Misalignment: NONE 0.0 h

| Date       | Bright light | Avoid light | Rationale | Confidence |
|------------|--------------|-------------|-----------|------------|
| 2026-05-02 | 05:58-13:58  | 18:58-20:58 | Day 1 ... | HIGH       |
| 2026-05-03 | 05:58-13:58  | 18:58-20:58 | Day 2 ... | HIGH       |
| ...
```

## Use Cases

- **Analyze my week** — see your current circadian phase + a low-effort baseline protocol.
- **Plan a shift change** — five-day pre-shift phase-shift plan before flipping into nights.
- **Plan a trip** — pre-departure plus post-arrival plan for an east-bound or west-bound trip.
- **Prepare for DST** — seven-day gradual shift before spring-forward or fall-back.
- **Manual log fallback** — if you have no tracker, hand-type a log.
- **Re-run after attempt** — upload a new log; reuse your saved chronotype.
- **Export** — Markdown or JSON with citations and warnings.

## How It Works

```
Sleep log + Chronotype quiz + Light plan
        |
        v
Parse log -> mid-sleep timing per day
        |
        v
DLMO estimate via Burgess 2003 regression
(reports +/-1.5h SE; confidence label)
        |
        v
Kronauer L+P oscillator forward integration (RK4 0.05h)
under user's planned light schedule
(Forger Jewett Kronauer 1999)
        |
        v
Phase delta vs target -> ADVANCE / DELAY / NONE
        |
        v
Light protocol generator (1h/day max shift)
based on the phase response curve (Khalsa 2003)
        |
        v
SVG 7-day timeline + per-day table + Markdown/JSON export
```

## Project Structure

```
repo/
  app.py                      # HTTP server + CLI
  circadian_workbench/        # core package (pure stdlib)
    models.py                 # frozen dataclasses
    log_parser.py             # tracker presets + manual log
    chronotype.py             # MEQ-19 short scoring
    dlmo_estimator.py         # Burgess 2003 regression
    oscillator.py             # Kronauer L+P RK4
    protocol_generator.py     # advance/delay rules
    pipeline.py               # orchestrator
    svg_renderer.py           # 7-day timeline SVG
    exporter.py               # Markdown + JSON
    presets.py                # tracker preset table
    light_plan.py             # default sunrise/sunset
  fixtures/                   # 16 bundled fixtures + 5 CSV examples
  static/                     # CSS (inline in app.py)
  scripts/smoke_test.py
  tests/                      # ~40 tests
```

## Roadmap

- V1.0 (now): pure-stdlib local web + CLI, 5 tracker presets, 16 fixtures, bilingual README, citations.
- V1.1 (next): aviation-crew rotation handout, DSWPD self-help template, clinician printable PDF, real-learner sleep-log community PR.
- V2 (later): hosted version with end-to-end encryption + opt-in data retention; Mandarin / Spanish localization; Mandarin-tones-equivalent feature for similar chronobiology adjacencies.

## Limitations

- Validated for healthy adults aged 18-65; outside this range the regression has wider error.
- Sleep stage scoring (REM/NREM) is out of scope; this tool focuses on circadian phase only.
- Not medical advice. For clinical sleep concerns, consult a sleep specialist.
- Real-time tracker API integration is out of V1 scope; you must export your CSV manually.
- The oscillator integration is robust on smooth logs; on extremely irregular logs it reports LOW confidence and warns.

## License

MIT. See LICENSE.

## Citations

- Burgess, H. J. et al. (2003). The relationship between the dim light melatonin onset and sleep on a regular schedule in young healthy adults. J Biol Rhythms, 18, 318-322.
- Roenneberg, T. et al. (2007). Epidemiology of the human circadian clock. Sleep Med Reviews, 11, 429-438.
- Forger, D. B., Jewett, M. E., Kronauer, R. E. (1999). A simpler model of the human circadian pacemaker. J Biol Rhythms, 14, 532-537.
- Khalsa, S. B. S., Jewett, M. E., Cajochen, C., Czeisler, C. A. (2003). A phase response curve to single bright light pulses in human subjects. J Physiol, 549, 945-952.
- Horne, J. A., Ostberg, O. (1976). A self-assessment questionnaire to determine morningness-eveningness in human circadian rhythms. International Journal of Chronobiology, 4, 97-110.
