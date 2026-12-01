"""Unit tests for shared data ingestion helpers in data.common."""

from decimal import Decimal

from data.common import (
    IngestSummary,
    clean_optional_text,
    normalise_text,
    parse_composition_and_strength,
    parse_money,
    parse_pack_size,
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


def test_parse_composition_and_strength_is_order_independent() -> None:
    """Combination drugs normalise to alphabetically sorted ingredients and strengths."""
    comp_a, str_a = parse_composition_and_strength("Caffeine (50mg) + Paracetamol (650mg)")
    comp_b, str_b = parse_composition_and_strength("Paracetamol (650mg) + Caffeine (50mg)")

    assert comp_a == "caffeine 50 mg + paracetamol 650 mg"
    assert str_a == "50 mg + 650 mg"
    assert comp_a == comp_b
    assert str_a == str_b

    comp_c, str_c = parse_composition_and_strength(
        "Levosalbutamol (1mg/5ml) + Ambroxol (30mg/5ml)"
    )
    assert comp_c == "ambroxol 30 mg/5 ml + levosalbutamol 1 mg/5 ml"
    assert str_c == "30 mg/5 ml + 1 mg/5 ml"


def test_parse_pack_size_handles_real_labels() -> None:
    """parse_pack_size extracts units_per_pack and unit_type from real-looking labels."""
    cases = [
        ("strip of 15 tablets", (15, "tablet")),
        ("strip of 10 capsules", (10, "capsule")),
        ("strip of 10 tablet sr", (10, "tablet")),
        ("bottle of 100 ml syrup", (100, "ml")),
        ("bottle of 30 ml Dry Syrup", (30, "ml")),
        ("vial of 1 injection", (1, "vial")),
        ("vial of 2 ml Injection", (2, "ml")),
        ("tube of 15 gm Cream", (15, "gm")),
        ("box of 20 sachets", (20, "sachet")),
        ("unknown pack", (None, None)),
    ]
    for label, expected in cases:
        assert parse_pack_size(label) == expected
