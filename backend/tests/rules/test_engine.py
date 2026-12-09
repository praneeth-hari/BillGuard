"""Unit tests for the rules engine runner and total_possible_overcharge."""

from datetime import date
from decimal import Decimal

import pytest

from pipeline.rules._helpers import bill_source
from pipeline.rules.engine import run_all_checks, total_possible_overcharge
from pipeline.rules.models import (
    BillContext,
    CeilingPrice,
    DrugMatch,
    Flag,
    GenericOption,
    LineItem,
)


def test_total_possible_overcharge_sums_only_overcharge_flags() -> None:
    """total_possible_overcharge sums only severity=='overcharge' amounts."""
    flags = [
        Flag(
            check="above_mrp",
            severity="overcharge",
            line_no=1,
            amount=Decimal("25.50"),
            evidence=bill_source(None),
            message="above mrp",
        ),
        Flag(
            check="ceiling_price",
            severity="overcharge",
            line_no=2,
            amount=Decimal("10.25"),
            evidence=bill_source(None),
            message="above ceiling",
        ),
        Flag(
            check="duplicate",
            severity="review",
            line_no=3,
            amount=None,
            evidence={},
            message="duplicate",
        ),
        Flag(
            check="generic_saving",
            severity="info",
            line_no=4,
            amount=None,
            evidence={},
            message="generic",
        ),
        Flag(
            check="arithmetic",
            severity="couldnt_verify",
            line_no=5,
            amount=None,
            evidence={},
            message="low ocr",
        ),
    ]

    assert total_possible_overcharge(flags) == Decimal("35.75")


def test_run_all_checks_deduplicates_couldnt_verify_per_line() -> None:
    """A low-OCR line produces a single couldnt_verify flag in run_all_checks."""
    low_ocr_item = LineItem(
        line_no=1,
        raw_text="Blurry medicine line",
        name="Blurry",
        qty=Decimal(2),
        unit_price=Decimal("50.00"),
        amount=Decimal("150.00"),
        mrp=Decimal("20.00"),
        batch="B1",
        item_date=date(2026, 11, 1),
        ocr_confidence=0.70,
        match=DrugMatch(
            drug_id="drug-1",
            composition="Paracetamol",
            strength="500 mg",
            form="Tablet",
            match_score=0.95,
        ),
    )
    ceiling_lookup = {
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
    generic_lookup = {
        ("Paracetamol", "500 mg"): GenericOption(
            drug_code="PMBJP-1",
            generic_name="Paracetamol 500mg",
            strength="500 mg",
            unit_price=Decimal("0.50"),
            source_version="pmbjp-2025-12",
        )
    }

    ctx = BillContext(bill_total=None, gst_rate=Decimal("0.12"), items=[low_ocr_item])
    flags = run_all_checks(ctx, ceiling_lookup, generic_lookup)

    assert len(flags) == 1
    assert flags[0].severity == "couldnt_verify"
    assert flags[0].amount is None
    assert total_possible_overcharge(flags) == Decimal(0)


def test_total_possible_overcharge_does_not_double_count_above_mrp_and_ceiling() -> None:
    """Per line, only the largest of above_mrp and ceiling_price is counted, plus arithmetic."""
    item = LineItem(
        line_no=1,
        raw_text="Scheduled drug x1 @ 120 MRP 100",
        name="Scheduled drug",
        qty=Decimal(1),
        unit_price=Decimal("120.00"),
        amount=Decimal("120.00"),
        mrp=Decimal("100.00"),
        batch="B1",
        item_date=date(2026, 11, 1),
        ocr_confidence=0.95,
        match=DrugMatch(
            drug_id="drug-1",
            composition="Paracetamol",
            strength="500 mg",
            form="Tablet",
            match_score=0.95,
        ),
    )
    ceiling_lookup = {
        "drug-1": CeilingPrice(
            formulation="Paracetamol",
            strength="500 mg",
            form="Tablet",
            unit="1 Tablet",
            # With gst_rate=0, allowed = 90.00 -> ceiling overcharge = 30.00; above_mrp = 20.00
            ceiling_price=Decimal("90.00"),
            order_no="S.O. 1234(E)",
            effective_date=date(2026, 4, 1),
            source_version="nppa-2026-04",
        )
    }

    ctx = BillContext(bill_total=None, gst_rate=Decimal(0), items=[item], as_of=date(2026, 11, 1))
    flags = run_all_checks(ctx, ceiling_lookup, {})

    assert total_possible_overcharge(flags) == Decimal("30.00")



def test_money_flag_must_say_where_its_reference_came_from() -> None:
    def make(evidence: dict, severity: str = "overcharge") -> Flag:
        return Flag("above_mrp", severity, 1, Decimal("5.00"), evidence, "msg")

    outside = {"source": "NPPA", "source_version": "v1", "effective_date": "2026-01-01"}
    make(outside)
    make(bill_source(None))  # the bill has no version and may have no date
    for bad in ({}, {**outside, "source": ""}, {**outside, "source_version": None},
                {**outside, "effective_date": None}):
        with pytest.raises(ValueError):
            make(bad)
    with pytest.raises(ValueError):
        make(outside, severity="review")
