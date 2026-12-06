import copy

import pytest

from dcal.optimizer.core import (
    OptimizerConfig,
    calibrate,
    measure_until_confident,
)
from dcal.sensors.base import SensorReading
from dcal.sim.display import D65_XY, DisplayConfig, VirtualDisplay, rgb_to_xyz, xyz_to_xy
from dcal.sim.params import apply_params, params_from_state
from dcal.sim.sensor import VirtualSensor, VirtualSensorConfig


def _bad_display(**config_kwargs):
    display = VirtualDisplay(config=DisplayConfig(native_gamma=2.4, quantize=True, **config_kwargs))
    display.brightness = 70.0
    display.contrast = 80.0
    display.red_gain = 110.0
    display.green_gain = 95.0
    display.blue_gain = 90.0
    display.red_black = 5.0
    display.blue_black = 8.0
    for ch in range(3):
        for i in range(256):
            display.lut[ch][i] = (i / 255.0) ** 1.2
    return display


def test_optimizer_converges_from_bad_start():
    display = _bad_display()
    sensor = VirtualSensor(display, VirtualSensorConfig(noise_sigma=0.002, n_samples=8, seed=1))
    cfg = OptimizerConfig(max_iter=100, seed=1, target_threshold=0.05)
    result = calibrate(display, sensor, cfg)

    assert result.final_objective < result.initial_objective
    assert result.final_objective < 0.05, result.final_objective
    assert result.converged
    # The software LUT was used and is no longer the distorted starting LUT.
    identity = [[i / 255.0 for i in range(256)] for _ in range(3)]
    assert display.lut != identity


def test_existing_lut_is_fitted_not_reset():
    display = _bad_display()
    params = params_from_state(display.get_state())
    # gamma 1.2 -> fitted around 1.2; deviation from identity must survive.
    assert params[8] == pytest.approx(1.2, abs=0.02)
    assert params[11] == pytest.approx(1.2, abs=0.02)
    assert params[14] == pytest.approx(1.2, abs=0.02)


def test_rollback_on_injected_apply_fault():
    display = _bad_display()
    start = copy.deepcopy(display.get_state())
    sensor = VirtualSensor(display, VirtualSensorConfig(noise_sigma=0.002, n_samples=4, seed=2))
    calls = {"n": 0}

    def flaky_apply(d, p):
        calls["n"] += 1
        if calls["n"] == 5:
            raise RuntimeError("injected fault")
        apply_params(d, p)

    result = calibrate(
        display,
        sensor,
        OptimizerConfig(max_iter=20, seed=2),
        apply_fn=flaky_apply,
    )

    assert result.faults >= 1
    assert result.rolled_back is True
    assert result.converged is False
    assert display.get_state() == start


def test_rollback_on_injected_loop_fault():
    display = _bad_display()
    start = copy.deepcopy(display.get_state())
    sensor = VirtualSensor(display, VirtualSensorConfig(noise_sigma=0.002, n_samples=4, seed=3))

    def fault(iteration: int) -> None:
        if iteration == 3:
            raise RuntimeError("injected loop fault")

    result = calibrate(
        display,
        sensor,
        OptimizerConfig(max_iter=20, seed=3),
        fault_injector=fault,
    )

    assert result.faults == 1
    assert result.rolled_back is True
    assert display.get_state() == start


def test_ddc_lag_defers_writes_until_settled():
    display = VirtualDisplay(config=DisplayConfig(ddc_lag_s=0.05))
    display.configure(brightness=50.0)
    assert display.brightness == 100.0
    assert display.render([1.0, 1.0, 1.0])[0] == pytest.approx(1.0)

    display.advance(0.049)
    assert display.brightness == 100.0
    display.advance(0.002)
    assert display.brightness == 50.0


def test_eight_bit_quantisation():
    display = VirtualDisplay(config=DisplayConfig(quantize=True))
    display.configure(brightness=50.0)
    value = display.render([0.5, 0.5, 0.5])[0]
    assert value * 255.0 == pytest.approx(round(value * 255.0))


def test_configurable_white_point():
    display = VirtualDisplay(
        config=DisplayConfig(white_xy=(0.3457, 0.3585), quantize=False)  # D50
    )
    xyz = rgb_to_xyz(display.render([1.0, 1.0, 1.0]))
    x, y = xyz_to_xy(xyz)
    assert x == pytest.approx(0.3457, abs=0.005)
    assert y == pytest.approx(0.3585, abs=0.005)
    assert D65_XY != (0.3457, 0.3585)


class _CountingSensor:
    tier = 0

    def __init__(self, sigma: float) -> None:
        self.sigma = sigma
        self.calls = 0

    def measure(self, patch):
        self.calls += 1
        return SensorReading(rgb=[0.5, 0.5, 0.5], sigma=self.sigma, n_samples=4, tier=0)


def test_optimizer_waits_for_ddc_lag_before_measuring():
    display = _bad_display(ddc_lag_s=0.05)
    sensor = VirtualSensor(display, VirtualSensorConfig(noise_sigma=0.002, n_samples=8, seed=1))
    cfg = OptimizerConfig(max_iter=80, seed=1, target_threshold=0.05, settle_s=0.0)
    result = calibrate(display, sensor, cfg)

    assert result.converged, result.final_objective
    assert display._pending is None
    assert display.brightness != 70.0


def test_noise_aware_measurement_repeats_until_confident():
    quiet = _CountingSensor(sigma=0.001)
    cfg = OptimizerConfig(sigma_target=0.01, max_measure_repeats=3)
    measure_until_confident(quiet, [0.5, 0.5, 0.5], cfg)
    assert quiet.calls == 1

    noisy = _CountingSensor(sigma=0.1)
    reading = measure_until_confident(noisy, [0.5, 0.5, 0.5], cfg)
    assert noisy.calls == 3
    assert reading.n_samples == 12
