"""DDC/CI safety layer (M4)."""

from __future__ import annotations

import json
import re
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from dcal.ddc.vcp_names import VCP_NAMES as _VCP_NAMES

# Whitelist of VCP codes the agent may write.
VCP_WHITELIST: set[int] = {0x10, 0x12, 0x14, 0x16, 0x18, 0x1A, 0x6C, 0x6E, 0x70}
# Hard-coded blocklist, not overridable.
VCP_BLOCKLIST: set[int] = {0x04, 0x08, 0x60, 0xD6}

# Preferred (human-friendly) names for whitelisted codes override generic spec names.
VCP_NAMES: dict[int, str] = dict(_VCP_NAMES)
VCP_NAMES.update(
    {
        0x10: "Luminance (Brightness)",
        0x12: "Contrast",
        0x14: "Colour Preset",
        0x16: "Red Gain",
        0x18: "Green Gain",
        0x1A: "Blue Gain",
        0x6C: "Red Black Level",
        0x6E: "Green Black Level",
        0x70: "Blue Black Level",
    }
)


class SafetyError(Exception):
    pass


def check_write_allowed(code: int) -> None:
    if code in VCP_BLOCKLIST:
        raise SafetyError(f"VCP 0x{code:02X} is blocklisted (hard-coded, not overridable)")
    if code not in VCP_WHITELIST:
        raise SafetyError(f"VCP 0x{code:02X} not in whitelist")


def parse_vcp_codes(capabilities: str) -> list[int]:
    """Extract top-level VCP codes from a capabilities string."""
    m = re.search(r"vcp\s*\((.*)\)", capabilities, re.IGNORECASE | re.DOTALL)
    if not m:
        return []
    inner = m.group(1)
    # Remove parenthesized value lists to get only top-level codes.
    inner = re.sub(r"\([^)]*\)", " ", inner)
    codes = []
    for tok in inner.split():
        tok = tok.strip()
        if re.fullmatch(r"[0-9A-Fa-f]{2}", tok):
            codes.append(int(tok, 16))
    # de-dup preserving order
    seen: set[int] = set()
    out: list[int] = []
    for c in codes:
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out


def dump_backup(backend: Any, monitor_id: str, path: str | Path) -> dict[str, Any]:
    """Read all supported VCP codes (full dump) and save to JSON.

    Reads every VCP code reported in the monitor's capabilities string.
    Restore applies only whitelisted codes (see restore).
    """
    codes: list[int] = []
    try:
        codes = parse_vcp_codes(backend.capabilities(monitor_id))
    except Exception:
        codes = []
    if not codes:
        codes = sorted(VCP_WHITELIST)
    data: dict[str, Any] = {"monitor_id": monitor_id, "values": {}}
    for code in codes:
        try:
            cur, mx = backend.read_vcp(monitor_id, code)
            data["values"][f"0x{code:02X}"] = {
                "name": VCP_NAMES.get(code, f"VCP 0x{code:02X}"),
                "current": cur,
                "max": mx,
            }
        except Exception:
            # Not readable on this monitor; skip.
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
                if code not in VCP_WHITELIST:
                    continue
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
                cur, _ = backend.read_vcp(monitor_id, code)
                if cur == value:
                    time.sleep(rate_limit)
                    return True
        except Exception:
            last = False
        time.sleep(delay)
    time.sleep(rate_limit)
    return last
