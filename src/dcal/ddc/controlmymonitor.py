"""ControlMyMonitor backend (NirSoft) via subprocess. UNVERIFIED."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from dcal.ddc.backend import MonitorInfo


def _exe() -> str:
    path = shutil.which("ControlMyMonitor.exe") or shutil.which("ControlMyMonitor")
    if path:
        return path
    for candidate in (
        r"C:\Program Files\ControlMyMonitor\ControlMyMonitor.exe",
        r"C:\Program Files (x86)\ControlMyMonitor\ControlMyMonitor.exe",
    ):
        if Path(candidate).exists():
            return candidate
    raise RuntimeError("ControlMyMonitor.exe not found; install from https://www.nirsoft.net/utils/control_my_monitor.html")


class ControlMyMonitorBackend:
    def __init__(self, monitor_id: str = "Primary") -> None:
        self._exe = _exe()
        self._monitor = monitor_id

    def list_monitors(self) -> list[MonitorInfo]:
        return [MonitorInfo(self._monitor, self._monitor)]

    def capabilities(self, monitor_id: str) -> str:
        return ""

    def read_vcp(self, monitor_id: str, code: int) -> tuple[int, int]:
        out = subprocess.run(
            [self._exe, "/GetValue", monitor_id, f"0x{code:02X}"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        # Try parse integer from stdout or exit code.
        text = (out.stdout or "").strip()
        for token in text.split():
            try:
                return int(token, 0), 0
            except ValueError:
                continue
        if out.returncode >= 0:
            return out.returncode, 0
        raise RuntimeError(f"ControlMyMonitor read failed: {out.stderr}")

    def write_vcp(self, monitor_id: str, code: int, value: int) -> bool:
        out = subprocess.run(
            [self._exe, "/SetValue", monitor_id, f"0x{code:02X}", str(value)],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return out.returncode == 0
