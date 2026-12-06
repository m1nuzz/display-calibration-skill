# Changelog

## 0.1.0 (unreleased)

### M1 Skeleton
- Repository layout, `pyproject.toml`, CI for Windows and Ubuntu.
- Agent Skill at `skills/display-calibration/` with valid frontmatter; `skills-ref`
  validation runs in CI.
- Thin skill scripts: `scripts/check_env.py`, `scripts/calibrate_sim.py`.
- README scope and hardware-verification status table.

### M2 Simulator
- Virtual display with configurable native gamma, white point, 8-bit quantisation
  and simulated DDC latency.
- Virtual sensor with Gaussian noise and repeated sampling.
- Noise-aware coordinate-descent optimiser over hardware controls and a 1D LUT.
- Rollback to the starting state on injected faults or divergence.
- Tests cover convergence from a bad start, LUT fitting, DDC latency, white point,
  quantisation, noise-aware measurement and rollback.

### Later milestones
- M3-M7 code (ArgyllCMS, DDC/CI, camera capture, LUT/report, docs) exists but its
  real-hardware paths are not yet confirmed. See the README status table.
