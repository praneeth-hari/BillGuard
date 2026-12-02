"""Export the latest evaluation results as a small JSON file for the web app's accuracy page.

Usage: python -m eval.export_accuracy [--results eval/results] [--out frontend/src/data/accuracy.json]
"""

import argparse
import json
import re
from datetime import date
from pathlib import Path

_QUALITY_ROW = re.compile(r"^\|\s*(clean|phone_photo|poor_scan)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|")


def build(results_dir: Path) -> dict:
    data = json.loads((results_dir / "latest.json").read_text(encoding="utf-8"))
    markdown = (results_dir / "latest.md").read_text(encoding="utf-8")

    by_quality = []
    for line in markdown.splitlines():
        match = _QUALITY_ROW.match(line)
        if match and not any(q["key"] == match.group(1) for q in by_quality):
            by_quality.append(
                {"key": match.group(1), "correct": int(match.group(2)), "total": int(match.group(3))}
            )

    checks = [
        {"check": name, **{k: v[k] for k in ("planted", "tp", "fp", "review", "couldnt_verify", "missed", "precision", "recall")}}
        for name, v in data["per_check"].items()
    ]
    return {
        "generated_on": date.today().isoformat(),
        "set": data["set"],
        "bills_evaluated": data["bills_evaluated"],
        "extraction": {
            "correct": data["extraction_correct_lines"],
            "total": data["extraction_total_lines"],
            "by_quality": by_quality,
        },
        "overall": {
            "planted": sum(c["planted"] for c in checks),
            "tp": sum(c["tp"] for c in checks),
            "fp": sum(c["fp"] for c in checks),
            "precision": data["overall_overcharge_precision"],
            "recall": data["overall_overcharge_recall"],
        },
        "checks": checks,
        "safety": {
            "clean_bill_false_alarm_bills": data["clean_bill_false_alarm_bills"],
            "clean_bills": data["clean_bills"],
            "avg_seconds_per_bill": data["avg_seconds_per_bill"],
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, default=Path("eval/results"))
    parser.add_argument("--out", type=Path, default=Path("frontend/src/data/accuracy.json"))
    args = parser.parse_args()
    payload = build(args.results)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
