import numpy as np

from dcal.capture import WebcamBackend


class _FakeCap:
    def __init__(self, opened=True, frames=None):
        self._opened = opened
        self._frames = frames if frames is not None else [np.zeros((4, 4, 3), dtype=np.uint8)]
        self._idx = 0
        self.released = False
        self.props: dict = {}

    def isOpened(self):
        return self._opened

    def read(self):
        if self._idx < len(self._frames):
            f = self._frames[self._idx]
            self._idx += 1
            return True, f
        return False, None

    def set(self, prop, value):
        self.props[prop] = value
        return True

    def release(self):
        self.released = True


class _FakeCv2:
    CAP_PROP_FRAME_WIDTH = 3
    CAP_PROP_FRAME_HEIGHT = 4

    def __init__(self, cap):
        self._cap = cap
        self.imwrite_calls = []

    def VideoCapture(self, *args, **kwargs):
        return self._cap

    def imwrite(self, path, frame):
        # create an empty file to mimic success
        with open(path, "wb") as fh:
            fh.write(b"x")
        self.imwrite_calls.append((path, frame))
        return True


def test_webcam_grab_success(monkeypatch, tmp_path):
    frames = [np.zeros((4, 4, 3), dtype=np.uint8) for _ in range(10)]
    cap = _FakeCap(frames=frames)
    fake = _FakeCv2(cap)
    monkeypatch.setattr("dcal.capture.webcam._import_cv2", lambda: fake)

    backend = WebcamBackend(index=0, warmup_frames=2, output_dir=str(tmp_path))
    path = backend.grab(wait_seconds=1.0)
    assert path is not None
    assert path.endswith(".png")
    from pathlib import Path

    assert Path(path).exists()
    assert cap.released is True


def test_webcam_grab_failure_not_opened(monkeypatch, tmp_path):
    cap = _FakeCap(opened=False)
    fake = _FakeCv2(cap)
    monkeypatch.setattr("dcal.capture.webcam._import_cv2", lambda: fake)

    backend = WebcamBackend(index=1, warmup_frames=0, output_dir=str(tmp_path))
    assert backend.grab(wait_seconds=0.1) is None


def test_webcam_grab_failure_imwrite(monkeypatch, tmp_path):
    cap = _FakeCap()
    fake = _FakeCv2(cap)
    fake.imwrite = lambda path, frame: False
    monkeypatch.setattr("dcal.capture.webcam._import_cv2", lambda: fake)

    backend = WebcamBackend(index=0, warmup_frames=0, output_dir=str(tmp_path))
    assert backend.grab(wait_seconds=1.0) is None


def test_webcam_sets_dimensions(monkeypatch, tmp_path):
    cap = _FakeCap()
    fake = _FakeCv2(cap)
    monkeypatch.setattr("dcal.capture.webcam._import_cv2", lambda: fake)

    backend = WebcamBackend(
        index=0, warmup_frames=0, width=640, height=480, output_dir=str(tmp_path)
    )
    backend.grab(wait_seconds=1.0)
    assert cap.props[fake.CAP_PROP_FRAME_WIDTH] == 640
    assert cap.props[fake.CAP_PROP_FRAME_HEIGHT] == 480
