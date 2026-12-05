"""ArgyllCMS adapter (Tier 2). UNVERIFIED on hardware.

ArgyllCMS is GPL/AGPL and is NOT vendored. This module calls the
external executables (spotread, dispcal, dispread, dispwin) via subprocess.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from typing import Any

ARGYLL_TOOLS = ["spotread", "dispcal", "dispread", "dispwin", "colprof", "targen"]


def detect_argyll() -> dict[str, str | None]:
    """Return mapping tool -> path or None."""
    return {t: shutil.which(t) for t in ARGYLL_TOOLS}


def argyll_available() -> bool:
    return shutil.which("dispcal") is not None or shutil.which("spotread") is not None


def install_guidance() -> str:
    return (
        "ArgyllCMS not found on PATH. Install ArgyllCMS (https://www.argyllcms.com/) "
        "and ensure its bin directory is on PATH. ArgyllCMS is GPL; not vendored."
    )


@dataclass
class ArgyllResult:
    returncode: int
    stdout: str
    stderr: str
    command: list[str]


def run_tool(tool: str, args: list[str], timeout: int = 300) -> ArgyllResult:
    exe = shutil.which(tool)
    if exe is None:
        raise FileNotFoundError(f"{tool} not found; {install_guidance()}")
    cmd = [exe] + args
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return ArgyllResult(proc.returncode, proc.stdout, proc.stderr, cmd)


def build_dispcal_cmd(
    output_base: str,
    white_point: str = "D65",
    gamma: float = 2.2,
    luminance: float = 120.0,
    display_index: int = 1,
) -> list[str]:
    # Best-effort flag mapping; UNVERIFIED against a real Argyll version.
    args = [
        "-v",
        f"-d{display_index}",
        f"-t{white_point}",
        f"-G{gamma}",
        f"-b{luminance}",
        output_base,
    ]
    return args


def parse_spotread_output(text: str) -> dict[str, Any]:
    """Parse a spotread text output for XYZ/xyY. UNVERIFIED format."""
    result: dict[str, Any] = {"raw": text}
    for line in text.splitlines():
        low = line.lower()
        if "xyz" in low:
            # attempt numeric extraction
            nums = [tok for tok in line.replace(",", " ").split() if _is_float(tok)]
            if len(nums) >= 3:
                result["XYZ"] = [float(nums[0]), float(nums[1]), float(nums[2])]
        if "cct" in low:
            nums = [tok for tok in line.replace(",", " ").split() if _is_float(tok)]
            if nums:
                result["CCT"] = float(nums[0])
    return result


def _is_float(tok: str) -> bool:
    try:
        float(tok)
        return True
    except ValueError:
        return False


class ArgyllSensor:
    """Tier 2 sensor wrapping Argyll. UNVERIFIED on hardware."""

    tier: int = 2

    def __init__(self, display_index: int = 1) -> None:
        self.display_index = display_index

    def measure(self, patch_rgb: list[float] | tuple[float, ...]) -> Any:
        # Argyll measures via dispread/dispcal externally; single-patch spotread
        # cannot display a patch. Return a placeholder reading requiring a real run.
        from dcal.sensors.base import SensorReading

        return SensorReading(
            rgb=list(patch_rgb),
            sigma=0.0,
            n_samples=1,
            tier=2,
            meta={"unverified": True},
        )
