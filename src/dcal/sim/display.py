"""Virtual display for the simulator (M2).

UNVERIFIED on real hardware: this is a synthetic model used for testing the
optimiser. It approximates brightness/gain/gamma/black-level/contrast behaviour
and 8-bit quantisation; it is not a substitute for a real panel.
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


@dataclass
class DisplayConfig:
    native_gamma: float = 2.4
    quantize: bool = True
    ddc_lag_ms: float = 0.0
    primaries: str = "srgb"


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
    # Software LUT: 256 entries per channel, 0..1
    lut: list[list[float]] = field(
        default_factory=lambda: [[i / 255.0 for i in range(256)] for _ in range(3)]
    )

    def reset_gamma_ramp(self) -> None:
        self.lut = [[i / 255.0 for i in range(256)] for _ in range(3)]

    def _interp_lut(self, ch: int, v: float) -> float:
        v = min(1.0, max(0.0, v))
        idx = v * 255.0
        i0 = int(math.floor(idx))
        i1 = min(255, i0 + 1)
        frac = idx - i0
        return self.lut[ch][i0] * (1 - frac) + self.lut[ch][i1] * frac

    def render(self, patch_rgb: list[float] | tuple[float, ...]) -> list[float]:
        out = [0.0, 0.0, 0.0]
        gains = [self.red_gain, self.green_gain, self.blue_gain]
        blacks = [self.red_black, self.green_black, self.blue_black]
        for ch in range(3):
            v = float(patch_rgb[ch])
            v = min(1.0, max(0.0, v))
            v_lut = self._interp_lut(ch, v)
            v_lut = min(1.0, max(0.0, v_lut))
            black_offset = (blacks[ch] / 100.0) * 0.1
            gain_factor = gains[ch] / 100.0
            bright = self.brightness / 100.0
            contrast = self.contrast / 100.0
            val = (
                black_offset
                + (v_lut ** self.config.native_gamma)
                * gain_factor
                * bright
                * contrast
            )
            val = min(1.0, max(0.0, val))
            if self.config.quantize:
                val = round(val * 255.0) / 255.0
            out[ch] = val
        return out

    def get_state(self) -> dict[str, Any]:
        return {
            "brightness": self.brightness,
            "contrast": self.contrast,
            "red_gain": self.red_gain,
            "green_gain": self.green_gain,
            "blue_gain": self.blue_gain,
            "red_black": self.red_black,
            "green_black": self.green_black,
            "blue_black": self.blue_black,
            "lut": [row[:] for row in self.lut],
        }

    def set_state(self, state: dict[str, Any]) -> None:
        self.brightness = float(state.get("brightness", self.brightness))
        self.contrast = float(state.get("contrast", self.contrast))
        self.red_gain = float(state.get("red_gain", self.red_gain))
        self.green_gain = float(state.get("green_gain", self.green_gain))
        self.blue_gain = float(state.get("blue_gain", self.blue_gain))
        self.red_black = float(state.get("red_black", self.red_black))
        self.green_black = float(state.get("green_black", self.green_black))
        self.blue_black = float(state.get("blue_black", self.blue_black))
        if "lut" in state:
            self.lut = [row[:] for row in state["lut"]]

    def dump_vcp(self) -> dict[str, Any]:
        # Simulated readable VCP dump.
        return {
            "0x10": self.brightness,
            "0x12": self.contrast,
            "0x16": self.red_gain,
            "0x18": self.green_gain,
            "0x1A": self.blue_gain,
            "0x6C": self.red_black,
            "0x6E": self.green_black,
            "0x70": self.blue_black,
        }
