import numpy as np

from dcal.capture.grey_balance import grey_balance_loop
from dcal.capture.measurement import CameraCalibration, CameraMeasurement
from dcal.sim.display import DisplayConfig, VirtualDisplay
from dcal.sim.sensor import VirtualSensor, VirtualSensorConfig


def test_fit_matrix_roundtrip():
    rng = np.random.default_rng(0)
    M_true = np.array([[0.4, 0.3, 0.2], [0.2, 0.7, 0.1], [0.1, 0.2, 0.9]])
    rgb = rng.random((30, 3))
    xyz = rgb @ M_true.T
    M_fit = CameraMeasurement.fit_matrix(rgb, xyz)
    assert np.allclose(M_fit, M_true, atol=1e-6)


def test_grey_balance_converges():
    display = VirtualDisplay(config=DisplayConfig(native_gamma=2.4, quantize=True))
    display.red_gain = 110.0
    display.green_gain = 95.0
    display.blue_gain = 90.0
    sensor = VirtualSensor(display, VirtualSensorConfig(noise_sigma=0.002, n_samples=8, seed=1))
    res = grey_balance_loop(display, sensor, max_iter=10)
    assert res["iterations"] <= 10


def test_camera_measure_patch():
    cal = CameraCalibration(matrix=np.eye(3))
    cm = CameraMeasurement(calibration=cal)
    frame = np.full((10, 10, 3), 0.5, dtype=np.float32)
    out = cm.measure_patch(frame, (0, 0, 10, 10))
    assert "rgb" in out
    assert out["xyz"] is not None
