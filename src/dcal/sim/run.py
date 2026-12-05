"""Convenience runner for the simulator."""

from __future__ import annotations

import random
from typing import Any

import numpy as np

from dcal.optimizer.core import OptimizerConfig, calibrate
from dcal.sim.display import DisplayConfig, VirtualDisplay
from dcal.sim.sensor import VirtualSensor, VirtualSensorConfig


def run_sim(seed: int = 0, max_iter: int = 50, bad_start: bool = True) -> dict[str, Any]:
    rng = random.Random(seed)
    np.random.seed(seed)

    # True (good) display state.
    display = VirtualDisplay(config=DisplayConfig(native_gamma=2.4, quantize=True))
    # Start from a bad state if requested.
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
        # Distort LUT slightly.
        for ch in range(3):
            for i in range(256):
                display.lut[ch][i] = (i / 255.0) ** 1.2

    sensor = VirtualSensor(display, VirtualSensorConfig(noise_sigma=0.003, n_samples=8, seed=seed))

    # Target params for convergence check: start params are "bad"; optimiser fixes.
    cfg = OptimizerConfig(max_iter=max_iter, seed=seed)
    result = calibrate(display, sensor, cfg)
    return {
        "converged": result.converged,
        "iterations": result.iterations,
        "final_objective": result.final_objective,
        "faults": result.faults,
        "rolled_back": result.rolled_back,
        "best_params": result.best_params,
    }
