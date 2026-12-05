"""DDC/CI safety layer (M4)."""

from __future__ import annotations

import json
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any

# Whitelist of VCP codes the agent may write.
VCP_WHITELIST: set[int] = {0x10, 0x12, 0x14, 0x16, 0x18, 0x1A, 0x6C, 0x6E, 0x70}
# Hard-coded blocklist, not overridable.
VCP_BLOCKLIST: set[int] = {0x04, 0x08, 0x60, 0xD6}

VCP_NAMES: dict[int, str] = {
    0x10: "luminance",
    0x12: "contrast",
    0x14: "colour_preset",
    0x16: "red_gain",
    0x18: "green_gain",
    0x1A: "blue_gain",
    0x6C: "red_black_level",
    0x6E: "green_black_level",
    0x70: "blue_black_level",
}


class SafetyError(Exception):
    pass


def check_write_allowed(code: int) -> None:
    if code in VCP_BLOCKLIST:
        raise SafetyError(f"VCP 0x{code:02X} is blocklisted (hard-coded, not overridable)")
    if code not in VCP_WHITELIST:
        raise SafetyError(f"VCP 0x{code:02X} not in whitelist")


def dump_backup(backend: Any, monitor_id: str, path: str | Path) -> dict[str, Any]:
    """Read all whitelist VCP codes and save to JSON."""
    data: dict[str, Any] = {"monitor_id": monitor_id, "values": {}}
    for code in VCP_WHITELIST:
        try:
            cur, mx = backend.read_vcp(monitor_id, code)
            data["values"][f"0x{code:02X}"] = {"current": cur, "max": mx}
        except Exception:
            # Not supported by this monitor; skip.
            pass
    Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def load_backup(path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


@contextmanager
def auto_restore(backend: Any, monitor_id: str, backup_path: str | Path | None = None) -> Any:
    """Context manager: restore backup on exception or KeyboardInterrupt."""
    backup = None
    if backup_path is not None and Path(backup_path).exists():
        backup = load_backup(backup_path)
    try:
        yield
    except BaseException:
        if backup is not None:
            for code_str, info in backup.get("values", {}).items():
                code = int(code_str, 16)
                try:
                    backend.write_vcp(monitor_id, code, int(info["current"]))
                except Exception:
                    pass
        raise


def write_with_retry(
    backend: Any,
    monitor_id: str,
    code: int,
    value: int,
    *,
    max_retries: int = 3,
    delay: float = 0.2,
    rate_limit: float = 0.1,
) -> bool:
    check_write_allowed(code)
    last = False
    for _attempt in range(max_retries):
        try:
            ok = backend.write_vcp(monitor_id, code, value)
            last = bool(ok)
            if ok:
                # read back verify
                cur, _ = backend.read_vcp(monitor_id, code)
                if cur == value:
                    time.sleep(rate_limit)
                    return True
        except Exception:
            last = False
        time.sleep(delay)
    time.sleep(rate_limit)
    return last
