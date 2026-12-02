"""Unit tests for the expiry check."""

from datetime import date
from decimal import Decimal

import pytest

from pipeline.rules.engine import run_all_checks, total_possible_overcharge
from pipeline.rules.expiry import check_expiry, parse_expiry
from pipeline.rules.models import BillContext, LineItem

BILL_DATE = date(2026, 11, 5)


def _item(expiry: date | None, ocr: float = 0.95, item_date: date | None = BILL_DATE) -> LineItem:
    return LineItem(
        line_no=1,
        raw_text="1 Test Tablet B1 exp 2 10.00 20.00",
        name="Test Tablet",
        qty=Decimal(2),
        unit_price=Decimal("10.00"),
        amount=Decimal("20.00"),
        mrp=None,
        batch="B1",
        item_date=item_date,
        ocr_confidence=ocr,
        expiry=expiry,
    )


def _ctx(item: LineItem, as_of: date | None = BILL_DATE) -> BillContext:
    return BillContext(bill_total=None, gst_rate=Decimal("0.05"), items=[item], as_of=as_of)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("12/2027", date(2027, 12, 31)),
        ("02/2028", date(2028, 2, 29)),
        ("06/27", date(2027, 6, 30)),
        ("13/2027", None),
        ("00/2027", None),
        ("12-2027", None),
        ("ab/cd", None),
        (None, None),
        ("", None),
    ],
)
def test_parse_expiry(raw: str | None, expected: date | None) -> None:
    assert parse_expiry(raw) == expected


def test_expired_pack_is_review_without_amount() -> None:
    flags = check_expiry(_ctx(_item(date(2026, 9, 30))))

    assert len(flags) == 1
    flag = flags[0]
    assert flag.check == "expiry"
    assert flag.severity == "review"
    assert flag.amount is None
    assert flag.evidence["values_compared"]["days_left"] < 0
    assert flag.evidence["rule"] == "expiry"


def test_near_expiry_is_info() -> None:
    flags = check_expiry(_ctx(_item(date(2026, 11, 30))))

    assert [f.severity for f in flags] == ["info"]
    assert flags[0].evidence["values_compared"]["days_left"] == 25


def test_comfortable_expiry_is_not_flagged() -> None:
    assert check_expiry(_ctx(_item(date(2028, 3, 31)))) == []


def test_expiry_valid_through_end_of_month() -> None:
    """A pack printed 11/2026 is still valid on 5 Nov 2026 (near expiry, not expired)."""
    flags = check_expiry(_ctx(_item(date(2026, 11, 30))))
    assert flags[0].severity == "info"


def test_low_ocr_confidence_is_skipped_not_accused() -> None:
    assert check_expiry(_ctx(_item(date(2020, 1, 31), ocr=0.5))) == []


def test_implausibly_old_expiry_is_treated_as_ocr_slip() -> None:
    assert check_expiry(_ctx(_item(date(2019, 12, 31)))) == []


def test_missing_expiry_or_missing_bill_date_is_skipped() -> None:
    assert check_expiry(_ctx(_item(None))) == []
    assert check_expiry(_ctx(_item(date(2026, 1, 31), item_date=None), as_of=None)) == []


def test_bill_level_date_used_when_item_has_none() -> None:
    flags = check_expiry(_ctx(_item(date(2026, 9, 30), item_date=None), as_of=BILL_DATE))
    assert [f.severity for f in flags] == ["review"]


def test_expiry_never_adds_to_possible_overcharge() -> None:
    ctx = _ctx(_item(date(2026, 9, 30)))
    flags = run_all_checks(ctx, {}, {})
    assert any(f.check == "expiry" for f in flags)
    assert total_possible_overcharge(flags) == Decimal("0.00")
