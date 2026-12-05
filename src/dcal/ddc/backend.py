"""DDC/CI backend abstraction (M4).

Backends:
- FakeDdcBackend (tests)
- Win32DdcBackend (ctypes, Windows; UNVERIFIED on hardware)
- ControlMyMonitorBackend (NirSoft CLI; UNVERIFIED)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class MonitorInfo:
    id: str
    name: str


class DdcBackend(Protocol):
    def list_monitors(self) -> list[MonitorInfo]: ...
    def capabilities(self, monitor_id: str) -> str: ...
    def read_vcp(self, monitor_id: str, code: int) -> tuple[int, int]: ...
    # returns (current, maximum)
    def write_vcp(self, monitor_id: str, code: int, value: int) -> bool: ...


class FakeDdcBackend:
    """In-memory backend for tests."""

    def __init__(self) -> None:
        self.monitors: dict[str, dict[int, tuple[int, int]]] = {}
        self.capabilities_str: dict[str, str] = {}
        self.write_log: list[tuple[str, int, int]] = []
        self.fail_codes: set[int] = set()

    def add_monitor(self, mid: str, name: str = "Fake", caps: str = "") -> None:
        self.monitors[mid] = {}
        self.capabilities_str[mid] = caps

    def set_vcp(self, mid: str, code: int, current: int, maximum: int = 100) -> None:
        self.monitors[mid][code] = (current, maximum)

    def list_monitors(self) -> list[MonitorInfo]:
        return [MonitorInfo(mid, mid) for mid in self.monitors]

    def capabilities(self, monitor_id: str) -> str:
        return self.capabilities_str.get(monitor_id, "")

    def read_vcp(self, monitor_id: str, code: int) -> tuple[int, int]:
        if monitor_id not in self.monitors:
            raise KeyError(monitor_id)
        if code not in self.monitors[monitor_id]:
            raise ValueError(f"VCP 0x{code:02X} not supported")
        return self.monitors[monitor_id][code]

    def write_vcp(self, monitor_id: str, code: int, value: int) -> bool:
        if code in self.fail_codes:
            return False
        if monitor_id not in self.monitors:
            raise KeyError(monitor_id)
        cur, mx = self.monitors[monitor_id].get(code, (0, 100))
        self.monitors[monitor_id][code] = (value, mx)
        self.write_log.append((monitor_id, code, value))
        return True


class Win32DdcBackend:
    """DDC/CI via ctypes (Windows). UNVERIFIED on hardware."""

    def __init__(self) -> None:
        if __import__("sys").platform != "win32":
            raise RuntimeError("Win32DdcBackend requires Windows")

    def list_monitors(self) -> list[MonitorInfo]:
        # UNVERIFIED: enumerate via EnumDisplayMonitors + GetPhysicalMonitorsFromHMONITOR.
        raise NotImplementedError("UNVERIFIED: not implemented yet")

    def capabilities(self, monitor_id: str) -> str:
        raise NotImplementedError("UNVERIFIED")

    def read_vcp(self, monitor_id: str, code: int) -> tuple[int, int]:
        raise NotImplementedError("UNVERIFIED")

    def write_vcp(self, monitor_id: str, code: int, value: int) -> bool:
        raise NotImplementedError("UNVERIFIED")


class ControlMyMonitorBackend:
    """NirSoft ControlMyMonitor CLI wrapper. UNVERIFIED."""

    def __init__(self, exe_path: str = "ControlMyMonitor.exe") -> None:
        self.exe = exe_path

    def list_monitors(self) -> list[MonitorInfo]:
        raise NotImplementedError("UNVERIFIED")

    def capabilities(self, monitor_id: str) -> str:
        raise NotImplementedError("UNVERIFIED")

    def read_vcp(self, monitor_id: str, code: int) -> tuple[int, int]:
        raise NotImplementedError("UNVERIFIED")

    def write_vcp(self, monitor_id: str, code: int, value: int) -> bool:
        raise NotImplementedError("UNVERIFIED")


try:
    from dcal.ddc.win32 import Win32DdcBackend as _RealWin32

    Win32DdcBackend = _RealWin32  # type: ignore[misc,assignment]
except Exception:  # pragma: no cover
    pass


try:
    from dcal.ddc.controlmymonitor import ControlMyMonitorBackend as _RealCmm

    ControlMyMonitorBackend = _RealCmm  # type: ignore[misc,assignment]
except Exception:  # pragma: no cover
    pass
