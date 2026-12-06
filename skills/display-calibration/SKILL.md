---
name: display-calibration
description: "Calibrate a monitor in a closed loop: show test patches, measure with a colorimeter/camera, adjust monitor settings and/or GPU LUT, repeat until target met, then verify and report. Use when the user asks to calibrate a display/monitor, measure delta E / white balance / gamma, build an ICC profile, control DDC/CI, or run a colorimeter. Windows 10/11 first."
license: MIT
compatibility: Requires Python 3.11+, Windows 10/11 for hardware paths. ArgyllCMS + colorimeter optional (Tier 2); ControlMyMonitor optional (DDC/CI alternative); camera optional (Tier 0/1). Simulator runs on any OS.
metadata:
  author: display-calibration-skill
  version: "0.1.0"
---

# Display calibration skill

## When to use

Trigger this skill when the user wants to calibrate a monitor/display, measure colour
accuracy (delta E), white point, gamma, luminance, build/apply an ICC profile or GPU LUT,
control monitor settings over DDC/CI, or run a colorimeter.

## Decision tree by sensor tier

1. Is a hardware colorimeter/spectrophotometer available and ArgyllCMS installed?
   - Yes -> **Tier 2 REFERENCE**. May report absolute luminance, CCT/Duv, gamma, dE2000.
   - No -> go to 2.
2. Is a phone camera available plus a fitted correction matrix for this display type?
   - Yes -> **Tier 1 CAMERA+REFERENCE**. Report absolute values with explicit uncertainty.
   - No -> **Tier 0 CAMERA ONLY**. Relative measurements only; never claim absolute
     accuracy. Report "visually improved, not measured-accurate".

## Safety rules (non-negotiable)

- v1 is SDR-only: refuse to run if HDR is on.
- MCCS write whitelist only: 0x10 luminance, 0x12 contrast, 0x14 colour preset,
  0x16/0x18/0x1A RGB gain, 0x6C/0x6E/0x70 RGB black level.
- Hard-coded blocklist (not overridable): 0x04/0x08 factory resets, 0x60 input source,
  0xD6 power.
- Dump all readable VCP values to a backup JSON before the first write. On
  exception or Ctrl+C, restore only whitelisted codes with the `auto_restore`
  context manager. A standalone `dcal restore` command is not implemented yet;
  call the restore helper from a script until it is.
- Read monitor capabilities string first; only use features the monitor reports.
- Laptop panels usually have no DDC/CI -> software-only (LUT) mode.

## Procedure

1. **Prep**: 30 min warm-up timer (configurable), dark-room check, reset gamma ramp to
   linear, record starting state.
2. **Choose target**: sRGB (D65, sRGB or 2.2 curve), BT.1886, or custom. Default
   luminance 120 cd/m2 (80 in dim rooms). Tier 0/1 use relative luminance.
3. **Hardware first**: brightness -> RGB gains (white point) -> black levels -> contrast.
4. **Software LUT** for what remains. Fewer LUT corrections = less banding.
5. **Optimiser**: noise-aware, step-size caps, settle delay, hysteresis, keep-best,
   max iterations, divergence guard with rollback.
6. **Apply LUT**: generate ICC with vcgt tag (or use dispcal output in Tier 2), load via
   OS or dispwin. Re-measure to prove the LUT is active.
7. **Verify** on an independent patch set. Report dE2000 avg/max (Tier 2 only for
   absolute), white point, gamma fit, luminance.
8. **Report**: Markdown + JSON with tier, uncertainty, settings changed, restore command.

## Installation of the toolkit

```bash
pip install -e .   # or uv sync
```

Optional external tools:
- ArgyllCMS (Tier 2): install from https://argyllcms.com/downloadwin.html and add `bin` to PATH.
- ControlMyMonitor (DDC/CI): download from https://www.nirsoft.net/utils/control_my_monitor.html and place `ControlMyMonitor.exe` on PATH.

Scripts are thin CLIs under `skills/display-calibration/scripts/` and the `dcal` entry
point. Run `dcal --help` for commands. The bundled scripts print JSON on stdout,
never prompt, and return 0 on success and non-zero on failure.

## Toolkit commands

Run from the repository root after `pip install -e .`:

```bash
dcal sim --help
dcal sim --ddc-lag-ms 50 --settle-ms 60
dcal hdr-check
dcal argyll-detect
python skills/display-calibration/scripts/check_env.py
```

The simulator is the only end-to-end path that is tested without hardware.

## References

- `references/pro-workflow.md`
- `references/sensors-and-tiers.md`
- `references/camera-capture.md`
- `references/windows-color-management.md`
- `references/ddc-ci-safety.md`
- `references/troubleshooting.md`

## What this cannot do

- v1 is SDR-only.
- Tier 0/1 cannot claim absolute accuracy.
- Real-hardware paths are not yet tested on hardware (see README).
