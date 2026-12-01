"""Unit tests for the duplicate billing check."""

from datetime import date
from decimal import Decimal

from pipeline.rules.duplicate import check_duplicate
from pipeline.rules.models import BillContext, LineItem


def _make_item(
    line_no: int,
    name: str,
    batch: str | None,
    item_date: date | None,
) -> LineItem:
    return LineItem(
        line_no=line_no,
        raw_text=f"{name} batch={batch} date={item_date}",
        name=name,
        qty=Decimal(1),
        unit_price=Decimal("100.00"),
        amount=Decimal("100.00"),
        mrp=None,
        batch=batch,
        item_date=item_date,
        ocr_confidence=0.95,
        match=None,
    )


def test_duplicate_flags_same_normalised_name_date_and_batch() -> None:
    """Two items with same normalised name, date, and batch flag review with amount None."""
    d = date(2026, 11, 1)
    items = [
        _make_item(1, "Tab  Metformin 500mg", "B101", d),
        _make_item(2, "tab metformin 500mg ", "b101", d),
    ]
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=items)

    flags = check_duplicate(ctx)

    assert len(flags) == 1
    flag = flags[0]
    assert flag.check == "duplicate"
    assert flag.severity == "review"
    assert flag.line_no == 2
    assert flag.amount is None
    assert {"bill_line_text", "rule", "values_compared", "formula"} <= flag.evidence.keys()


def test_duplicate_does_not_flag_different_batch_or_date() -> None:
    """Items with different batch or date do not flag."""
    items = [
        _make_item(1, "Tab Metformin 500mg", "B101", date(2026, 11, 1)),
        _make_item(2, "Tab Metformin 500mg", "B102", date(2026, 11, 1)),
        _make_item(3, "Tab Metformin 500mg", "B101", date(2026, 11, 2)),
    ]
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=items)

    assert check_duplicate(ctx) == []


def test_duplicate_missing_batch_or_date_does_not_flag() -> None:
    """Boundary: items missing batch or item_date are not falsely flagged as duplicates."""
    items = [
        _make_item(1, "Consultation", None, date(2026, 11, 1)),
        _make_item(2, "Consultation", None, date(2026, 11, 1)),
    ]
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=items)

    assert check_duplicate(ctx) == []


def test_duplicate_batch_levenshtein_one_char_and_short_batches() -> None:
    """Batches >= 5 chars with 1-char OCR misread match; short or 2-diff batches do not."""
    d = date(2026, 11, 1)

    # 1-char OCR misread (B42152 vs 842152, both len 6 >= 5) -> flags duplicate
    misread = [
        _make_item(1, "Augpen DS", "B42152", d),
        _make_item(2, "Augpen DS", "842152", d),
    ]
    assert len(check_duplicate(BillContext(bill_total=None, gst_rate=Decimal("0.05"), items=misread))) == 1

    # Genuinely different (>= 2 edits) -> does not flag
    different = [
        _make_item(1, "Augpen DS", "B42152", d),
        _make_item(2, "Augpen DS", "B99152", d),
    ]
    assert check_duplicate(BillContext(bill_total=None, gst_rate=Decimal("0.05"), items=different)) == []

    # Short batches (< 5 chars) differing by 1 char -> must NOT match
    short = [
        _make_item(1, "Augpen DS", "B101", d),
        _make_item(2, "Augpen DS", "B102", d),
    ]
    assert check_duplicate(BillContext(bill_total=None, gst_rate=Decimal("0.05"), items=short)) == []
