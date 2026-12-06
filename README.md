# display-calibration-skill

An **Agent Skill** (open Agent Skills format) plus a small Python toolkit for
closed-loop monitor calibration: show test patches, measure, adjust monitor
settings and/or a GPU LUT, repeat until the target is met, then verify and report.

Platform: **Windows 10/11 first**. Python 3.11+.

## Project status

| Milestone | What exists | Evidence |
|---|---|---|
| M1 Skeleton | Skill package, CLI, CI, docs | `skills-ref validate` passes; CI runs ruff, mypy, pytest on Windows and Ubuntu |
| M2 Simulator | Virtual display/sensor, DDC latency, rollback, tests | Simulator tests pass; convergence and injected-fault rollback are covered |
| M3 ArgyllCMS | Adapter and command builders | Unit tests only; **not yet tested on hardware** with a real instrument |
| M4 DDC/CI | Win32 + ControlMyMonitor backends, safety layer | Fake-backend tests; **not yet tested on hardware** by this project |
| M5 Camera | Folder-watch and OpenCV webcam capture, ROI, matrix fit | Synthetic-image tests; **not yet tested on hardware** |
| M6 LUT/verify/report | ICC/vcgt helpers, verification metrics, reports | Simulator tests; Windows profile loading **not yet tested on hardware** |
| M7 Docs | References and troubleshooting | In progress; needs real-hardware runs |

"Not yet tested on hardware" means exactly that. Do not remove the label based on
a one-off smoke test: a reproducible run with the documented commands is required.

## Features

- Simulator with virtual display/sensor and a coordinate-descent optimizer.
- ArgyllCMS adapter (Tier 2 reference sensor) — invoked as an external tool, not vendored.
- DDC/CI safety layer: whitelist/blacklist of VCP codes, backup/restore, retries.
- Win32 and ControlMyMonitor DDC/CI backends.
- Camera capture pipeline (folder-watch and OpenCV webcam, including iPhone-as-webcam via Camo), ROI measurement, flat-field, matrix fit.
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
dcal sim                          # run the simulator
dcal sim --ddc-lag-ms 50 --settle-ms 60
dcal argyll-detect                # detect ArgyllCMS tools
dcal verify-sim                   # verification metrics on simulated data
python skills/display-calibration/scripts/check_env.py
python skills/display-calibration/scripts/calibrate_sim.py --help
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

- v1 is SDR-only. HDR must be off; `dcal hdr-check` reports the current mode.
- Hardware paths are **not yet tested on hardware** unless the status table says otherwise.
- Laptop panels usually have no DDC/CI: software-only (LUT) mode.
- No absolute accuracy claims for camera-only (Tier 0) runs.
- Tier 1 cannot be better than the reference instrument used to fit its matrix.
- A 1D LUT cannot fix gamut or primary errors; it only corrects per-channel tone response.
- DDC/CI is slow and not universally implemented; a monitor may accept a write and
  still ignore it. Every write must be read back.

## What this cannot do

- Turn a camera into a reference colorimeter. Tier 0 reports are relative only.
- Guarantee identical results across GPU drivers, Windows versions or HDR modes.
- Calibrate a display that exposes no usable controls and whose GPU LUT cannot be loaded.
- Replace a hardware colorimeter for colour-critical work.

## License

MIT. ArgyllCMS (AGPL) is called as an external executable and is NOT vendored.
