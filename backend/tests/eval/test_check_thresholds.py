"""Tests for eval/check_thresholds.py CI gate."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from eval.check_thresholds import check_thresholds

THRESHOLDS = {
    "max_clean_bill_false_alarm_bills": 0,
    "min_overall_overcharge_precision": 0.95,
    "min_extraction_accuracy": 0.689,
    "min_overall_overcharge_recall": 0.45,
    "min_bills_evaluated": 54,
}


def _write_case(tmp_path: Path, overrides: dict) -> tuple[Path, Path]:
    results = {
        "bills_evaluated": 54,
        "clean_bill_false_alarm_bills": 0,
        "overall_overcharge_precision": 1.0,
        "overall_overcharge_recall": 0.5,
        "extraction_accuracy": 0.719,
    }
    results.update(overrides)
    r_path = tmp_path / "results.json"
    t_path = tmp_path / "thresholds.json"
    r_path.write_text(json.dumps(results), encoding="utf-8")
    t_path.write_text(json.dumps(THRESHOLDS), encoding="utf-8")
    return r_path, t_path


def test_check_thresholds_passes_baseline(tmp_path: Path) -> None:
    r_path, t_path = _write_case(tmp_path, {})
    assert check_thresholds(r_path, t_path) == []


def test_check_thresholds_catches_recall_and_bill_count_and_safety_failures(
    tmp_path: Path,
) -> None:
    r_recall, t_path = _write_case(tmp_path, {"overall_overcharge_recall": 0.417})
    assert any("overall_overcharge_recall" in msg for msg in check_thresholds(r_recall, t_path))

    r_bills, _ = _write_case(tmp_path, {"bills_evaluated": 20})
    assert any("bills_evaluated" in msg for msg in check_thresholds(r_bills, t_path))

    r_fa, _ = _write_case(tmp_path, {"clean_bill_false_alarm_bills": 1})
    assert any("clean_bill_false_alarm_bills" in msg for msg in check_thresholds(r_fa, t_path))

    r_prec, _ = _write_case(tmp_path, {"overall_overcharge_precision": 0.90})
    assert any("overall_overcharge_precision" in msg for msg in check_thresholds(r_prec, t_path))

    r_ext, _ = _write_case(tmp_path, {"extraction_accuracy": 0.65})
    assert any("extraction_accuracy" in msg for msg in check_thresholds(r_ext, t_path))
