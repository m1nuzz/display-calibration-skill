"""Folder-watch capture backend (M5): native camera app -> watched folder."""

from __future__ import annotations

import time
from pathlib import Path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".dng", ".raw"}


class FolderWatchBackend:
    def __init__(self, folder: str, stability_seconds: float = 1.0) -> None:
        self.folder = Path(folder)
        self.stability_seconds = stability_seconds
        self._seen: set[str] = set()

    def _candidates(self) -> list[Path]:
        if not self.folder.exists():
            return []
        out = []
        for p in self.folder.iterdir():
            if p.is_file() and p.suffix.lower() in IMAGE_EXTS:
                out.append(p)
        return sorted(out, key=lambda p: p.stat().st_mtime)

    def grab(self, wait_seconds: float = 10.0) -> str | None:
        deadline = time.time() + wait_seconds
        while time.time() < deadline:
            cands = self._candidates()
            new = [p for p in cands if str(p) not in self._seen]
            if new:
                p = new[-1]
                # wait for file stability
                size1 = p.stat().st_size
                time.sleep(self.stability_seconds)
                size2 = p.stat().st_size if p.exists() else 0
                if size1 == size2 and size2 > 0:
                    self._seen.add(str(p))
                    return str(p)
            time.sleep(0.5)
        return None
