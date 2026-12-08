"""Unit tests for the above_mrp check."""

from dataclasses import replace
from datetime import date
from decimal import Decimal

from pipeline.rules.above_mrp import check_above_mrp
from pipeline.rules.models import BillContext, DrugMatch, LineItem


def _make_item(
    unit_price: Decimal,
    mrp: Decimal | None,
    qty: Decimal = Decimal(2),
    ocr_confidence: float = 0.95,
) -> LineItem:
    return LineItem(
        line_no=1,
        raw_text=f"Tab Azithromycin x{qty} @ {unit_price} MRP {mrp}",
        name="Tab Azithromycin",
        qty=qty,
        unit_price=unit_price,
        amount=unit_price * qty,
        mrp=mrp,
        batch="B1",
        item_date=date(2026, 11, 1),
        ocr_confidence=ocr_confidence,
        match=None,
    )


def test_above_mrp_flags_when_unit_price_exceeds_mrp() -> None:
    """Charging above MRP flags an overcharge of (unit_price - mrp) * qty."""
    item = _make_item(unit_price=Decimal("30.00"), mrp=Decimal("25.00"), qty=Decimal(3))
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item])

    flags = check_above_mrp(ctx)

    assert len(flags) == 1
    flag = flags[0]
    assert flag.check == "above_mrp"
    assert flag.severity == "overcharge"
    assert flag.amount == Decimal("15.00")
    assert {"bill_line_text", "rule", "values_compared", "formula"} <= flag.evidence.keys()


def test_above_mrp_does_not_flag_below_mrp() -> None:
    """Charging below MRP produces no flag."""
    item = _make_item(unit_price=Decimal("22.00"), mrp=Decimal("25.00"))
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item])

    assert check_above_mrp(ctx) == []


def test_above_mrp_exact_equal_to_mrp_does_not_flag() -> None:
    """Charging exactly MRP (threshold boundary) does not flag."""
    item = _make_item(unit_price=Decimal("25.00"), mrp=Decimal("25.00"))
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item])

    assert check_above_mrp(ctx) == []


def test_above_mrp_low_ocr_returns_couldnt_verify() -> None:
    """Low OCR confidence (< 0.80) returns couldnt_verify with amount None."""
    item = _make_item(unit_price=Decimal("30.00"), mrp=Decimal("25.00"), ocr_confidence=0.65)
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item])

    flags = check_above_mrp(ctx)

    assert len(flags) == 1
    assert flags[0].severity == "couldnt_verify"
    assert flags[0].amount is None


def test_above_mrp_rounds_amount_half_up_to_two_decimals() -> None:
    """Non-terminating decimal overcharges like 100/3 are rounded HALF_UP to 2 decimals."""
    item = _make_item(
        unit_price=Decimal(100) / Decimal(3),
        mrp=Decimal("30.00"),
        qty=Decimal(1),
    )
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item])

    flags = check_above_mrp(ctx)

    assert len(flags) == 1
    assert flags[0].amount == Decimal("3.33")


def test_above_mrp_fuzzy_match_below_095_returns_review() -> None:
    """Fuzzy match below 0.95 returns review with amount None instead of overcharge."""
    item = LineItem(
        line_no=1,
        raw_text="Tab Azithromycin x1 @ 30.00",
        name="Tab Azithromycin",
        qty=Decimal(1),
        unit_price=Decimal("30.00"),
        amount=Decimal("30.00"),
        mrp=Decimal("25.00"),
        batch="B1",
        item_date=date(2026, 11, 1),
        ocr_confidence=0.95,
        match=DrugMatch(
            drug_id="1",
            composition="azithromycin 500 mg",
            strength="500 mg",
            form="tablet",
            match_score=0.90,
        ),
    )
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.05"), items=[item])
    flags = check_above_mrp(ctx)

    assert len(flags) == 1
    assert flags[0].severity == "review"
    assert flags[0].amount is None


def test_above_mrp_does_not_accuse_when_the_rate_was_not_read_reliably() -> None:
    """A rate recomputed from other columns (number confidence 0) must be couldnt_verify."""
    from dataclasses import replace

    item = replace(
        _make_item(unit_price=Decimal("30.00"), mrp=Decimal("25.00"), qty=Decimal(3)),
        number_confidence=0.0,
    )
    flags = check_above_mrp(BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item]))

    assert [f.severity for f in flags] == ["couldnt_verify"]
    assert flags[0].amount is None


def test_above_mrp_from_dataset_mrp_is_review_with_no_money() -> None:
    """A database MRP (bill prints none) never produces a rupee overcharge."""
    item = replace(
        _make_item(unit_price=Decimal("30.00"), mrp=Decimal("25.00"), qty=Decimal(3)),
        mrp_source="dataset",
        mrp_source_version="imd-2026-12",
    )
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item])

    flags = check_above_mrp(ctx)

    assert len(flags) == 1
    flag = flags[0]
    assert flag.severity == "review"
    assert flag.amount is None
    assert flag.evidence["mrp_source"] == "dataset"
    assert flag.evidence["source_version"] == "imd-2026-12"
    assert "out of date" in flag.message


def test_above_mrp_printed_mrp_overcharge_records_its_source() -> None:
    """A printed MRP keeps the money flag and says where the MRP came from."""
    item = _make_item(unit_price=Decimal("30.00"), mrp=Decimal("25.00"), qty=Decimal(1))
    flags = check_above_mrp(BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item]))

    assert flags[0].severity == "overcharge"
    assert flags[0].evidence["mrp_source"] == "bill"
