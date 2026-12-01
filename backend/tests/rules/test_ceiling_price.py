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
    ctx = BillContext(
        bill_total=None,
        gst_rate=Decimal("0.12"),
        items=[item],
        as_of=date(2026, 11, 1),
    )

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
    ctx = BillContext(
        bill_total=None,
        gst_rate=Decimal("0.12"),
        items=[item],
        as_of=date(2026, 11, 1),
    )

    assert check_ceiling_price(ctx, CEILING_LOOKUP) == []


def test_ceiling_price_exact_allowed_threshold_does_not_flag() -> None:
    """Unit price equal to ceiling_price * (1 + gst_rate) does not flag."""
    item = _make_item(unit_price=Decimal("1.12"), match=_good_match(score=0.85))
    ctx = BillContext(
        bill_total=None,
        gst_rate=Decimal("0.12"),
        items=[item],
        as_of=date(2026, 11, 1),
    )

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
    ctx = BillContext(
        bill_total=None,
        gst_rate=Decimal("0.12"),
        items=[item],
        as_of=date(2026, 11, 1),
    )

    flags = check_ceiling_price(ctx, CEILING_LOOKUP)

    assert len(flags) == 1
    assert flags[0].severity == "couldnt_verify"
    assert flags[0].amount is None


def test_ceiling_price_staleness_fresh_boundary_and_stale() -> None:
    """Ceiling price is fresh at 400 days and returns review at 401 days."""
    from datetime import timedelta

    effective = date(2026, 4, 1)
    item = _make_item(unit_price=Decimal("2.00"), qty=Decimal(10), match=_good_match())

    # Exact 400-day boundary -> still fresh, flags overcharge
    ctx_boundary = BillContext(
        bill_total=None,
        gst_rate=Decimal("0.12"),
        items=[item],
        as_of=effective + timedelta(days=400),
    )
    flags_boundary = check_ceiling_price(ctx_boundary, CEILING_LOOKUP)
    assert len(flags_boundary) == 1
    assert flags_boundary[0].severity == "overcharge"

    # 401 days -> stale, returns review with amount None
    ctx_stale = BillContext(
        bill_total=None,
        gst_rate=Decimal("0.12"),
        items=[item],
        as_of=effective + timedelta(days=401),
    )
    flags_stale = check_ceiling_price(ctx_stale, CEILING_LOOKUP)
    assert len(flags_stale) == 1
    assert flags_stale[0].severity == "review"
    assert flags_stale[0].amount is None
    assert "Reference price list may be outdated (effective 2026-04-01)" in flags_stale[0].message


def test_ceiling_price_rounds_evidence_money_to_two_decimals() -> None:
    """Evidence and message show allowed_unit_price rounded to 2 decimals (30.744 -> 30.74)."""
    lookup = {
        "drug-1": CeilingPrice(
            formulation="Paracetamol",
            strength="650 mg",
            form="Tablet",
            unit="15 Tablets",
            ceiling_price=Decimal("27.45"),
            order_no="DPCO 2013",
            effective_date=date(2026, 4, 1),
            source_version="nppa-2026-04",
        )
    }
    item = _make_item(unit_price=Decimal("33.00"), qty=Decimal(1), match=_good_match())
    ctx = BillContext(
        bill_total=None,
        gst_rate=Decimal("0.12"),
        items=[item],
        as_of=date(2026, 11, 1),
    )
    flags = check_ceiling_price(ctx, lookup)
    assert len(flags) == 1
    assert flags[0].evidence["values_compared"]["allowed_unit_price"] == "30.74"
    assert "30.74" in flags[0].message
    assert "30.744" not in flags[0].message
