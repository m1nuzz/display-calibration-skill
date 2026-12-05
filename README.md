# display-calibration-skill

An **Agent Skill** (open Agent Skills format) plus a small Python toolkit that lets an
AI agent calibrate a monitor in a closed loop: show test patches -> measure -> adjust
monitor settings and/or a GPU LUT -> repeat until the target is met -> verify and report.

Platform: **Windows 10/11 first**. Python 3.11+.

## Status

Milestones M1 (skeleton) and M2 (simulator) are implemented. Real-hardware paths
(ArgyllCMS, DDC/CI, camera capture) are **not yet tested on hardware** and are labelled
as such throughout. See the "What this cannot do" section.

## Sensor tiers

| Tier | Name | What it can claim | Uncertainty |
|---|---|---|---|
| 2 | REFERENCE | Hardware colorimeter/spectro via ArgyllCMS: absolute luminance, CCT/Duv, gamma, dE2000 | Instrument spec (typically <1 dE on a good colorimeter) |
| 1 | CAMERA+REFERENCE | Phone camera fitted once against >=24 reference patches | Explicit fitted uncertainty, wider than Tier 2 |
| 0 | CAMERA ONLY | Relative: grey neutrality, tonal separation, black crush/clip, banding, uniformity trend | "visually improved, not measured-accurate" |

Tier 0/1 never report absolute luminance, gamut/primaries accuracy, or absolute dE.

## Accuracy honesty

Every report states the sensor tier and its realistic uncertainty. Absolute dE is only
claimed when a reference-grade instrument (Tier 2) produced it.

## What this cannot do (yet)

- No hardware has been exercised. ArgyllCMS, DDC/CI writes, and camera capture are
  implemented against documented APIs but are UNVERIFIED on real devices.
- v1 is SDR-only: refuses to run if HDR is on.
- Laptop panels usually have no DDC/CI: software-only (LUT) mode.
- No absolute accuracy claims for camera-only (Tier 0) runs.

## Installation

```bash
uv sync   # or: pip install -e .
```

CLI entry point: `dcal --help`.

## Testing

```bash
pytest
ruff check .
mypy src
```

## License

MIT. ArgyllCMS (GPL) is called as an external executable and is NOT vendored.
