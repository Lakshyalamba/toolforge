"""Enforce subprocess-aware line and branch floors from the Phase 0.1 baseline."""

import argparse
import json
from pathlib import Path

COVERAGE_FLOORS = {
    "core": (81.27, 71.91),
    "dspy": (84.22, 74.27),
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=COVERAGE_FLOORS)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()

    totals = json.loads(args.report.read_text(encoding="utf-8"))["totals"]
    min_lines, min_branches = COVERAGE_FLOORS[args.profile]
    lines = totals["num_statements"]
    branches = totals["num_branches"]
    if not lines or not branches:
        parser.error("the coverage report must contain lines and branches")

    line_percent = 100 * totals["covered_lines"] / lines
    branch_percent = 100 * totals["covered_branches"] / branches
    print(f"Line coverage {line_percent:.2f}% (minimum {min_lines:.2f}%)")
    print(f"Branch coverage {branch_percent:.2f}% (minimum {min_branches:.2f}%)")
    # Compare at the precision used by the audited baseline.
    return int(round(line_percent, 2) < min_lines or round(branch_percent, 2) < min_branches)


if __name__ == "__main__":
    raise SystemExit(main())
