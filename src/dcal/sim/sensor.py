"""Virtual sensor for the simulator (M2)."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

import numpy as np

from dcal.sensors.base import SensorReading
from dcal.sim.display import rgb_to_xyz


@dataclass
class VirtualSensorConfig:
    noise_sigma: float = 0.005
    n_samples: int = 8
    seed: int | None = None


class VirtualSensor:
    """Measures a patch rendered on a VirtualDisplay with additive Gaussian noise."""

    tier: int = 2

    def __init__(self, display: Any, config: VirtualSensorConfig | None = None) -> None:
        self.display = display
        self.config = config or VirtualSensorConfig()
        self._rng = random.Random(self.config.seed)
        self._np_rng = np.random.default_rng(self.config.seed)

    def measure(self, patch_rgb: list[float] | tuple[float, ...]) -> SensorReading:
        samples: list[list[float]] = []
        for _ in range(self.config.n_samples):
            emitted = self.display.render(list(patch_rgb))
            noisy = [
                max(0.0, min(1.0, c + float(self._np_rng.normal(0.0, self.config.noise_sigma))))
                for c in emitted
            ]
            samples.append(noisy)
        arr = np.array(samples)
        mean = arr.mean(axis=0).tolist()
        sigma = float(arr.std(axis=0).mean()) if len(samples) > 1 else 0.0
        xyz = rgb_to_xyz(mean)
        return SensorReading(
            rgb=[float(x) for x in mean],
            xyz=[float(x) for x in xyz],
            sigma=sigma,
            n_samples=self.config.n_samples,
            tier=self.tier,
        )
