"""Unit tests for shared plain-language check labels and flag display builder."""

from __future__ import annotations

from decimal import Decimal

from app.display import CHECK_LABELS, build_flag_display


def test_build_flag_display_for_all_five_checks() -> None:
    # 1. above_mrp
    above = build_flag_display(
        check="above_mrp",
        severity="overcharge",
        amount=Decimal("30.00"),
        evidence={
            "bill_line_text": "1 Avomine Tablet B42041 12/2027 2 70.98 141.96",
            "rule": "above_mrp",
            "values_compared": {"unit_price": "70.98", "mrp": "55.98", "qty": "2"},
            "formula": "(unit_price - mrp) * qty",
        },
    )
    assert above["title"] == CHECK_LABELS["above_mrp"]
    assert "₹70.98" in above["summary"] and "₹55.98" in above["summary"]
    assert above["reference"] == "MRP printed on bill"
    assert above["calculation"] == "(₹70.98 − ₹55.98) × 2 = ₹30.00"
    assert above["amount_text"] == "₹30.00"
    assert above["stale"] is False
    assert above["values_compared"] == [
        {"key": "unit_price", "label": "Unit price", "value": "₹70.98"},
        {"key": "mrp", "label": "MRP", "value": "₹55.98"},
        {"key": "qty", "label": "Qty", "value": "2"},
    ]

    # 2. ceiling_price (stale and active)
    stale_ceiling = build_flag_display(
        check="ceiling_price",
        severity="review",
        amount=None,
        evidence={
            "bill_line_text": "2 Paracetamol 500 10 25.00 25.00",
            "rule": "ceiling_price",
            "values_compared": {
                "effective_date": "2020-09-30",
                "as_of": "2026-11-05",
                "age_days": 2227,
                "max_age_days": 400,
            },
            "order_no": "DPCO 2013",
            "effective_date": "2020-09-30",
            "source_version": "nppa-dpco-2020-09",
        },
    )
    assert stale_ceiling["title"] == "Above government ceiling price"
    assert stale_ceiling["stale"] is True
    assert "30 Sep 2020" in stale_ceiling["reference"]
    assert "DPCO 2013" in stale_ceiling["reference"]
    assert stale_ceiling["amount_text"] == "Not counted"

    # 3. arithmetic (line level)
    arith = build_flag_display(
        check="arithmetic",
        severity="overcharge",
        amount=Decimal("10.00"),
        evidence={
            "bill_line_text": "3 Sample Tab 2 20.00 50.00",
            "rule": "arithmetic",
            "values_compared": {
                "qty": "2",
                "unit_price": "20.00",
                "expected_amount": "40.00",
                "billed_amount": "50.00",
                "difference": "10.00",
            },
        },
    )
    assert arith["title"] == "Calculation error"
    assert "₹50.00" in arith["summary"] and "₹40.00" in arith["summary"]
    assert arith["calculation"] == "₹50.00 − (2 × ₹20.00) = ₹10.00"
    assert arith["amount_text"] == "₹10.00"

    # 4. duplicate
    dup = build_flag_display(
        check="duplicate",
        severity="review",
        amount=None,
        evidence={
            "bill_line_text": "4 Dolo 650 1 30.00 30.00",
            "rule": "duplicate",
            "values_compared": {
                "first_line_no": 1,
                "item_date": "2026-11-05",
                "batch": "B123",
            },
        },
    )
    assert dup["title"] == "Possible duplicate item"
    assert "line 1" in dup["summary"]
    assert dup["amount_text"] == "Not counted"

    # 5. generic_saving
    gen = build_flag_display(
        check="generic_saving",
        severity="info",
        amount=None,
        evidence={
            "bill_line_text": "5 Branded Tab 10 50.00 50.00",
            "rule": "generic_saving",
            "values_compared": {
                "billed_unit_price": "50.00",
                "generic_unit_price": "12.00",
                "qty": "1",
                "possible_saving": "38.00",
            },
            "generic_name": "Paracetamol 500mg",
            "source_version": "pmbjp-2026",
        },
    )
    assert gen["title"] == "Cheaper generic available"
    assert "₹38.00 less per unit" in gen["summary"]
    assert "ask your pharmacist or doctor before switching" in gen["summary"]
    assert "equivalent" not in gen["summary"].lower()
    assert gen["calculation"] == "(₹50.00 − ₹12.00) × 1 = ₹38.00"
    assert gen["amount_text"] == "₹38.00"


def test_build_flag_display_all_checks_in_all_three_languages() -> None:
    """All 5 checks in en/hi/te preserve exact amounts and never leak raw check codes."""
    cases = [
        (
            "above_mrp",
            "overcharge",
            Decimal("30.00"),
            {"values_compared": {"unit_price": "70.98", "mrp": "55.98", "qty": "2"}},
            ["₹70.98", "₹55.98", "₹30.00"],
        ),
        (
            "ceiling_price",
            "overcharge",
            Decimal("16.80"),
            {
                "order_no": "DPCO-2013",
                "effective_date": "2020-09-30",
                "source_version": "nppa-2025",
                "values_compared": {
                    "unit_price": "20.00",
                    "allowed_unit_price": "11.60",
                    "ceiling_price": "10.36",
                    "qty": "2",
                },
            },
            ["₹20.00", "₹11.60", "₹10.36", "₹16.80"],
        ),
        (
            "arithmetic",
            "overcharge",
            Decimal("10.00"),
            {
                "values_compared": {
                    "qty": "2",
                    "unit_price": "20.00",
                    "expected_amount": "40.00",
                    "billed_amount": "50.00",
                }
            },
            ["₹50.00", "₹20.00", "₹40.00", "₹10.00"],
        ),
        (
            "duplicate",
            "review",
            None,
            {"values_compared": {"first_line_no": 1, "item_date": "2026-11-05", "batch": "B123"}},
            ["1", "B123"],
        ),
        (
            "generic_saving",
            "info",
            None,
            {
                "source_version": "pmbjp-2026-12-01",
                "unit_type": "strip",
                "values_compared": {
                    "billed_unit_price": "50.00",
                    "generic_unit_price": "12.00",
                    "qty": "1",
                    "possible_saving": "38.00",
                },
            },
            ["₹50.00", "₹12.00", "₹38.00"],
        ),
    ]

    for lang in ("en", "hi", "te"):
        for check, severity, amount, evidence, expected_tokens in cases:
            out = build_flag_display(
                check=check,
                severity=severity,
                amount=amount,
                evidence=evidence,
                lang=lang,
            )
            combined = " ".join(
                [out["title"], out["summary"], out["reference"], out["calculation"], out["amount_text"]]
            )
            for code in ("above_mrp", "ceiling_price", "generic_saving", "arithmetic"):
                assert code not in combined, f"Raw code {code} leaked in {lang}/{check}: {combined}"
            assert out["title"] != check
            for tok in expected_tokens:
                assert tok in combined, f"Expected {tok} in {lang}/{check}: {combined}"
            if check == "generic_saving":
                if lang == "en":
                    assert "per strip" in out["summary"]
                    assert "ask your pharmacist or doctor before switching" in out["summary"]
                elif lang == "hi":
                    assert "प्रति स्ट्रिप" in out["summary"]
                    assert "फ़ार्मासिस्ट या डॉक्टर से पूछें" in out["summary"]
                elif lang == "te":
                    assert "స్ట్రిప్‌కు" in out["summary"]
                    assert "ఫార్మసిస్ట్ లేదా డాక్టర్‌ను అడగండి" in out["summary"]


def test_dataset_mrp_review_says_mrp_may_be_outdated_in_all_languages() -> None:
    evidence = {
        "bill_line_text": "Dolo 650 x2 @ 40.00",
        "rule": "above_mrp",
        "values_compared": {"unit_price": "40.00", "mrp": "34.27", "qty": "2"},
        "formula": "unit_price > dataset_mrp (bill prints no MRP)",
        "mrp_source": "dataset",
        "source": "Indian Medicine Dataset",
        "source_version": "imd-2026-12",
    }
    expected = {"en": "out of date", "hi": "पुराना", "te": "పాతది"}
    for lang, phrase in expected.items():
        display = build_flag_display(
            check="above_mrp", severity="review", amount=None, evidence=evidence, lang=lang
        )
        assert phrase in display["summary"]
        assert "imd-2026-12" in display["reference"]
