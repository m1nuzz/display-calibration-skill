"""Fullscreen borderless pattern window (M5). Uses tkinter (stdlib).

Multi-monitor is best-effort; v1 is SDR-only.
"""

from __future__ import annotations

import ctypes
import sys
import tkinter as tk
from ctypes import wintypes
from typing import Any


def _monitor_rects() -> list[tuple[int, int, int, int]]:
    if sys.platform != "win32":
        return []
    rects: list[tuple[int, int, int, int]] = []
    try:
        user32 = ctypes.windll.user32
        MONITORENUMPROC = ctypes.WINFUNCTYPE(
            wintypes.BOOL,
            wintypes.HMONITOR,
            wintypes.HDC,
            ctypes.POINTER(wintypes.RECT),
            wintypes.LPARAM,
        )

        def cb(hmon: Any, hdc: Any, lprect: Any, lparam: Any) -> bool:
            r = lprect.contents
            rects.append((int(r.left), int(r.top), int(r.right - r.left), int(r.bottom - r.top)))
            return True

        user32.EnumDisplayMonitors(None, None, MONITORENUMPROC(cb), 0)
    except Exception:
        return []
    return rects


class PatternWindow:
    def __init__(
        self, display_index: int = 0, patch_size: int = 256, surround: str = "black"
    ) -> None:
        self.display_index = display_index
        self.patch_size = patch_size
        self.surround = surround
        self.root: tk.Tk | None = None
        self.canvas: tk.Canvas | None = None

    def open(self) -> None:
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.configure(bg=self.surround)
        self.canvas = tk.Canvas(self.root, bg=self.surround, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        rects = _monitor_rects()
        if rects and 0 <= self.display_index < len(rects):
            x, y, w, h = rects[self.display_index]
            self.root.geometry(f"{w}x{h}+{x}+{y}")
        else:
            self.root.attributes("-fullscreen", True)
        self.root.update()

    def show_color(self, rgb: tuple[int, int, int]) -> None:
        if self.root is None or self.canvas is None:
            self.open()
        assert self.root is not None and self.canvas is not None
        self.canvas.delete("patch")
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        x0 = (w - self.patch_size) // 2
        y0 = (h - self.patch_size) // 2
        color = "#{:02x}{:02x}{:02x}".format(*tuple(int(c) for c in rgb))
        self.canvas.create_rectangle(
            x0,
            y0,
            x0 + self.patch_size,
            y0 + self.patch_size,
            fill=color,
            outline=color,
            tags="patch",
        )
        self.root.update()

    def close(self) -> None:
        if self.root is not None:
            try:
                self.root.destroy()
            except Exception:
                pass
            self.root = None
            self.canvas = None

    def wait(self, ms: int = 1000) -> None:
        if self.root is not None:
            self.root.after(ms, self.root.quit)
            self.root.mainloop()
