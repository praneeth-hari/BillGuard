"""Unit tests for the NPPA ceiling_price check."""

from datetime import date
from decimal import Decimal

from pipeline.rules.ceiling_price import check_ceiling_price
from pipeline.rules.models import BillContext, CeilingPrice, DrugMatch, LineItem

CEILING_LOOKUP = {
    "drug-1": CeilingPrice(
        formulation="Paracetamol",
        strength="500 mg",
        form="Tablet",
        unit="1 Tablet",
        ceiling_price=Decimal("1.00"),
        order_no="S.O. 1234(E)",
        effective_date=date(2026, 4, 1),
        source_version="nppa-2026-04",
    )
}


def _make_item(
    unit_price: Decimal,
    qty: Decimal = Decimal(10),
    ocr_confidence: float = 0.95,
    match: DrugMatch | None = None,
) -> LineItem:
    return LineItem(
        line_no=1,
        raw_text=f"Paracetamol 500mg x{qty} @ {unit_price}",
        name="Paracetamol 500mg",
        qty=qty,
        unit_price=unit_price,
        amount=unit_price * qty,
        mrp=None,
        batch="B1",
        item_date=date(2026, 11, 1),
        ocr_confidence=ocr_confidence,
        match=match,
    )


def _good_match(score: float = 0.92) -> DrugMatch:
    return DrugMatch(
        drug_id="drug-1",
        composition="Paracetamol",
        strength="500 mg",
        form="Tablet",
        match_score=score,
    )


def test_ceiling_price_flags_overcharge_with_nppa_evidence() -> None:
    """Unit price above ceiling_price * (1 + gst_rate) flags with NPPA evidence."""
    # allowed = 1.00 * (1 + 0.12) = 1.12; billed = 2.00; overcharge = (2.00 - 1.12) * 10 = 8.80
    item = _make_item(unit_price=Decimal("2.00"), qty=Decimal(10), match=_good_match())
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item])

    flags = check_ceiling_price(ctx, CEILING_LOOKUP)

    assert len(flags) == 1
    flag = flags[0]
    assert flag.check == "ceiling_price"
    assert flag.severity == "overcharge"
    assert flag.amount == Decimal("8.80")
    assert flag.evidence["order_no"] == "S.O. 1234(E)"
    assert flag.evidence["effective_date"] == "2026-04-01"
    assert flag.evidence["source_version"] == "nppa-2026-04"
    assert {"bill_line_text", "rule", "values_compared", "formula"} <= flag.evidence.keys()


def test_ceiling_price_does_not_flag_when_below_allowed() -> None:
    """Unit price below allowed price produces no flag."""
    item = _make_item(unit_price=Decimal("1.05"), match=_good_match())
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item])

    assert check_ceiling_price(ctx, CEILING_LOOKUP) == []


def test_ceiling_price_exact_allowed_threshold_does_not_flag() -> None:
    """Unit price equal to ceiling_price * (1 + gst_rate) does not flag."""
    item = _make_item(unit_price=Decimal("1.12"), match=_good_match(score=0.85))
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item])

    assert check_ceiling_price(ctx, CEILING_LOOKUP) == []


def test_ceiling_price_low_match_or_missing_returns_couldnt_verify() -> None:
    """Missing match or match_score < 0.85 returns couldnt_verify."""
    item_no_match = _make_item(unit_price=Decimal("2.00"), match=None)
    item_low_score = _make_item(unit_price=Decimal("2.00"), match=_good_match(score=0.84))

    flags_none = check_ceiling_price(
        BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item_no_match]),
        CEILING_LOOKUP,
    )
    flags_low = check_ceiling_price(
        BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item_low_score]),
        CEILING_LOOKUP,
    )

    assert len(flags_none) == 1
    assert flags_none[0].severity == "couldnt_verify"
    assert flags_none[0].amount is None
    assert len(flags_low) == 1
    assert flags_low[0].severity == "couldnt_verify"
    assert flags_low[0].amount is None


def test_ceiling_price_low_ocr_returns_couldnt_verify() -> None:
    """Low OCR confidence (< 0.80) returns couldnt_verify."""
    item = _make_item(unit_price=Decimal("2.00"), ocr_confidence=0.70, match=_good_match())
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item])

    flags = check_ceiling_price(ctx, CEILING_LOOKUP)

    assert len(flags) == 1
    assert flags[0].severity == "couldnt_verify"
    assert flags[0].amount is None
