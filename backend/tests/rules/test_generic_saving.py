"""Unit tests for the generic_saving check."""

from datetime import date
from decimal import Decimal

from pipeline.rules.generic_saving import check_generic_saving
from pipeline.rules.models import BillContext, DrugMatch, GenericOption, LineItem

GENERIC_LOOKUP = {
    ("Atorvastatin", "10 mg"): GenericOption(
        drug_code="PMBJP-101",
        generic_name="Atorvastatin Tablets IP 10mg",
        strength="10 mg",
        unit_price=Decimal("1.50"),
        source_version="pmbjp-2025-12",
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
        raw_text=f"Atorva 10mg x{qty} @ {unit_price}",
        name="Atorva 10mg",
        qty=qty,
        unit_price=unit_price,
        amount=unit_price * qty,
        mrp=None,
        batch="B1",
        item_date=date(2026, 11, 1),
        ocr_confidence=ocr_confidence,
        match=match,
    )


def _good_match(score: float = 0.90) -> DrugMatch:
    return DrugMatch(
        drug_id="drug-2",
        composition="atorvastatin",
        strength="10 mg",
        form="Tablet",
        match_score=score,
    )


def test_generic_saving_flags_info_with_possible_saving() -> None:
    """Cheaper Jan Aushadhi option flags info with amount None and saving in evidence."""
    item = _make_item(unit_price=Decimal("6.50"), qty=Decimal(10), match=_good_match())
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item])

    flags = check_generic_saving(ctx, GENERIC_LOOKUP)

    assert len(flags) == 1
    flag = flags[0]
    assert flag.check == "generic_saving"
    assert flag.severity == "info"
    assert flag.amount is None
    assert flag.evidence["values_compared"]["possible_saving"] == "50.00"
    assert flag.evidence["drug_code"] == "PMBJP-101"
    assert {"bill_line_text", "rule", "values_compared", "formula"} <= flag.evidence.keys()


def test_generic_saving_does_not_flag_when_billed_is_cheaper() -> None:
    """Billed price cheaper than generic option produces no flag."""
    item = _make_item(unit_price=Decimal("1.20"), match=_good_match())
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item])

    assert check_generic_saving(ctx, GENERIC_LOOKUP) == []


def test_generic_saving_exact_equal_price_does_not_flag() -> None:
    """Exact same price as generic option (boundary) does not flag."""
    item = _make_item(unit_price=Decimal("1.50"), match=_good_match(score=0.85))
    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[item])

    assert check_generic_saving(ctx, GENERIC_LOOKUP) == []


def test_generic_saving_low_match_or_low_ocr_returns_couldnt_verify() -> None:
    """Low match score (< 0.85) or low OCR (< 0.80) returns couldnt_verify."""
    low_match = _make_item(unit_price=Decimal("6.50"), match=_good_match(score=0.80))
    low_ocr = _make_item(unit_price=Decimal("6.50"), ocr_confidence=0.75, match=_good_match())

    flags_match = check_generic_saving(
        BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[low_match]),
        GENERIC_LOOKUP,
    )
    flags_ocr = check_generic_saving(
        BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[low_ocr]),
        GENERIC_LOOKUP,
    )

    assert len(flags_match) == 1
    assert flags_match[0].severity == "couldnt_verify"
    assert flags_match[0].amount is None
    assert len(flags_ocr) == 1
    assert flags_ocr[0].severity == "couldnt_verify"
    assert flags_ocr[0].amount is None
