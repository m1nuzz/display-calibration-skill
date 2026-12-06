#!/usr/bin/env python3
"""Run the simulator calibration loop and print its JSON result.

Thin wrapper around ``dcal sim``. Requires the toolkit to be installed
(``pip install -e .`` from the repo root). Exit codes match ``dcal sim``:
0 = converged, 1 = not converged or rolled back.
"""

from __future__ import annotations

import sys

from dcal.cli import main as dcal_main


def main(argv: list[str] | None = None) -> int:
    return dcal_main(["sim", *(sys.argv[1:] if argv is None else argv)])


if __name__ == "__main__":
    raise SystemExit(main())
