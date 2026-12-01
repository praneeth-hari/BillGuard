"""Unit tests for shared data ingestion helpers in data.common."""

from decimal import Decimal

from data.common import (
    IngestSummary,
    clean_optional_text,
    normalise_text,
    parse_money,
    parse_strength,
)


def test_normalise_text_collapses_and_lowercases() -> None:
    """normalise_text lowercases, trims, and collapses internal whitespace."""
    assert normalise_text("  Tab   Paracetamol  500mg \n ") == "tab paracetamol 500mg"
    assert normalise_text(None) == ""
    assert normalise_text("   ") == ""


def test_clean_optional_text_handles_blanks() -> None:
    """clean_optional_text preserves case and returns None for blank strings."""
    assert clean_optional_text("  Micro Labs  Ltd ") == "Micro Labs Ltd"
    assert clean_optional_text("   ") is None
    assert clean_optional_text(None) is None


def test_parse_money_handles_indian_formats_and_blanks() -> None:
    """parse_money handles Rs., ₹, commas, /-, and blanks."""
    assert parse_money("Rs. 1,234.50") == Decimal("1234.50")
    assert parse_money("₹ 45/-") == Decimal(45)
    assert parse_money("INR 2,500.75") == Decimal("2500.75")
    assert parse_money("  99.5 ") == Decimal("99.5")
    assert parse_money("") is None
    assert parse_money("   ") is None
    assert parse_money("N/A") is None
    assert parse_money("-") is None
    assert parse_money(None) is None
    assert parse_money("not-a-price") is None


def test_parse_strength_normalises_units_and_ratios() -> None:
    """parse_strength normalises spacing, converts sub-1g to mg, and handles ratios."""
    assert parse_strength("500mg") == "500 mg"
    assert parse_strength("500 mg") == "500 mg"
    assert parse_strength("0.5 g") == "500 mg"
    assert parse_strength("250mg/5ml") == "250 mg/5 ml"
    assert parse_strength("Paracetamol Tablets IP 650 mg") == "650 mg"
    assert parse_strength("Amoxycillin (500mg) + Clavulanic Acid (125mg)") == "500 mg"
    assert parse_strength("Vitamin D3 60000 IU") == "60000 iu"
    assert parse_strength("No strength here") is None
    assert parse_strength(None) is None


def test_ingest_summary_formats_top_skip_reasons() -> None:
    """IngestSummary tracks counts and formats top skip reasons."""
    summary = IngestSummary(source="medicines", version="v1", rows_read=10, rows_loaded=7)
    summary.skip("missing_brand_name")
    summary.skip("missing_brand_name")
    summary.skip("bad_price")

    text = summary.format_summary()
    assert "rows_read:    10" in text
    assert "rows_loaded:  7" in text
    assert "rows_skipped: 3" in text
    assert "missing_brand_name (2)" in text
