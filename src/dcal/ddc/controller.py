"""High-level DDC controller (M4)."""

from __future__ import annotations

from typing import Any

from dcal.ddc.backend import DdcBackend
from dcal.ddc.safety import (
    VCP_WHITELIST,
    check_write_allowed,
    dump_backup,
    load_backup,
    write_with_retry,
)


class DdcController:
    def __init__(self, backend: DdcBackend) -> None:
        self.backend = backend

    def list_monitors(self) -> list[Any]:
        return self.backend.list_monitors()

    def capabilities(self, monitor_id: str) -> str:
        return self.backend.capabilities(monitor_id)

    def supports(self, monitor_id: str, code: int) -> bool:
        caps = self.capabilities(monitor_id)
        # If caps empty, assume supported for whitelist codes.
        if not caps:
            return code in VCP_WHITELIST
        return f"{code:02x}" in caps.lower() or f"{code:02X}" in caps

    def read(self, monitor_id: str, code: int) -> tuple[int, int]:
        return self.backend.read_vcp(monitor_id, code)

    def write(self, monitor_id: str, code: int, value: int, **kw: Any) -> bool:
        check_write_allowed(code)
        if not self.supports(monitor_id, code):
            raise ValueError(f"monitor does not report VCP 0x{code:02X}")
        return write_with_retry(self.backend, monitor_id, code, value, **kw)

    def backup(self, monitor_id: str, path: str) -> dict[str, Any]:
        return dump_backup(self.backend, monitor_id, path)

    def restore(self, monitor_id: str, path: str) -> None:
        data = load_backup(path)
        for code_str, info in data.get("values", {}).items():
            code = int(code_str, 16)
            try:
                check_write_allowed(code)
            except Exception:
                continue
            self.backend.write_vcp(monitor_id, code, int(info["current"]))
