"""Win32 DDC/CI backend (UNVERIFIED on hardware)."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from typing import Any, cast

from dcal.ddc.backend import MonitorInfo


class PHYSICAL_MONITOR(ctypes.Structure):
    _fields_ = [
        ("hPhysicalMonitor", wintypes.HANDLE),
        ("szPhysicalMonitorDescription", wintypes.WCHAR * 128),
    ]


class Win32DdcBackend:
    def __init__(self) -> None:
        import sys

        if sys.platform != "win32":
            raise RuntimeError("Windows only")
        windll = getattr(ctypes, "windll", None)
        if windll is None:
            raise RuntimeError("Windows only")
        self._user32: Any = windll.user32
        self._dxva2: Any = windll.dxva2
        self._monitors: list[dict[str, Any]] = []
        self._enum()

    def _enum(self) -> None:
        winfunctype = getattr(ctypes, "WINFUNCTYPE", None)
        if winfunctype is None:
            raise RuntimeError("Windows only")
        MONITORENUMPROC = winfunctype(
            wintypes.BOOL,
            wintypes.HMONITOR,
            wintypes.HDC,
            ctypes.POINTER(wintypes.RECT),
            wintypes.LPARAM,
        )

        hmons: list[wintypes.HMONITOR] = []

        def cb(hmon: Any, hdc: Any, lprect: Any, lparam: Any) -> bool:
            hmons.append(hmon)
            return True

        self._user32.EnumDisplayMonitors(None, None, MONITORENUMPROC(cb), 0)
        idx = 0
        for hmon in hmons:
            count = wintypes.DWORD(0)
            self._dxva2.GetNumberOfPhysicalMonitorsFromHMONITOR(hmon, ctypes.byref(count))
            if count.value == 0:
                continue
            arr = (PHYSICAL_MONITOR * count.value)()
            self._dxva2.GetPhysicalMonitorsFromHMONITOR(hmon, count.value, arr)
            for i in range(count.value):
                pm = arr[i]
                name = (pm.szPhysicalMonitorDescription or "").strip() or f"Monitor{idx}"
                mid = f"{idx}:{i}"
                self._monitors.append({"id": mid, "name": name, "handle": pm.hPhysicalMonitor})
                idx += 1

    def list_monitors(self) -> list[MonitorInfo]:
        return [MonitorInfo(str(m["id"]), str(m["name"])) for m in self._monitors]

    def _handle(self, monitor_id: str) -> int:
        for m in self._monitors:
            if str(m["id"]) == monitor_id:
                return cast(int, m["handle"])
        raise KeyError(monitor_id)

    def capabilities(self, monitor_id: str) -> str:
        h = self._handle(monitor_id)
        length = wintypes.DWORD(0)
        ok = self._dxva2.GetCapabilitiesStringLength(h, ctypes.byref(length))
        if not ok or length.value == 0:
            return ""
        buf = ctypes.create_string_buffer(length.value)
        ok = self._dxva2.CapabilitiesRequestAndCapabilitiesReply(h, buf, length.value)
        if not ok:
            return ""
        return buf.value.decode("ascii", errors="replace")

    def read_vcp(self, monitor_id: str, code: int) -> tuple[int, int]:
        h = self._handle(monitor_id)
        vct = wintypes.DWORD(0)
        cur = wintypes.DWORD(0)
        mx = wintypes.DWORD(0)
        ok = self._dxva2.GetVCPFeatureAndVCPFeatureReply(
            h, code, ctypes.byref(vct), ctypes.byref(cur), ctypes.byref(mx)
        )
        if not ok:
            raise OSError(f"GetVCPFeatureAndVCPFeatureReply failed for 0x{code:02X}")
        return int(cur.value), int(mx.value)

    def write_vcp(self, monitor_id: str, code: int, value: int) -> bool:
        h = self._handle(monitor_id)
        ok = self._dxva2.SetVCPFeature(h, code, value)
        return bool(ok)
