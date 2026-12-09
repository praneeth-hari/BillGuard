"""Scoring real bills from hand labels: counts only."""

import sys
from decimal import Decimal
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from eval.score_real_bills import score_bill, summarise

LABELS = {
    "lines": [
        {"qty": "2", "unit_price": "50.00", "amount": "100.00"},
        {"qty": "1", "unit_price": "30.00", "amount": "30.00"},
    ],
    "real_overcharges": [{"check": "above_mrp", "line_no": 2}],
}


def test_correct_lines_and_flags_are_counted() -> None:
    read = [(Decimal(2), Decimal(50), Decimal(100)), (Decimal(1), Decimal(30), Decimal(30))]
    score = score_bill(read, [("above_mrp", 2)], LABELS)
    assert (score.lines_read_correctly, score.flags_right, score.flags_wrong, score.missed) == (2, 1, 0, 0)


def test_wrong_flag_misread_line_and_missed_overcharge() -> None:
    read = [(Decimal(2), Decimal(50), Decimal(100)), (Decimal(1), Decimal(80), Decimal(80))]
    score = score_bill(read, [("arithmetic", 1)], LABELS)
    assert score.lines_read_correctly == 1
    assert (score.flags_raised, score.flags_right, score.flags_wrong, score.missed) == (1, 0, 1, 1)


def test_a_labelled_line_can_only_be_matched_once() -> None:
    read = [(Decimal(1), Decimal(30), Decimal(30))] * 2
    assert score_bill(read, [], LABELS).lines_read_correctly == 1


def test_summary_sentence_has_counts_only() -> None:
    read = [(Decimal(2), Decimal(50), Decimal(100))]
    text = summarise([score_bill(read, [], LABELS)])
    assert "1 of 2 lines correctly (50.0%)" in text and "missed 1" in text
