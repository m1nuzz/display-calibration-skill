"""Mapping between a flat parameter vector and display state."""

from __future__ import annotations

from typing import Any

import numpy as np

from dcal.sim.display import VirtualDisplay

PARAM_NAMES = [
    "brightness",
    "contrast",
    "red_gain",
    "green_gain",
    "blue_gain",
    "red_black",
    "green_black",
    "blue_black",
    "lut_gamma_r",
    "lut_gain_r",
    "lut_offset_r",
    "lut_gamma_g",
    "lut_gain_g",
    "lut_offset_g",
    "lut_gamma_b",
    "lut_gain_b",
    "lut_offset_b",
]

BOUNDS = [
    (0.0, 100.0),   # brightness
    (0.0, 100.0),   # contrast
    (0.0, 100.0),   # red_gain
    (0.0, 100.0),   # green_gain
    (0.0, 100.0),   # blue_gain
    (0.0, 100.0),   # red_black
    (0.0, 100.0),   # green_black
    (0.0, 100.0),   # blue_black
    (0.5, 3.0),     # lut_gamma_r
    (0.5, 1.5),     # lut_gain_r
    (-0.1, 0.1),    # lut_offset_r
    (0.5, 3.0),     # lut_gamma_g
    (0.5, 1.5),     # lut_gain_g
    (-0.1, 0.1),    # lut_offset_g
    (0.5, 3.0),     # lut_gamma_b
    (0.5, 1.5),     # lut_gain_b
    (-0.1, 0.1),    # lut_offset_b
]


def params_from_state(state: dict[str, Any]) -> np.ndarray:
    p = np.zeros(len(PARAM_NAMES))
    p[0] = state["brightness"]
    p[1] = state["contrast"]
    p[2] = state["red_gain"]
    p[3] = state["green_gain"]
    p[4] = state["blue_gain"]
    p[5] = state["red_black"]
    p[6] = state["green_black"]
    p[7] = state["blue_black"]
    # LUT compact params estimated as identity-ish.
    p[8] = 1.0
    p[9] = 1.0
    p[10] = 0.0
    p[11] = 1.0
    p[12] = 1.0
    p[13] = 0.0
    p[14] = 1.0
    p[15] = 1.0
    p[16] = 0.0
    return p


def apply_params(display: VirtualDisplay, params: np.ndarray) -> None:
    params = np.clip(params, [b[0] for b in BOUNDS], [b[1] for b in BOUNDS])
    display.brightness = float(params[0])
    display.contrast = float(params[1])
    display.red_gain = float(params[2])
    display.green_gain = float(params[3])
    display.blue_gain = float(params[4])
    display.red_black = float(params[5])
    display.green_black = float(params[6])
    display.blue_black = float(params[7])
    # Expand LUT compact params.
    lut = [[0.0] * 256 for _ in range(3)]
    gammas = [params[8], params[11], params[14]]
    gains = [params[9], params[12], params[15]]
    offsets = [params[10], params[13], params[16]]
    for ch in range(3):
        g = float(gammas[ch])
        gn = float(gains[ch])
        off = float(offsets[ch])
        for i in range(256):
            v = i / 255.0
            val = off + gn * (v ** g)
            val = min(1.0, max(0.0, val))
            lut[ch][i] = val
    display.lut = lut
