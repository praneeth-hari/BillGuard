"""Check eval/results/latest.json against eval/thresholds.json for CI gating."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def check_thresholds(
    results_path: Path = Path("eval/results/latest.json"),
    thresholds_path: Path = Path("eval/thresholds.json"),
) -> list[str]:
    """Return a list of threshold failure messages (empty if all pass)."""
    results = json.loads(results_path.read_text(encoding="utf-8"))
    thresholds = json.loads(thresholds_path.read_text(encoding="utf-8"))

    failures: list[str] = []
    bills_evaluated = int(results["bills_evaluated"])
    min_bills = int(thresholds["min_bills_evaluated"])
    if bills_evaluated < min_bills:
        failures.append(
            f"bills_evaluated={bills_evaluated} is below min {min_bills}"
        )

    clean_fa = int(results["clean_bill_false_alarm_bills"])
    max_clean_fa = int(thresholds["max_clean_bill_false_alarm_bills"])
    if clean_fa > max_clean_fa:
        failures.append(
            f"clean_bill_false_alarm_bills={clean_fa} exceeds max {max_clean_fa}"
        )

    precision = float(results["overall_overcharge_precision"])
    min_precision = float(thresholds["min_overall_overcharge_precision"])
    if precision < min_precision:
        failures.append(
            f"overall_overcharge_precision={precision:.4f} is below {min_precision:.4f}"
        )

    recall = float(results["overall_overcharge_recall"])
    min_recall = float(thresholds["min_overall_overcharge_recall"])
    if recall < min_recall:
        failures.append(
            f"overall_overcharge_recall={recall:.4f} is below {min_recall:.4f}"
        )

    ext_acc = float(results["extraction_accuracy"])
    min_ext_acc = float(thresholds["min_extraction_accuracy"])
    if ext_acc < min_ext_acc:
        failures.append(
            f"extraction_accuracy={ext_acc:.4f} is below {min_ext_acc:.4f}"
        )

    return failures


def main() -> None:
    failures = check_thresholds()
    if failures:
        for msg in failures:
            print(f"THRESHOLD FAILED: {msg}", file=sys.stderr)
        sys.exit(1)
    print("All evaluation thresholds passed.")


if __name__ == "__main__":
    main()
