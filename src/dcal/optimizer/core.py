"""Noise-aware coordinate-descent optimiser for display calibration (M2).

UNVERIFIED on real hardware: developed and tested against the simulator only.
The optimiser treats the display and sensor as black boxes, so the same loop can
later drive DDC/CI hardware and a real instrument.
"""

from __future__ import annotations

import copy
import math
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from dcal.sensors.base import SensorReading
from dcal.sim.display import rgb_to_xyz, xyz_to_xy
from dcal.sim.params import BOUNDS, OPTIMIZE_ORDER, apply_params, params_from_state

GREY_LEVELS = [i / 20.0 for i in range(21)]


@dataclass
class OptimizerConfig:
    max_iter: int = 50
    target_gamma: float = 2.2
    target_lum: float = 120.0
    target_threshold: float = 0.02
    hysteresis: float = 1e-4
    divergence_patience: int = 3
    step_init: float = 0.15  # relative to each parameter range
    max_step_fraction: float = 0.20
    min_step: float = 1e-4
    n_grey: int = 21
    seed: int = 0
    # Wait after a write before measuring. Also advances the simulator clock.
    settle_s: float = 0.0
    # Target standard error of the mean; repeat measurements while above it.
    sigma_target: float = 0.01
    max_measure_repeats: int = 3


def measure_until_confident(
    sensor: Any, patch: list[float] | tuple[float, ...], cfg: OptimizerConfig
) -> SensorReading:
    """Average repeated measurements until the standard error is acceptable.

    A single sensor reading already averages ``n_samples`` frames. This helper
    adds repeated readings so a noisy sensor cannot silently steer the loop.
    """
    readings = [sensor.measure(patch)]
    total_n = max(1, readings[0].n_samples)
    while True:
        sigma = readings[-1].sigma
        stderr = sigma / math.sqrt(max(1, total_n))
        if stderr <= cfg.sigma_target or len(readings) >= cfg.max_measure_repeats:
            break
        readings.append(sensor.measure(patch))
        total_n += max(1, readings[-1].n_samples)

    weights = np.array([max(1, r.n_samples) for r in readings], dtype=float)
    weights /= weights.sum()
    rgb = np.zeros(3)
    xyz = np.zeros(3)
    have_xyz = True
    for weight, reading in zip(weights, readings, strict=False):
        rgb += weight * np.asarray(reading.rgb if reading.rgb is not None else [0, 0, 0])
        if reading.xyz is None:
            have_xyz = False
        else:
            xyz += weight * np.asarray(reading.xyz)
    sigmas = np.array([r.sigma for r in readings], dtype=float)
    combined_sigma = float(np.sqrt(np.mean(sigmas**2)))
    return SensorReading(
        rgb=[float(x) for x in rgb],
        xyz=[float(x) for x in xyz] if have_xyz else None,
        sigma=combined_sigma,
        n_samples=total_n,
        tier=readings[0].tier,
        meta={"repeats": len(readings)},
    )


def _settle(display: Any, cfg: OptimizerConfig) -> None:
    """Wait long enough for the write to reach the panel, then settle.

    The configured settle time alone is not enough when the display reports a
    DDC latency: measuring before that latency elapses reads the previous
    setting and can make a stale candidate look good.
    """
    config = getattr(display, "config", None)
    lag = float(getattr(config, "ddc_lag_s", 0.0) or 0.0)
    wait = max(cfg.settle_s, lag)
    if wait <= 0:
        return
    if hasattr(display, "advance"):
        display.advance(wait)
    else:
        time.sleep(wait)


def _reading_xyz(reading: SensorReading) -> list[float]:
    if reading.xyz is not None:
        return reading.xyz
    return rgb_to_xyz(reading.rgb or [0.0, 0.0, 0.0])


def compute_objective(
    display: Any,
    sensor: Any,
    cfg: OptimizerConfig,
) -> float:
    """Weighted error over a grey ramp plus white point, gamma and luminance."""
    white = measure_until_confident(sensor, [1.0, 1.0, 1.0], cfg)
    white_xyz = _reading_xyz(white)
    white_y = float(white_xyz[1])
    wx, wy = xyz_to_xy(white_xyz)
    d65x, d65y = 0.31271, 0.32902
    wp_err = math.hypot(wx - d65x, wy - d65y)

    levels = [i / (cfg.n_grey - 1) for i in range(cfg.n_grey)]
    ys: list[float] = []
    neutral_errs: list[float] = []
    for level in levels:
        reading = measure_until_confident(sensor, [level, level, level], cfg)
        xyz = _reading_xyz(reading)
        ys.append(float(xyz[1]))
        rgb = reading.rgb or [0.0, 0.0, 0.0]
        neutral_errs.append(float(max(rgb) - min(rgb)))

    xs_log: list[float] = []
    ys_log: list[float] = []
    for level, y in zip(levels, ys, strict=False):
        if level > 0.05 and y > 1e-6:
            xs_log.append(math.log(level))
            ys_log.append(math.log(y))
    gamma_fit = cfg.target_gamma
    if len(xs_log) >= 3:
        mx = sum(xs_log) / len(xs_log)
        my = sum(ys_log) / len(ys_log)
        num = sum((x - mx) * (y - my) for x, y in zip(xs_log, ys_log, strict=False))
        den = sum((x - mx) ** 2 for x in xs_log)
        if den > 0:
            gamma_fit = num / den
    gamma_err = (gamma_fit - cfg.target_gamma) ** 2

    target_y = cfg.target_lum / 120.0
    lum_err = (white_y - target_y) ** 2
    neutral_err = float(np.mean(neutral_errs)) if neutral_errs else 0.0

    return 2.0 * wp_err + 1.0 * gamma_err + 1.0 * lum_err + 0.5 * neutral_err


@dataclass
class CalibrationResult:
    converged: bool
    iterations: int
    final_objective: float
    best_params: list[float]
    initial_objective: float = 0.0
    history: list[float] = field(default_factory=list)
    faults: int = 0
    rolled_back: bool = False


def calibrate(
    display: Any,
    sensor: Any,
    cfg: OptimizerConfig | None = None,
    apply_fn: Callable[[Any, np.ndarray], None] | None = None,
    fault_injector: Callable[[int], None] | None = None,
) -> CalibrationResult:
    """Run the closed loop. Any fault or divergence restores the start state."""
    cfg = cfg or OptimizerConfig()
    apply = apply_fn or (lambda d, p: apply_params(d, p))

    start_state = copy.deepcopy(display.get_state())
    params = params_from_state(start_state)
    for i in range(len(params)):
        lo, hi = BOUNDS[i]
        params[i] = min(hi, max(lo, params[i]))

    def objective() -> float:
        return compute_objective(display, sensor, cfg)

    def restore_start() -> None:
        display.set_state(copy.deepcopy(start_state))
        if hasattr(display, "advance"):
            display.advance(cfg.settle_s)

    faults = 0
    rolled_back = False
    history: list[float] = []
    it = 0
    try:
        apply(display, params)
        _settle(display, cfg)
        initial_obj = objective()
    except Exception:
        restore_start()
        return CalibrationResult(
            converged=False,
            iterations=0,
            final_objective=float("inf"),
            best_params=params_from_state(start_state).tolist(),
            initial_objective=float("inf"),
            faults=1,
            rolled_back=True,
        )

    best_obj = initial_obj
    best_params = params.copy()
    history.append(float(best_obj))
    step = np.array(
        [
            min((hi - lo) * cfg.step_init, (hi - lo) * cfg.max_step_fraction)
            for lo, hi in BOUNDS
        ]
    )
    no_improve_sweeps = 0
    rollback_reason: str | None = None

    try:
        if best_obj > cfg.target_threshold:
            while it < cfg.max_iter and rollback_reason is None:
                sweep_improved = False
                for i in OPTIMIZE_ORDER:
                    if it >= cfg.max_iter:
                        break
                    it += 1
                    if fault_injector is not None:
                        fault_injector(it)

                    candidates = []
                    for direction in (1.0, -1.0):
                        cand = best_params.copy()
                        cand[i] = min(
                            BOUNDS[i][1], max(BOUNDS[i][0], best_params[i] + direction * step[i])
                        )
                        candidates.append(cand)

                    winner = best_params
                    winner_obj = best_obj
                    for cand in candidates:
                        apply(display, cand)
                        _settle(display, cfg)
                        obj = objective()
                        if obj < winner_obj - cfg.hysteresis:
                            winner = cand
                            winner_obj = obj
                            sweep_improved = True

                    if winner is not best_params:
                        best_params = winner.copy()
                        best_obj = float(winner_obj)
                    else:
                        step[i] = max(cfg.min_step, step[i] * 0.5)

                    apply(display, best_params)
                    _settle(display, cfg)
                    history.append(float(best_obj))

                if best_obj <= cfg.target_threshold:
                    break
                if not sweep_improved:
                    no_improve_sweeps += 1
                else:
                    no_improve_sweeps = 0
                if no_improve_sweeps >= cfg.divergence_patience:
                    # Divergence means "worse than where we started". Stopping
                    # on a plateau is not a reason to throw away real gains.
                    if best_obj > max(initial_obj + cfg.hysteresis, initial_obj * 1.05):
                        rollback_reason = "diverged"
                    break
    except KeyboardInterrupt:
        rollback_reason = "interrupted"
    except Exception:
        faults += 1
        rollback_reason = "fault"

    if rollback_reason is not None:
        restore_start()
        rolled_back = True
        return CalibrationResult(
            converged=False,
            iterations=it,
            final_objective=float(initial_obj),
            best_params=params_from_state(start_state).tolist(),
            initial_objective=float(initial_obj),
            history=history,
            faults=faults,
            rolled_back=True,
        )

    apply(display, best_params)
    _settle(display, cfg)
    converged = bool(math.isfinite(best_obj) and best_obj < cfg.target_threshold)
    return CalibrationResult(
        converged=converged,
        iterations=it,
        final_objective=float(best_obj) if math.isfinite(best_obj) else float("inf"),
        best_params=[float(x) for x in best_params],
        initial_objective=float(initial_obj),
        history=history,
        faults=faults,
        rolled_back=rolled_back,
    )
