# display-calibration-skill

An **Agent Skill** (open Agent Skills format) plus a small Python toolkit for
closed-loop monitor calibration: show test patches, measure, adjust monitor
settings and/or a GPU LUT, repeat until the target is met, then verify and report.

Platform: **Windows 10/11 first**. Python 3.11+.

## Features

- Simulator with virtual display/sensor and a coordinate-descent optimizer.
- ArgyllCMS adapter (Tier 2 reference sensor) — invoked as an external tool, not vendored.
- DDC/CI safety layer: whitelist/blacklist of VCP codes, backup/restore, retries.
- Win32 and ControlMyMonitor DDC/CI backends.
- Camera capture pipeline (folder-watch), ROI measurement, flat-field, matrix fit.
- Verification metrics (dE2000 and friends) and Markdown/JSON reports.
- Agent Skill definition validated with `skills-ref`.

## Sensor tiers

| Tier | Name | What it can claim | Uncertainty |
|---|---|---|---|
| 2 | REFERENCE | Hardware colorimeter/spectro via ArgyllCMS: absolute luminance, CCT/Duv, gamma, dE2000 | Instrument spec (typically <1 dE on a good colorimeter) |
| 1 | CAMERA+REFERENCE | Phone camera fitted once against >=24 reference patches | Explicit fitted uncertainty, wider than Tier 2 |
| 0 | CAMERA ONLY | Relative: grey neutrality, tonal separation, black crush/clip, banding, uniformity trend | "visually improved, not measured-accurate" |

Tier 0/1 never report absolute luminance, gamut/primaries accuracy, or absolute dE.

## Accuracy honesty

Every report states the sensor tier and its realistic uncertainty. Absolute dE is
only claimed when a reference-grade instrument (Tier 2) produced it.

## Installation

```bash
pip install -e .   # or: uv sync
```

Optional external tools:

- ArgyllCMS (Tier 2): https://argyllcms.com/downloadwin.html — add `bin` to PATH.
- ControlMyMonitor (DDC/CI): https://www.nirsoft.net/utils/control_my_monitor.html —
  place `ControlMyMonitor.exe` on PATH.

CLI entry point: `dcal --help`.

## Usage

```bash
dcal sim            # run the simulator
dcal argyll-detect  # detect ArgyllCMS tools
dcal verify-sim     # verification metrics on simulated data
```

## Testing

```bash
pytest
ruff check .
mypy src
```

## Project layout

- `src/dcal/` — Python toolkit
- `skills/display-calibration/` — Agent Skill (SKILL.md + references)
- `tests/` — unit tests

## Limitations

- v1 is SDR-only.
- Real-hardware paths are partially verified; see README status notes.
- Laptop panels usually have no DDC/CI: software-only (LUT) mode.
- No absolute accuracy claims for camera-only (Tier 0) runs.

## License

MIT. ArgyllCMS (AGPL) is called as an external executable and is NOT vendored.
EOF
echo done