"""Noise-aware coordinate-descent optimiser for display calibration (M2).

UNVERIFIED on real hardware: developed and tested against the simulator only.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from dcal.sim.display import xyz_to_xy
from dcal.sim.params import BOUNDS, apply_params, params_from_state

GREY_LEVELS = [i / 20.0 for i in range(21)]


@dataclass
class OptimizerConfig:
    max_iter: int = 50
    target_gamma: float = 2.2
    target_lum: float = 120.0
    target_threshold: float = 0.02
    hysteresis: float = 1e-4
    divergence_patience: int = 3
    step_init: float = 0.15  # relative to param range
    min_step: float = 1e-4
    n_grey: int = 21
    seed: int = 0


def compute_objective(
    display: Any,
    sensor: Any,
    cfg: OptimizerConfig,
) -> float:
    from dcal.sim.display import rgb_to_xyz

    w = sensor.measure([1.0, 1.0, 1.0])
    white_xyz = w.xyz if w.xyz is not None else rgb_to_xyz(w.rgb or [0, 0, 0])
    white_Y = float(white_xyz[1])
    wx, wy = xyz_to_xy(white_xyz)
    d65x, d65y = 0.31271, 0.32902
    wp_err = math.hypot(wx - d65x, wy - d65y)

    ys: list[float] = []
    neutral_errs: list[float] = []
    for lvl in GREY_LEVELS:
        r = sensor.measure([lvl, lvl, lvl])
        xyz = r.xyz if r.xyz is not None else rgb_to_xyz(r.rgb or [0, 0, 0])
        ys.append(float(xyz[1]))
        rgb = r.rgb or [0, 0, 0]
        neutral_errs.append(float(max(rgb) - min(rgb)))

    xs_log = []
    ys_log = []
    for lvl, y in zip(GREY_LEVELS, ys, strict=False):
        if lvl > 0.05 and y > 1e-6:
            xs_log.append(math.log(lvl))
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

    target_Y = cfg.target_lum / 120.0
    lum_err = (white_Y - target_Y) ** 2
    neutral_err = float(np.mean(neutral_errs)) if neutral_errs else 0.0

    return 2.0 * wp_err + 1.0 * gamma_err + 1.0 * lum_err + 0.5 * neutral_err


@dataclass
class CalibrationResult:
    converged: bool
    iterations: int
    final_objective: float
    best_params: list[float]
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
    cfg = cfg or OptimizerConfig()
    apply = apply_fn or (lambda d, p: apply_params(d, p))

    start_state = display.get_state()
    params = params_from_state(start_state)
    for i in range(len(params)):
        lo, hi = BOUNDS[i]
        params[i] = min(hi, max(lo, params[i]))

    apply(display, params)
    try:
        best_obj = compute_objective(display, sensor, cfg)
    except Exception:
        best_obj = float("inf")
    best_params = params.copy()
    history = [float(best_obj)]
    step = np.array([(hi - lo) * cfg.step_init for lo, hi in BOUNDS])
    faults = 0
    rolled_back = False
    it = 0
    no_improve_sweeps = 0
    try:
        while it < cfg.max_iter:
            sweep_improved = False
            for i in range(len(params)):
                if it >= cfg.max_iter:
                    break
                if fault_injector is not None:
                    try:
                        fault_injector(it + 1)
                    except Exception:
                        pass
                it += 1
                improved = False
                # plus
                cand_plus = best_params.copy()
                cand_plus[i] = min(BOUNDS[i][1], best_params[i] + step[i])
                # minus
                cand_minus = best_params.copy()
                cand_minus[i] = max(BOUNDS[i][0], best_params[i] - step[i])

                candidates = [("plus", cand_plus), ("minus", cand_minus)]
                best_candidate = best_params
                best_candidate_obj = best_obj
                for _name, cand in candidates:
                    try:
                        apply(display, cand)
                        o = compute_objective(display, sensor, cfg)
                        if o < best_candidate_obj - cfg.hysteresis:
                            best_candidate_obj = o
                            best_candidate = cand
                            improved = True
                    except Exception:
                        faults += 1
                        rolled_back = True

                if improved:
                    best_params = best_candidate.copy()
                    best_obj = float(best_candidate_obj)
                    sweep_improved = True
                else:
                    step[i] = max(cfg.min_step, step[i] * 0.5)

                apply(display, best_params)
                history.append(float(best_obj) if math.isfinite(best_obj) else float("inf"))

            if not sweep_improved:
                no_improve_sweeps += 1
            else:
                no_improve_sweeps = 0
            if no_improve_sweeps >= cfg.divergence_patience:
                rolled_back = True
                break
    except KeyboardInterrupt:
        rolled_back = True
        apply(display, best_params)

    apply(display, best_params)
    converged = bool(math.isfinite(best_obj) and best_obj < cfg.target_threshold)
    return CalibrationResult(
        converged=converged,
        iterations=it,
        final_objective=float(best_obj) if math.isfinite(best_obj) else float("inf"),
        best_params=[float(x) for x in best_params],
        history=history,
        faults=faults,
        rolled_back=rolled_back,
    )
