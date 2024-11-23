"""Collect verified engine test counts, coverage, and benchmark metrics into engine-figures.json."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def count_unit_tests() -> int:
    unit_bin = ROOT / "build" / "unit_tests"
    res = subprocess.run([str(unit_bin), "--count"], capture_output=True, text=True, check=True)
    return int(res.stdout.strip())


def count_pytest_cases() -> int:
    res = subprocess.run(
        ["uv", "run", "--project", "tests/functional", "pytest", "tests/functional", "--collect-only", "-q"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    for line in reversed(res.stdout.splitlines()):
        parts = line.strip().split()
        if len(parts) >= 2 and parts[0].isdigit() and "test" in parts[1]:
            return int(parts[0])
    raise RuntimeError(f"Unable to parse pytest test count from:\n{res.stdout}")


def count_puzzles() -> int:
    puzzles: list[Any] = json.loads((ROOT / "tests" / "puzzles" / "tactics.json").read_text(encoding="utf-8"))
    return len(puzzles)


def read_coverage() -> tuple[int, int]:
    cov_path = ROOT / "build" / "coverage.json"
    if not cov_path.is_file():
        return 0, 0
    data: dict[str, Any] = json.loads(cov_path.read_text(encoding="utf-8"))
    lines = round(float(data.get("line_percent", 0.0)))
    branches = round(float(data.get("branch_percent", 0.0)))
    return lines, branches


def read_rules_metrics() -> tuple[float, float]:
    rules_path = ROOT / "rules.json"
    if not rules_path.is_file():
        return 0.0, 0.0
    data: dict[str, Any] = json.loads(rules_path.read_text(encoding="utf-8"))
    return float(data.get("peakRssMb", 0.0)), float(data.get("avgTurnMs", 0.0))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "engine-figures.json")
    args = parser.parse_args()

    cov_lines, cov_branches = read_coverage()
    peak_rss_mb, avg_turn_ms = read_rules_metrics()

    figures = {
        "unitTests": count_unit_tests(),
        "functionalTests": count_pytest_cases(),
        "tacticalPuzzles": count_puzzles(),
        "coverageLines": cov_lines,
        "coverageBranches": cov_branches,
        "peakRssMb": peak_rss_mb,
        "avgTurnMs": avg_turn_ms,
    }
    args.output.write_text(json.dumps(figures, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}: {json.dumps(figures)}")


if __name__ == "__main__":
    main()
