"""Common sensor interface and reading type."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class SensorReading:
    """Result of a single patch measurement."""

    # Linear RGB (0..1) as seen by the sensor, if available.
    rgb: list[float] | None = None
    # CIE XYZ, if available (Tier 1/2).
    xyz: list[float] | None = None
    # Measurement uncertainty (std across samples), scalar.
    sigma: float = 0.0
    # Number of samples averaged.
    n_samples: int = 1
    # Sensor tier: 0, 1, or 2.
    tier: int = 0
    # Extra metadata.
    meta: dict[str, Any] = field(default_factory=dict)


class Sensor(Protocol):
    """Common sensor interface."""

    tier: int

    def measure(self, patch_rgb: list[float] | tuple[float, ...]) -> SensorReading:
        """Measure a single patch. patch_rgb is the requested digital value (0..1)."""
        ...
