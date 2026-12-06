"""Thin CLI entry point for dcal."""

from __future__ import annotations

import argparse
import json
import sys


def _cmd_sim(args: argparse.Namespace) -> int:
    from dcal.sim.run import run_sim

    result = run_sim(
        seed=args.seed,
        max_iter=args.max_iter,
        bad_start=args.bad_start,
        native_gamma=args.native_gamma,
        white_xy=(args.white_x, args.white_y),
        noise_sigma=args.noise,
        ddc_lag_ms=args.ddc_lag_ms,
        settle_ms=args.settle_ms,
        quantize=not args.no_quantize,
        fault_at=args.fault_at,
    )
    print(json.dumps(result, indent=2))
    return 0 if result.get("converged", False) else 1


def _cmd_argyll_detect(args: argparse.Namespace) -> int:
    from dcal import argyll

    print(json.dumps(argyll.detect_argyll(), indent=2))
    return 0


def _cmd_hdr_check(args: argparse.Namespace) -> int:
    from dcal.hdr import get_display_color_space, is_hdr_enabled

    payload = {"color_space": get_display_color_space(), "hdr_enabled": is_hdr_enabled()}
    print(json.dumps(payload, indent=2))
    return 0 if not is_hdr_enabled() else 1


def _cmd_webcam_grab(args: argparse.Namespace) -> int:
    from dcal.capture.webcam import WebcamBackend

    backend = WebcamBackend(
        index=args.index,
        warmup_frames=args.warmup,
        width=args.width,
        height=args.height,
        output_dir=args.out,
    )
    path = backend.grab(wait_seconds=10.0)
    print(json.dumps({"path": path}, indent=2))
    return 0 if path else 1


def _cmd_verify_sim(args: argparse.Namespace) -> int:
    from dcal.sim.display import DisplayConfig, VirtualDisplay
    from dcal.sim.sensor import VirtualSensor, VirtualSensorConfig
    from dcal.verify import verify

    display = VirtualDisplay(config=DisplayConfig(native_gamma=2.4, quantize=True))
    sensor = VirtualSensor(
        display, VirtualSensorConfig(noise_sigma=0.002, n_samples=8, seed=args.seed)
    )
    res = verify(display, sensor, tier=2)
    print(json.dumps(res, indent=2, default=str))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="dcal", description="Display calibration toolkit")
    sub = parser.add_subparsers(dest="command")

    p_sim = sub.add_parser("sim", help="Run simulator calibration (M2)")
    p_sim.add_argument("--seed", type=int, default=0)
    p_sim.add_argument("--max-iter", type=int, default=50)
    p_sim.add_argument(
        "--bad-start",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Start from a deliberately wrong display state (default: true)",
    )
    p_sim.add_argument("--native-gamma", type=float, default=2.4)
    p_sim.add_argument("--white-x", type=float, default=0.31271)
    p_sim.add_argument("--white-y", type=float, default=0.32902)
    p_sim.add_argument("--noise", type=float, default=0.003)
    p_sim.add_argument("--ddc-lag-ms", type=float, default=0.0)
    p_sim.add_argument("--settle-ms", type=float, default=0.0)
    p_sim.add_argument("--no-quantize", action="store_true")
    p_sim.add_argument("--fault-at", type=int, default=None)
    p_sim.set_defaults(func=_cmd_sim)

    p_ad = sub.add_parser("argyll-detect", help="Detect ArgyllCMS tools")
    p_ad.set_defaults(func=_cmd_argyll_detect)

    p_hc = sub.add_parser("hdr-check", help="Detect HDR (v1 is SDR-only)")
    p_hc.set_defaults(func=_cmd_hdr_check)

    p_vs = sub.add_parser("verify-sim", help="Run verification on simulator")
    p_vs.add_argument("--seed", type=int, default=0)
    p_vs.set_defaults(func=_cmd_verify_sim)

    p_wc = sub.add_parser("webcam-grab", help="Grab a single frame from a webcam")
    p_wc.add_argument("--index", type=int, default=0)
    p_wc.add_argument("--out", default=None)
    p_wc.add_argument("--warmup", type=int, default=5)
    p_wc.add_argument("--width", type=int, default=None)
    p_wc.add_argument("--height", type=int, default=None)
    p_wc.set_defaults(func=_cmd_webcam_grab)

    args = parser.parse_args(argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return 0
    result = args.func(args)
    return int(result)


if __name__ == "__main__":
    sys.exit(main())
