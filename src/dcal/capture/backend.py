"""Capture backend interface (M5)."""

from __future__ import annotations

from typing import Protocol


class CaptureBackend(Protocol):
    def grab(self) -> str | None:
        """Return path to a captured image file, or None."""
        ...
