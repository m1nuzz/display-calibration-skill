"""Report generation (M6)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def build_report(
    tier: int,
    uncertainty: str,
    before: dict[str, Any],
    after: dict[str, Any],
    settings_changed: list[str],
    restore_command: str,
) -> dict[str, Any]:
    return {
        "timestamp": datetime.now(UTC).isoformat(),
        "tier": tier,
        "uncertainty": uncertainty,
        "before": before,
        "after": after,
        "settings_changed": settings_changed,
        "restore_command": restore_command,
    }


def write_report(report: dict[str, Any], out_dir: str | Path) -> tuple[Path, Path]:
    d = Path(out_dir)
    d.mkdir(parents=True, exist_ok=True)
    json_path = d / "report.json"
    md_path = d / "report.md"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md = f"""# Display Calibration Report

- Tier: {report['tier']}
- Uncertainty: {report['uncertainty']}
- Timestamp: {report['timestamp']}

## Settings changed
"""
    for s in report["settings_changed"]:
        md += f"- {s}\n"
    md += f"\n## Restore\n```\n{report['restore_command']}\n```\n"
    md_path.write_text(md, encoding="utf-8")
    return json_path, md_path
