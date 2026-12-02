"""The printed expiry text travels through matching into the rules engine."""

from __future__ import annotations

from typing import Any

from pipeline.cli import match_bill_data, run_rules_on_matched
from pipeline.matching.matcher import DrugIndex


def _flags_for(expiry: str | None, ocr_confidence: float = 0.95) -> list[Any]:
    bill = {
        "bill_date": "2026-11-05",
        "bill_total": "100.00",
        "items": [
            {
                "name": "Synthetic Tablet 10",
                "qty": "1",
                "unit_price": "100.00",
                "amount": "100.00",
                "mrp": "100.00",
                "expiry": expiry,
                "ocr_confidence": ocr_confidence,
            }
        ],
    }
    # An empty index keeps the test away from the reference database.
    matched = match_bill_data(bill, session=None, index=DrugIndex([]))  # type: ignore[arg-type]
    _items, flags, _total = run_rules_on_matched(*matched)
    return [f for f in flags if f.check == "expiry"]


def test_expired_printed_date_becomes_a_review_flag_with_no_money() -> None:
    flags = _flags_for("03/2026")
    assert len(flags) == 1
    assert flags[0].severity == "review"
    assert flags[0].amount is None


def test_date_within_sixty_days_becomes_an_info_flag() -> None:
    flags = _flags_for("12/2026")
    assert [f.severity for f in flags] == ["info"]


def test_comfortable_missing_and_unsure_dates_raise_nothing() -> None:
    assert _flags_for("12/2027") == []
    assert _flags_for(None) == []
    assert _flags_for("03/2026", ocr_confidence=0.5) == []
