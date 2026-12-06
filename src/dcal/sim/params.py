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

# Hardware first, then the software LUT. Contrast comes after the RGB gains and
# black levels because it also moves the white level.
OPTIMIZE_ORDER = [0, 2, 3, 4, 5, 6, 7, 1, 8, 9, 10, 11, 12, 13, 14, 15, 16]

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


def _fit_lut_channel(values: list[float]) -> tuple[float, float, float]:
    """Fit the compact (gamma, gain, offset) model to an existing 1D LUT."""
    y = np.asarray(values, dtype=float)
    v = np.linspace(0.0, 1.0, y.size)
    mask = (v > 0.05) & (v < 0.95) & (y > 1e-5)
    gamma, gain, offset = 1.0, 1.0, 0.0
    if int(mask.sum()) >= 3:
        slope, intercept = np.polyfit(np.log(v[mask]), np.log(y[mask]), 1)
        gamma = float(np.clip(slope, 0.5, 3.0))
        gain = float(np.clip(np.exp(intercept), 0.5, 1.5))
        fitted = gain * np.power(v, gamma)
        offset = float(np.clip(np.mean(y - fitted), -0.1, 0.1))
    return gamma, gain, offset


def params_from_state(state: dict[str, Any]) -> np.ndarray:
    """Encode a display snapshot as optimizer parameters.

    The existing LUT is fitted, not discarded. Otherwise the optimiser would
    silently reset a bad starting LUT and appear to converge too easily.
    """
    p = np.zeros(len(PARAM_NAMES))
    p[0] = state["brightness"]
    p[1] = state["contrast"]
    p[2] = state["red_gain"]
    p[3] = state["green_gain"]
    p[4] = state["blue_gain"]
    p[5] = state["red_black"]
    p[6] = state["green_black"]
    p[7] = state["blue_black"]
    lut = state.get("lut")
    if lut is not None and len(lut) == 3:
        for ch in range(3):
            gamma, gain, offset = _fit_lut_channel(lut[ch])
            p[8 + ch * 3] = gamma
            p[9 + ch * 3] = gain
            p[10 + ch * 3] = offset
    else:
        for ch in range(3):
            p[8 + ch * 3] = 1.0
            p[9 + ch * 3] = 1.0
            p[10 + ch * 3] = 0.0
    return p


def params_to_lut(params: np.ndarray) -> list[list[float]]:
    lut = [[0.0] * 256 for _ in range(3)]
    for ch in range(3):
        g = float(params[8 + ch * 3])
        gain = float(params[9 + ch * 3])
        off = float(params[10 + ch * 3])
        for i in range(256):
            v = i / 255.0
            val = off + gain * (v ** g)
            lut[ch][i] = min(1.0, max(0.0, val))
    return lut


def apply_params(display: VirtualDisplay, params: np.ndarray) -> None:
    params = np.clip(params, [b[0] for b in BOUNDS], [b[1] for b in BOUNDS])
    changes: dict[str, Any] = {
        "brightness": float(params[0]),
        "contrast": float(params[1]),
        "red_gain": float(params[2]),
        "green_gain": float(params[3]),
        "blue_gain": float(params[4]),
        "red_black": float(params[5]),
        "green_black": float(params[6]),
        "blue_black": float(params[7]),
        "lut": params_to_lut(params),
    }
    if hasattr(display, "configure"):
        display.configure(**changes)
        return
    # Fallback for simple fake displays used by tests.
    for key, value in changes.items():
        if key != "lut":
            setattr(display, key, value)
    display.lut = changes["lut"]
