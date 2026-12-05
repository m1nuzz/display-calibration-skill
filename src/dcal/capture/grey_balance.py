"""Tier 0 grey-balance loop (M5). Relative measurements only."""

from __future__ import annotations

from typing import Any


def grey_balance_loop(
    display: Any,
    sensor: Any,
    max_iter: int = 20,
    target_level: float = 0.5,
) -> dict[str, Any]:
    """Adjust RGB gains so a mid-grey patch reads neutral (R=G=B).

    Works on a VirtualDisplay (direct attribute writes) or any object exposing
    red_gain/green_gain/blue_gain. For DDC, wrap writes in a controller externally.
    """
    history: list[dict[str, Any]] = []
    for it in range(max_iter):
        r = sensor.measure([target_level, target_level, target_level])
        rgb = r.rgb if r.rgb is not None else [0.5, 0.5, 0.5]
        mean = sum(rgb) / 3.0
        # adjust gains proportionally to error
        if hasattr(display, "red_gain"):
            display.red_gain = max(0.0, min(100.0, display.red_gain * (mean / max(rgb[0], 1e-6))))
            display.green_gain = max(
                0.0, min(100.0, display.green_gain * (mean / max(rgb[1], 1e-6)))
            )
            display.blue_gain = max(0.0, min(100.0, display.blue_gain * (mean / max(rgb[2], 1e-6))))
        imb = max(rgb) - min(rgb)
        history.append({"iter": it, "rgb": rgb, "imbalance": imb})
        if imb < 0.01:
            break
    return {
        "iterations": len(history),
        "history": history,
        "converged": history[-1]["imbalance"] < 0.01,
    }
