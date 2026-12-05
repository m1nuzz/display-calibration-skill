# Troubleshooting

- **HDR on**: v1 is SDR-only; refuse to run. Disable HDR first.
- **No DDC/CI**: laptop panels often lack it; use software-only (LUT) mode.
- **High sigma / unstable measurements**: check framing, exposure, ambient light, reflections; re-run stability test.
- **ArgyllCMS not found**: install ArgyllCMS and add bin to PATH; not vendored (GPL).
- **LUT not active after apply**: re-measure; repeat after reboot; test with fullscreen game/video player.
- **Monitor unreachable after writes**: use `restore` command with backup JSON; avoid blocklisted codes.
- **Camera auto-adjusts**: lock exposure/ISO/focus/WB; prefer RAW/DNG; document loss if JPEG only.
