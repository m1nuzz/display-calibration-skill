"""Virtual display for the simulator (M2).

UNVERIFIED on real hardware: this is a synthetic model used for testing the
optimiser. It approximates brightness/gain/gamma/black-level/contrast behaviour,
white point, DDC latency and 8-bit quantisation; it is not a substitute for a
real panel.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

# sRGB (D65) RGB->XYZ matrix
RGB2XYZ = [
    [0.4124564, 0.3575761, 0.1804375],
    [0.2126729, 0.7151522, 0.0721750],
    [0.0193339, 0.1191920, 0.9503041],
]

# Inverse of RGB2XYZ, used to derive native channel weights for a white point.
XYZ2RGB = [
    [3.2404542, -1.5371385, -0.4985314],
    [-0.9692660, 1.8760108, 0.0415560],
    [0.0556434, -0.2040259, 1.0572252],
]

D65_XY = (0.31271, 0.32902)

# Keys accepted by configure(); "lut" is a 3x256 table.
_HARDWARE_KEYS = (
    "brightness",
    "contrast",
    "red_gain",
    "green_gain",
    "blue_gain",
    "red_black",
    "green_black",
    "blue_black",
    "sharpness",
    "gamma",
    "saturation",
)


def rgb_to_xyz(rgb: list[float]) -> list[float]:
    out = [0.0, 0.0, 0.0]
    for i in range(3):
        for j in range(3):
            out[i] += RGB2XYZ[i][j] * rgb[j]
    return out


def xyz_to_xy(xyz: list[float]) -> tuple[float, float]:
    s = sum(xyz)
    if s <= 0:
        return (0.0, 0.0)
    return (xyz[0] / s, xyz[1] / s)


def white_point_rgb(xy: tuple[float, float]) -> list[float]:
    """Return per-channel weights that place sRGB primaries at white point *xy*.

    This is a coarse model: real panels have their own primaries and may not
    reach the requested chromaticity at all. Values are normalised to green.
    """
    x, y = xy
    if y <= 1e-6:
        return [1.0, 1.0, 1.0]
    xyz = [x / y, 1.0, (1.0 - x - y) / y]
    rgb = [sum(XYZ2RGB[i][j] * xyz[j] for j in range(3)) for i in range(3)]
    if abs(rgb[1]) < 1e-6:
        return [1.0, 1.0, 1.0]
    rgb = [c / rgb[1] for c in rgb]
    peak = max(rgb)
    if peak > 1.0:
        # Panels cannot exceed full drive on one channel; scale all channels.
        rgb = [c / peak for c in rgb]
    return [min(3.0, max(0.1, c)) for c in rgb]


@dataclass
class DisplayConfig:
    native_gamma: float = 2.4
    quantize: bool = True
    # Simulated latency between a DDC write and the panel showing the new value.
    ddc_lag_s: float = 0.0
    primaries: str = "srgb"
    # Native white point produced when all RGB gains are at 100.
    white_xy: tuple[float, float] = D65_XY


@dataclass
class VirtualDisplay:
    config: DisplayConfig = field(default_factory=DisplayConfig)
    # Hardware state (VCP-like, 0..100)
    brightness: float = 100.0
    contrast: float = 100.0
    red_gain: float = 100.0
    green_gain: float = 100.0
    blue_gain: float = 100.0
    red_black: float = 0.0
    green_black: float = 0.0
    blue_black: float = 0.0
    sharpness: float = 50.0
    gamma: float = 2.2
    saturation: float = 50.0
    # Software LUT: 256 entries per channel, 0..1
    lut: list[list[float]] = field(
        default_factory=lambda: [[i / 255.0 for i in range(256)] for _ in range(3)]
    )
    # Virtual clock and pending DDC write (exercised when ddc_lag_s > 0).
    _clock: float = field(default=0.0, init=False, repr=False)
    _pending: dict[str, Any] | None = field(default=None, init=False, repr=False)
    _pending_at: float = field(default=0.0, init=False, repr=False)

    def reset_gamma_ramp(self) -> None:
        self.lut = [[i / 255.0 for i in range(256)] for _ in range(3)]

    def configure(self, **changes: Any) -> None:
        """Apply hardware/LUT changes, honouring the configured DDC latency.

        Repeated writes before the pending change lands replace it (latest
        write wins), matching how a slow DDC bus appears to an optimiser.
        """
        allowed = set(_HARDWARE_KEYS) | {"lut"}
        unknown = set(changes) - allowed
        if unknown:
            raise ValueError(f"unknown display controls: {sorted(unknown)}")
        if self.config.ddc_lag_s <= 0.0:
            self._apply_changes(changes)
            return
        merged = dict(self._pending or {})
        merged.update(changes)
        self._pending = merged
        self._pending_at = self._clock + self.config.ddc_lag_s

    def advance(self, seconds: float) -> None:
        """Advance the virtual clock by *seconds* and apply due writes."""
        if seconds > 0:
            self._clock += seconds
        self._flush_due()

    def _flush_due(self) -> None:
        if self._pending is not None and self._clock >= self._pending_at:
            changes = self._pending
            self._pending = None
            self._apply_changes(changes)

    def _apply_changes(self, changes: dict[str, Any]) -> None:
        for key, value in changes.items():
            if key == "lut":
                self.lut = [row[:] for row in value]
            else:
                setattr(self, key, float(value))

    def _interp_lut(self, ch: int, v: float) -> float:
        v = min(1.0, max(0.0, v))
        idx = v * 255.0
        i0 = int(math.floor(idx))
        i1 = min(255, i0 + 1)
        frac = idx - i0
        return self.lut[ch][i0] * (1 - frac) + self.lut[ch][i1] * frac

    def render(self, patch_rgb: list[float] | tuple[float, ...]) -> list[float]:
        self._flush_due()
        out = [0.0, 0.0, 0.0]
        gains = [self.red_gain, self.green_gain, self.blue_gain]
        blacks = [self.red_black, self.green_black, self.blue_black]
        white = white_point_rgb(self.config.white_xy)
        for ch in range(3):
            v = float(patch_rgb[ch])
            v = min(1.0, max(0.0, v))
            v_lut = self._interp_lut(ch, v)
            v_lut = min(1.0, max(0.0, v_lut))
            black_offset = (blacks[ch] / 100.0) * 0.1
            gain_factor = gains[ch] / 100.0
            bright = self.brightness / 100.0
            contrast = self.contrast / 100.0
            sat = self.saturation / 50.0
            gamma_factor = self.gamma / 2.2
            sharp = self.sharpness / 50.0
            val = (
                black_offset
                + (v_lut ** (self.config.native_gamma / gamma_factor))
                * gain_factor
                * white[ch]
                * bright
                * contrast
                * sat
            )
            val = val * (0.9 + 0.1 * sharp)
            val = min(1.0, max(0.0, val))
            if self.config.quantize:
                val = round(val * 255.0) / 255.0
            out[ch] = val
        return out

    def get_state(self) -> dict[str, Any]:
        self._flush_due()
        return {
            "brightness": self.brightness,
            "contrast": self.contrast,
            "red_gain": self.red_gain,
            "green_gain": self.green_gain,
            "blue_gain": self.blue_gain,
            "red_black": self.red_black,
            "green_black": self.green_black,
            "blue_black": self.blue_black,
            "sharpness": self.sharpness,
            "gamma": self.gamma,
            "saturation": self.saturation,
            "lut": [row[:] for row in self.lut],
        }

    def set_state(self, state: dict[str, Any]) -> None:
        """Restore a snapshot immediately, discarding any pending DDC write."""
        self._pending = None
        for key in _HARDWARE_KEYS:
            if key in state:
                setattr(self, key, float(state[key]))
        if "lut" in state:
            self.lut = [row[:] for row in state["lut"]]

    def dump_vcp(self) -> dict[str, Any]:
        # Simulated readable VCP dump.
        self._flush_due()
        return {
            "0x10": self.brightness,
            "0x12": self.contrast,
            "0x16": self.red_gain,
            "0x18": self.green_gain,
            "0x1A": self.blue_gain,
            "0x6C": self.red_black,
            "0x6E": self.green_black,
            "0x70": self.blue_black,
            "0x72": self.gamma,
            "0x87": self.sharpness,
            "0x8A": self.saturation,
        }
