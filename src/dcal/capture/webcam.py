"""Webcam capture backend (M5): OpenCV VideoCapture, including iPhone-as-webcam.

This backend grabs a single frame from a (web)camera and writes it to disk so
the rest of the pipeline (measurement, verification) can consume it like any
other captured image.

Works with any UVC camera, including iPhone-as-webcam apps such as
Camo/DroidCam/EpocCam/iVCam. Manual exposure/white-balance should be set in
the camera app; this backend only attempts best-effort OpenCV property sets.
"""

from __future__ import annotations

import tempfile
import time
from pathlib import Path
from typing import Any


def _import_cv2() -> Any:
    try:
        import cv2

        return cv2
    except ImportError as exc:  # pragma: no cover - exercised only without opencv
        raise ImportError(
            "opencv-python is required for WebcamBackend; "
            "install with `pip install dcal[camera]`"
        ) from exc


class WebcamBackend:
    def __init__(
        self,
        index: int = 0,
        warmup_frames: int = 5,
        settle_seconds: float = 0.0,
        width: int | None = None,
        height: int | None = None,
        output_dir: str | None = None,
        backend: int | None = None,
    ) -> None:
        self.index = index
        self.warmup_frames = warmup_frames
        self.settle_seconds = settle_seconds
        self.width = width
        self.height = height
        self.backend = backend
        if output_dir is None:
            self.output_dir = Path(tempfile.mkdtemp(prefix="dcal_cam_"))
        else:
            self.output_dir = Path(output_dir)

    def _open(self, cv2: Any) -> Any:
        if self.backend is None:
            cap = cv2.VideoCapture(self.index)
        else:
            cap = cv2.VideoCapture(self.index, self.backend)
        if self.width is not None:
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, float(self.width))
        if self.height is not None:
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, float(self.height))
        return cap

    def grab(self, wait_seconds: float = 10.0) -> str | None:
        cv2 = _import_cv2()
        deadline = time.time() + wait_seconds
        cap = self._open(cv2)
        try:
            if not cap.isOpened():
                return None
            for _ in range(self.warmup_frames):
                cap.read()
            if self.settle_seconds > 0:
                time.sleep(self.settle_seconds)

            frame = None
            attempts = 0
            while time.time() < deadline:
                ok, candidate = cap.read()
                if ok and candidate is not None:
                    frame = candidate
                    break
                attempts += 1
                if attempts > 10:
                    break
                time.sleep(0.1)

            if frame is None:
                return None

            self.output_dir.mkdir(parents=True, exist_ok=True)
            path = self.output_dir / f"capture_{int(time.time() * 1000)}.png"
            ok = cv2.imwrite(str(path), frame)
            if not ok:
                return None
            return str(path)
        finally:
            cap.release()
