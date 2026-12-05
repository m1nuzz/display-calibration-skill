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
    )
    print(json.dumps(result, indent=2))
    return 0 if result.get("converged", False) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="dcal", description="Display calibration toolkit")
    sub = parser.add_subparsers(dest="command")

    p_sim = sub.add_parser("sim", help="Run simulator calibration (M2)")
    p_sim.add_argument("--seed", type=int, default=0)
    p_sim.add_argument("--max-iter", type=int, default=50)
    p_sim.add_argument("--bad-start", action="store_true", default=True)
    p_sim.set_defaults(func=_cmd_sim)

    args = parser.parse_args(argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return 0
    result = args.func(args)
    return int(result)


if __name__ == "__main__":
    sys.exit(main())
