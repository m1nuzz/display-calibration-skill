"""Convenience runner for the M2 simulator."""

from __future__ import annotations

import random
from typing import Any

import numpy as np

from dcal.optimizer.core import OptimizerConfig, calibrate
from dcal.sim.display import D65_XY, DisplayConfig, VirtualDisplay
from dcal.sim.sensor import VirtualSensor, VirtualSensorConfig


def run_sim(
    seed: int = 0,
    max_iter: int = 50,
    bad_start: bool = True,
    native_gamma: float = 2.4,
    white_xy: tuple[float, float] = D65_XY,
    noise_sigma: float = 0.003,
    ddc_lag_ms: float = 0.0,
    settle_ms: float = 0.0,
    quantize: bool = True,
    fault_at: int | None = None,
) -> dict[str, Any]:
    rng = random.Random(seed)
    np.random.seed(seed)

    display = VirtualDisplay(
        config=DisplayConfig(
            native_gamma=native_gamma,
            quantize=quantize,
            ddc_lag_s=max(0.0, ddc_lag_ms) / 1000.0,
            white_xy=white_xy,
        )
    )
    if bad_start:
        display.brightness = 70.0 + rng.uniform(-5, 5)
        display.contrast = 80.0 + rng.uniform(-5, 5)
        display.red_gain = 110.0
        display.green_gain = 95.0
        display.blue_gain = 90.0
        display.red_black = 5.0
        display.green_black = 2.0
        display.blue_black = 8.0
        display.reset_gamma_ramp()
        # Distort the starting LUT; the optimiser must not silently reset it.
        for ch in range(3):
            for i in range(256):
                display.lut[ch][i] = (i / 255.0) ** 1.2

    sensor = VirtualSensor(
        display,
        VirtualSensorConfig(
            noise_sigma=max(0.0, noise_sigma),
            n_samples=8,
            seed=seed,
        ),
    )

    cfg = OptimizerConfig(
        max_iter=max_iter,
        seed=seed,
        settle_s=max(0.0, settle_ms) / 1000.0,
    )
    fault_injector = None
    if fault_at is not None:

        def fault_injector(iteration: int) -> None:
            if iteration == fault_at:
                raise RuntimeError(f"injected fault at iteration {fault_at}")

    before = display.get_state()
    result = calibrate(display, sensor, cfg, fault_injector=fault_injector)
    after = display.get_state()
    return {
        "converged": result.converged,
        "iterations": result.iterations,
        "initial_objective": result.initial_objective,
        "final_objective": result.final_objective,
        "faults": result.faults,
        "rolled_back": result.rolled_back,
        "best_params": result.best_params,
        "hardware_before": {k: before[k] for k in before if k != "lut"},
        "hardware_after": {k: after[k] for k in after if k != "lut"},
        "lut_active": after["lut"] != [[i / 255.0 for i in range(256)] for _ in range(3)],
        "config": {
            "native_gamma": native_gamma,
            "white_xy": list(white_xy),
            "noise_sigma": noise_sigma,
            "ddc_lag_ms": ddc_lag_ms,
            "settle_ms": settle_ms,
            "quantize": quantize,
        },
    }
