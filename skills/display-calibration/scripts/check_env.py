#!/usr/bin/env python3
"""Print a JSON environment report for the display-calibration skill.

This is a thin wrapper: it does not probe displays or change any setting.
Requires the toolkit to be importable (``pip install -e .`` from the repo root).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import platform
import shutil
import sys
from importlib.metadata import PackageNotFoundError, version


def _tool_path(name: str) -> str | None:
    path = shutil.which(name)
    if path is None and platform.system() == "Windows" and not name.lower().endswith(".exe"):
        path = shutil.which(name + ".exe")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Report display-calibration environment")
    parser.add_argument("--json", action="store_true", help="JSON output (default)")
    parser.parse_args(argv)

    try:
        dcal_version: str | None = version("display-calibration-skill")
    except PackageNotFoundError:
        dcal_version = None

    argyll_tools = ["spotread", "dispcal", "dispread", "dispwin", "colprof"]
    payload = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "dcal_installed": importlib.util.find_spec("dcal") is not None,
        "dcal_version": dcal_version,
        "argyll": {name: _tool_path(name) for name in argyll_tools},
        "argyll_available": all(_tool_path(name) for name in argyll_tools),
        "controlmymonitor": _tool_path("ControlMyMonitor"),
        "opencv_available": importlib.util.find_spec("cv2") is not None,
    }
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
