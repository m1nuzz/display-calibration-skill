# Pro workflow

1. Prep: 30 min warm-up, dark-room check, reset gamma ramp to linear, record starting state.
2. Choose target: sRGB (D65, 2.2 or sRGB curve), BT.1886, or custom. Default 120 cd/m2 (80 dim).
3. Hardware first: brightness -> RGB gains (white point) -> black levels -> contrast.
4. Software LUT for remainder. Fewer LUT corrections = less banding.
5. Optimiser: noise-aware, step caps, settle delay, hysteresis, keep-best, max iterations, divergence guard + rollback.
6. Apply LUT (ICC vcgt or dispcal output), load via OS/dispwin. Re-measure to prove active.
7. Verify on independent patch set. Report dE2000 (Tier 2 only for absolute), white point, gamma, luminance.
8. Report Markdown + JSON with tier, uncertainty, settings changed, restore command.
