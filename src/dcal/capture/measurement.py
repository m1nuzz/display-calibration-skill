"""Camera measurement pipeline (M5). UNVERIFIED on hardware."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


def srgb_to_linear(v: np.ndarray) -> np.ndarray:
    v = np.clip(v, 0.0, 1.0)
    out = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return out


@dataclass
class CameraCalibration:
    # 3x3 matrix camera linear RGB -> XYZ
    matrix: np.ndarray
    # Optional flat-field (vignetting) divisor image, same shape as frame.
    flat_field: np.ndarray | None = None


class CameraMeasurement:
    def __init__(self, calibration: CameraCalibration | None = None) -> None:
        self.calibration = calibration

    def load_image(self, path: str) -> np.ndarray:
        import cv2

        img = cv2.imread(path, cv2.IMREAD_COLOR)
        if img is None:
            raise FileNotFoundError(path)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        return img.astype(np.float32) / 255.0

    def average_frames(self, paths: list[str]) -> np.ndarray:
        frames = [self.load_image(p) for p in paths]
        if not frames:
            raise ValueError("no frames")
        return np.mean(np.stack(frames), axis=0)

    def subtract_black(self, frame: np.ndarray, black: np.ndarray | None) -> Any:
        if black is None:
            return frame
        return np.clip(frame - black, 0.0, None)

    def apply_flat_field(self, frame: np.ndarray) -> Any:
        if self.calibration is None or self.calibration.flat_field is None:
            return frame
        ff = self.calibration.flat_field
        ff = np.where(ff <= 1e-6, 1.0, ff)
        return frame / ff

    def measure_roi(self, frame: np.ndarray, roi: tuple[int, int, int, int]) -> np.ndarray:
        x, y, w, h = roi
        patch = frame[y : y + h, x : x + w]
        return patch.reshape(-1, 3).mean(axis=0)

    def to_xyz(self, rgb_linear: np.ndarray) -> Any:
        if self.calibration is None:
            return None
        return self.calibration.matrix @ rgb_linear

    def measure_patch(
        self,
        frame: np.ndarray,
        roi: tuple[int, int, int, int],
        black: np.ndarray | None = None,
    ) -> dict[str, Any]:
        fr = self.subtract_black(frame, black)
        fr = self.apply_flat_field(fr)
        rgb = self.measure_roi(fr, roi)
        rgb_lin = srgb_to_linear(rgb)
        xyz = self.to_xyz(rgb_lin)
        return {
            "rgb": rgb.tolist(),
            "rgb_linear": rgb_lin.tolist(),
            "xyz": xyz.tolist() if xyz is not None else None,
        }

    @staticmethod
    def fit_matrix(patches_rgb: np.ndarray, patches_xyz: np.ndarray) -> Any:
        # Solve M (3x3) such that M @ rgb = xyz for each sample. Least squares.
        # patches_rgb: (N,3), patches_xyz: (N,3)
        # M = (X^T X)^-1 X^T Y with X=rgb, Y=xyz, but M is 3x3: solve per output channel.
        M = np.linalg.lstsq(patches_rgb, patches_xyz, rcond=None)[0].T
        return M
