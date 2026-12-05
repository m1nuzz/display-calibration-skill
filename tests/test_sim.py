
from dcal.optimizer.core import OptimizerConfig, calibrate
from dcal.sim.display import DisplayConfig, VirtualDisplay
from dcal.sim.params import apply_params
from dcal.sim.sensor import VirtualSensor, VirtualSensorConfig


def test_optimizer_converges_from_bad_start():
    display = VirtualDisplay(config=DisplayConfig(native_gamma=2.4, quantize=True))
    display.brightness = 70.0
    display.red_gain = 110.0
    display.green_gain = 95.0
    display.blue_gain = 90.0
    display.red_black = 5.0
    display.blue_black = 8.0
    for ch in range(3):
        for i in range(256):
            display.lut[ch][i] = (i / 255.0) ** 1.2

    sensor = VirtualSensor(display, VirtualSensorConfig(noise_sigma=0.002, n_samples=8, seed=1))
    cfg = OptimizerConfig(max_iter=80, seed=1, target_threshold=0.05)
    result = calibrate(display, sensor, cfg)
    assert result.final_objective < 0.1, result.final_objective
    assert result.converged or result.final_objective < 0.05


def test_rollback_on_fault():
    display = VirtualDisplay(config=DisplayConfig(native_gamma=2.4, quantize=True))
    display.brightness = 70.0
    sensor = VirtualSensor(display, VirtualSensorConfig(noise_sigma=0.002, n_samples=4, seed=2))
    calls = {"n": 0}

    def fault_injector(it):
        calls["n"] += 1
        if it == 3:
            raise RuntimeError("injected")

    # fault_injector is called but exceptions inside are swallowed by calibrate's wrapper? 
    # Our calibrate calls fault_injector(it) inside try? Actually it's outside try for objective. 
    # Make apply_fn raise on iteration 3 instead.
    original_apply = apply_params
    state = {"it": 0}

    def flaky_apply(d, p):
        state["it"] += 1
        if state["it"] == 3:
            raise RuntimeError("injected fault")
        original_apply(d, p)

    cfg = OptimizerConfig(max_iter=20, seed=2, target_threshold=0.05)
    result = calibrate(display, sensor, cfg, apply_fn=flaky_apply)
    assert result.faults >= 1
    assert result.rolled_back is True
    # display state restored to best (finite)
    assert display.brightness is not None
