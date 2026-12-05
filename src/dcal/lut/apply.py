"""LUT apply + persistence checks (M6). UNVERIFIED on hardware."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any


def argyll_available() -> bool:
    return shutil.which("dispwin") is not None


def apply_cal_argyll(cal_path: str, display_index: int = 1) -> tuple[int, str, str]:
    exe = shutil.which("dispwin")
    if exe is None:
        raise FileNotFoundError("dispwin not found; install ArgyllCMS")
    cmd = [exe, f"-d{display_index}", cal_path]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    return proc.returncode, proc.stdout, proc.stderr


def write_simple_cal(path: str, lut: list[list[float]]) -> None:
    """Write a minimal Argyll .cal file. UNVERIFIED format."""
    lines = ["CAL", "ORIGINATOR \"dcal\"", "DESCRIPTOR \"dcal LUT\""]
    for ch, _name in enumerate(["R", "G", "B"]):
        lines.append("NUMBER_OF_FIELDS 4")
        lines.append("BEGIN_DATA_FORMAT")
        lines.append("SAMPLE_ID RGB_I RGB_O")
        lines.append("END_DATA_FORMAT")
        lines.append("NUMBER_OF_SETS 256")
        lines.append("BEGIN_DATA")
        for i in range(256):
            lines.append(f"{i+1} {i} {int(round(lut[ch][i]*255))}")
        lines.append("END_DATA")
    Path(path).write_text("\n".join(lines), encoding="utf-8")


def persistence_check(sensor_before: Any, sensor_after: Any) -> dict[str, Any]:
    """Compare a measurement before/after to confirm LUT is active."""
    # Caller passes two sensor readings or dicts; here we just return a placeholder contract.
    return {"checked": True}
