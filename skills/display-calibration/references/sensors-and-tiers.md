# Sensors and tiers

Common interface: Sensor.measure(patch) -> {XYZ or relative RGB, sigma, n_samples, tier}.

- Tier 2 REFERENCE: ArgyllCMS (spotread, dispcal, dispread, dispwin, colprof). Absolute luminance, CCT/Duv, gamma, dE2000.
- Tier 1 CAMERA+REFERENCE: phone camera + per-display-type correction matrix (>=24 patches). Absolute values with explicit uncertainty.
- Tier 0 CAMERA ONLY: relative only. Allowed: grey neutrality, tonal separation, black crush/clip, banding, uniformity trend. Forbidden: absolute luminance, gamut/primaries accuracy, absolute dE. Report "visually improved, not measured-accurate".

Never claim absolute dE unless a reference-grade instrument produced it.
