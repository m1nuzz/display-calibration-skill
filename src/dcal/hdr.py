"""HDR detection helper (Windows). v1 is SDR-only."""

from __future__ import annotations

import ctypes
import sys
from typing import Any

# DXGI_COLOR_SPACE_TYPE values that imply an HDR transfer function.
HDR_COLOR_SPACES: set[int] = {12, 13, 14, 15, 17, 18, 19}


class _GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", ctypes.c_uint32),
        ("Data2", ctypes.c_uint16),
        ("Data3", ctypes.c_uint16),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class _DXGI_OUTPUT_DESC1(ctypes.Structure):
    _fields_ = [
        ("DeviceName", ctypes.c_wchar * 32),
        ("DesktopCoordinates", ctypes.c_long * 4),
        ("AttachedToDesktop", ctypes.c_int),
        ("Rotation", ctypes.c_int),
        ("Monitor", ctypes.c_void_p),
        ("BitsPerColor", ctypes.c_uint),
        ("ColorSpace", ctypes.c_int),
        ("RedPrimary", ctypes.c_float * 2),
        ("GreenPrimary", ctypes.c_float * 2),
        ("BluePrimary", ctypes.c_float * 2),
        ("WhitePoint", ctypes.c_float * 2),
        ("MinLuminance", ctypes.c_float),
        ("MaxLuminance", ctypes.c_float),
        ("MaxFullFrameLuminance", ctypes.c_float),
    ]


def _make_guid(text: str) -> _GUID:
    import uuid

    u = uuid.UUID(text)
    g = _GUID()
    g.Data1 = u.fields[0]
    g.Data2 = u.fields[1]
    g.Data3 = u.fields[2]
    for i, b in enumerate(u.bytes[8:]):
        g.Data4[i] = b
    return g


def _vtable(ptr: Any, index: int) -> Any:
    vt_raw = ctypes.cast(int(ptr), ctypes.POINTER(ctypes.c_void_p)).contents.value
    assert vt_raw is not None
    vt = int(vt_raw)
    arr = ctypes.cast(vt, ctypes.POINTER(ctypes.c_void_p))
    return arr[index]


def get_display_color_space() -> int | None:
    """Return the DXGI color space of the first attached output, or None."""
    if sys.platform != "win32":
        return None
    try:
        dxgi = getattr(ctypes, "windll", None)
        if dxgi is None:
            return None
        dxgi = dxgi.dxgi
        factory_iid = _make_guid("770aae78-f26f-4dba-a829-253c83d1b387")
        factory = ctypes.c_void_p()
        hr = dxgi.CreateDXGIFactory1(ctypes.byref(factory_iid), ctypes.byref(factory))
        if hr != 0 or not factory.value:
            return None

        # EnumAdapters1 -> 0..N
        for ai in range(16):
            adapter = ctypes.c_void_p()
            proto_ea = ctypes.WINFUNCTYPE(
                ctypes.c_long, ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)
            )
            hr = proto_ea(_vtable(factory.value, 12))(factory, ai, ctypes.byref(adapter))
            if hr != 0 or not adapter.value:
                break
            for oi in range(16):
                output = ctypes.c_void_p()
                proto_eo = ctypes.WINFUNCTYPE(
                    ctypes.c_long, ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)
                )
                hr = proto_eo(_vtable(adapter.value, 7))(adapter, oi, ctypes.byref(output))
                if hr != 0 or not output.value:
                    break
                iid6 = _make_guid("068346e8-aaec-4b84-add7-137f513f77a1")
                out6 = ctypes.c_void_p()
                proto_qi = ctypes.WINFUNCTYPE(
                    ctypes.c_long,
                    ctypes.c_void_p,
                    ctypes.POINTER(_GUID),
                    ctypes.POINTER(ctypes.c_void_p),
                )
                hr = proto_qi(_vtable(output.value, 0))(
                    output, ctypes.byref(iid6), ctypes.byref(out6)
                )
                if hr != 0 or not out6.value:
                    continue
                proto_desc = ctypes.WINFUNCTYPE(
                    ctypes.c_long,
                    ctypes.c_void_p,
                    ctypes.POINTER(_DXGI_OUTPUT_DESC1),
                )
                desc = _DXGI_OUTPUT_DESC1()
                hr = proto_desc(_vtable(out6.value, 27))(out6, ctypes.byref(desc))
                if hr == 0 and desc.AttachedToDesktop:
                    return int(desc.ColorSpace)
    except (OSError, AttributeError, ValueError):
        return None
    return None


def is_hdr_enabled() -> bool:
    cs = get_display_color_space()
    return cs is not None and cs in HDR_COLOR_SPACES


def require_sdr() -> None:
    if is_hdr_enabled():
        raise RuntimeError("HDR is enabled; v1 supports SDR only. Disable HDR in Windows settings.")
