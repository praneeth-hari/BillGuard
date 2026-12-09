"""Unit tests for the arithmetic check."""

from datetime import date
from decimal import Decimal

from pipeline.rules.arithmetic import check_arithmetic
from pipeline.rules.models import BillContext, LineItem


def _make_item(
    line_no: int = 1,
    qty: Decimal = Decimal(2),
    unit_price: Decimal = Decimal("50.00"),
    amount: Decimal = Decimal("100.00"),
    ocr_confidence: float = 0.95,
) -> LineItem:
    return LineItem(
        line_no=line_no,
        raw_text=f"Tab Paracetamol x{qty} @ {unit_price} = {amount}",
        name="Tab Paracetamol",
        qty=qty,
        unit_price=unit_price,
        amount=amount,
        mrp=None,
        batch="B1",
        item_date=date(2026, 11, 1),
        ocr_confidence=ocr_confidence,
        match=None,
    )


def test_arithmetic_flags_line_overcharge() -> None:
    """Line where qty * unit_price differs from amount by > 1 rupee is flagged."""
    item = _make_item(qty=Decimal(2), unit_price=Decimal("50.00"), amount=Decimal("115.00"))
    ctx = BillContext(bill_total=Decimal("115.00"), gst_rate=Decimal("0.12"), items=[item])

    flags = check_arithmetic(ctx)

    assert len(flags) == 1
    flag = flags[0]
    assert flag.check == "arithmetic"
    assert flag.severity == "overcharge"
    assert flag.line_no == 1
    assert flag.amount == Decimal("15.00")
    assert {"bill_line_text", "rule", "values_compared", "formula"} <= flag.evidence.keys()


def test_arithmetic_flags_bill_total_mismatch() -> None:
    """Bill total differing from expected total (with tax/discount) by > 1 rupee flags overcharge."""
    item = _make_item(qty=Decimal(2), unit_price=Decimal("50.00"), amount=Decimal("100.00"))
    ctx = BillContext(
        bill_total=Decimal("120.00"),
        gst_rate=Decimal("0.12"),
        items=[item],
        tax_total=Decimal("10.00"),
        discount_total=Decimal(0),
    )

    flags = check_arithmetic(ctx)

    assert len(flags) == 1
    flag = flags[0]
    assert flag.check == "arithmetic"
    assert flag.severity == "overcharge"
    assert flag.line_no is None
    assert flag.amount == Decimal("10.00")


def test_arithmetic_undercharge_not_flagged_as_overcharge() -> None:
    """Billed amount lower than expected (line or bill total) is not flagged as overcharge."""
    item = _make_item(qty=Decimal(2), unit_price=Decimal("50.00"), amount=Decimal("80.00"))
    ctx = BillContext(
        bill_total=Decimal("70.00"),
        gst_rate=Decimal("0.12"),
        items=[item],
        tax_total=Decimal(0),
        discount_total=Decimal(0),
    )

    assert check_arithmetic(ctx) == []


def test_arithmetic_bill_total_without_tax_or_discount_flags_review() -> None:
    """When tax_total and discount_total are None, bill total mismatch is review with None."""
    item = _make_item(qty=Decimal(2), unit_price=Decimal("50.00"), amount=Decimal("100.00"))
    ctx = BillContext(bill_total=Decimal("120.00"), gst_rate=Decimal("0.12"), items=[item])

    flags = check_arithmetic(ctx)

    assert len(flags) == 1
    flag = flags[0]
    assert flag.check == "arithmetic"
    assert flag.severity == "review"
    assert flag.line_no is None
    assert flag.amount is None


def test_arithmetic_bill_total_missing_tax_only_flags_review_regression() -> None:
    """Regression (bill_015): when tax_total is None even if discount_total=0, never flag overcharge."""
    item = _make_item(qty=Decimal(1), unit_price=Decimal("100.00"), amount=Decimal("100.00"))
    ctx = BillContext(
        bill_total=Decimal("105.00"),
        gst_rate=Decimal("0.05"),
        items=[item],
        tax_total=None,
        discount_total=Decimal("0.00"),
    )

    flags = check_arithmetic(ctx)

    assert len(flags) == 1
    assert flags[0].severity == "review"
    assert flags[0].amount is None


def test_arithmetic_bill_total_skipped_when_any_line_has_low_ocr() -> None:
    """If any line has low OCR, bill-total check is skipped and returns bill-level couldnt_verify."""
    good = _make_item(line_no=1, qty=Decimal(1), unit_price=Decimal("50.00"), amount=Decimal("50.00"))
    blurry = _make_item(
        line_no=2,
        qty=Decimal(1),
        unit_price=Decimal("50.00"),
        amount=Decimal("50.00"),
        ocr_confidence=0.70,
    )
    ctx = BillContext(
        bill_total=Decimal("200.00"),
        gst_rate=Decimal("0.12"),
        items=[good, blurry],
        tax_total=Decimal(0),
    )

    flags = check_arithmetic(ctx)

    bill_flags = [f for f in flags if f.line_no is None]
    assert len(bill_flags) == 1
    assert bill_flags[0].severity == "couldnt_verify"
    assert bill_flags[0].amount is None


def test_arithmetic_bill_total_skipped_when_subtotal_mismatches_lines() -> None:
    """If extracted lines do not sum to printed subtotal, bill-total returns couldnt_verify."""
    good = _make_item(line_no=1, qty=Decimal(1), unit_price=Decimal("50.00"), amount=Decimal("50.00"))
    ctx = BillContext(
        bill_total=Decimal("210.00"),
        gst_rate=Decimal("0.05"),
        items=[good],
        tax_total=Decimal("10.00"),
        subtotal=Decimal("200.00"),
    )

    flags = check_arithmetic(ctx)

    bill_flags = [f for f in flags if f.line_no is None]
    assert len(bill_flags) == 1
    assert bill_flags[0].severity == "couldnt_verify"
    assert bill_flags[0].amount is None


def test_arithmetic_bill_total_skipped_when_unparsed_rows_exist() -> None:
    """If has_unparsed_rows is True, bill-total check returns bill-level couldnt_verify."""
    good = _make_item(line_no=1, qty=Decimal(1), unit_price=Decimal("50.00"), amount=Decimal("50.00"))
    ctx = BillContext(
        bill_total=Decimal("200.00"),
        gst_rate=Decimal("0.05"),
        items=[good],
        tax_total=Decimal(0),
        has_unparsed_rows=True,
    )

    flags = check_arithmetic(ctx)

    bill_flags = [f for f in flags if f.line_no is None]
    assert len(bill_flags) == 1
    assert bill_flags[0].severity == "couldnt_verify"
    assert bill_flags[0].amount is None


def test_arithmetic_does_not_flag_exact_match() -> None:
    """Exact line and bill total calculations produce no flags."""
    item = _make_item(qty=Decimal(3), unit_price=Decimal("40.00"), amount=Decimal("120.00"))
    ctx = BillContext(bill_total=Decimal("120.00"), gst_rate=Decimal("0.12"), items=[item])

    assert check_arithmetic(ctx) == []


def test_arithmetic_exact_one_rupee_threshold_does_not_flag() -> None:
    """An exact 1.00 rupee difference (rounding tolerance) does not flag."""
    item = _make_item(qty=Decimal(2), unit_price=Decimal("50.00"), amount=Decimal("101.00"))
    ctx = BillContext(bill_total=Decimal("102.00"), gst_rate=Decimal("0.12"), items=[item])

    assert check_arithmetic(ctx) == []


def test_arithmetic_low_ocr_returns_couldnt_verify() -> None:
    """Low OCR confidence (< 0.80) produces couldnt_verify with amount None."""
    item = _make_item(
        qty=Decimal(2),
        unit_price=Decimal("50.00"),
        amount=Decimal("200.00"),
        ocr_confidence=0.79,
    )
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item])

    flags = check_arithmetic(ctx)

    assert len(flags) == 1
    assert flags[0].severity == "couldnt_verify"
    assert flags[0].amount is None
    assert flags[0].line_no == 1


def test_arithmetic_uses_per_number_confidence_over_row_confidence() -> None:
    """Arithmetic check uses number_confidence >= 0.80 even if row ocr_confidence < 0.80."""
    item_ok_nums = LineItem(
        line_no=1,
        raw_text="Dolo 650 x2 @ 30.00 = 80.00",
        name="Dolo 650",
        qty=Decimal(2),
        unit_price=Decimal("30.00"),
        amount=Decimal("80.00"),
        mrp=None,
        batch=None,
        item_date=None,
        ocr_confidence=0.65,
        number_confidence=0.92,
    )
    flags = check_arithmetic(BillContext(bill_total=None, gst_rate=Decimal("0.05"), items=[item_ok_nums]))
    assert len(flags) == 1
    assert flags[0].severity == "overcharge"
    assert flags[0].amount == Decimal("20.00")

    item_low_nums = LineItem(
        line_no=1,
        raw_text="Dolo 650 x2 @ 30.00 = 80.00",
        name="Dolo 650",
        qty=Decimal(2),
        unit_price=Decimal("30.00"),
        amount=Decimal("80.00"),
        mrp=None,
        batch=None,
        item_date=None,
        ocr_confidence=0.95,
        number_confidence=0.72,
    )
    flags_low = check_arithmetic(BillContext(bill_total=None, gst_rate=Decimal("0.05"), items=[item_low_nums]))
    assert len(flags_low) == 1
    assert flags_low[0].severity == "couldnt_verify"
    assert flags_low[0].amount is None


def test_arithmetic_returns_couldnt_verify_when_unit_price_appears_ocr_truncated() -> None:
    """Truncated unit_price (e.g. 171.20 -> 1.20) when amount/qty matches MRP yields couldnt_verify."""
    item = LineItem(
        line_no=1,
        raw_text="Asomex 5 Tablet 2 1.20 342.40",
        name="Asomex 5 Tablet",
        qty=Decimal(2),
        unit_price=Decimal("1.20"),
        amount=Decimal("342.40"),
        mrp=Decimal("190.22"),
        batch=None,
        item_date=None,
        ocr_confidence=0.99,
        number_confidence=0.99,
    )
    flags = check_arithmetic(BillContext(bill_total=None, gst_rate=Decimal("0.05"), items=[item]))
    assert len(flags) == 1
    assert flags[0].severity == "couldnt_verify"
    assert flags[0].amount is None


def test_rate_missing_one_digit_is_not_accused() -> None:
    """Rate read as 40.94 where amount / qty is 140.94 is a scan slip, not an overcharge."""
    slip = _make_item(qty=Decimal(2), unit_price=Decimal("40.94"), amount=Decimal("281.88"))
    flags = check_arithmetic(BillContext(bill_total=None, gst_rate=Decimal("0.05"), items=[slip]))
    assert [(f.severity, f.amount) for f in flags] == [("couldnt_verify", None)]

    real = _make_item(qty=Decimal(2), unit_price=Decimal("140.94"), amount=Decimal("301.88"))
    flags = check_arithmetic(BillContext(bill_total=None, gst_rate=Decimal("0.05"), items=[real]))
    assert [(f.severity, f.amount) for f in flags] == [("overcharge", Decimal("20.00"))]
