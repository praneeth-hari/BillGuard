"""NPPA revision-notification rows (synthetic table cells, no download needed)."""

from data.extract_nppa_wpi import hindi_mismatches, parse_row


def _cells(serial: str, medicine: str, price: str) -> list[str]:
    return [serial, medicine, "Tablet\n400 mg", "1 Tablet", price, "1489(E)", "27-03-2025"]


def test_row_keeps_printed_text_and_new_order_details() -> None:
    row = parse_row(_cells("4", "Samplamine", "8.11"), 31, "S.O. 1(E)", "2026-04-01")
    assert row is not None
    assert (row["sl_no"], row["strength"], row["ceiling_price"]) == (4, "Tablet 400 mg", "8.11")
    assert (row["order_no"], row["effective_date"]) == ("S.O. 1(E)", "2026-04-01")
    assert row["previous_order"] == "1489(E) 27-03-2025"
    assert row["excluded_reason"] == ""


def test_header_rows_are_skipped_and_later_revisions_are_held_back() -> None:
    assert parse_row(["(1)", "(2)", "(3)", "(4)", "(5)", "(6a)", "(6b)"], 31, "o", "d") is None
    row = parse_row(_cells("561", "Oxaliplatin", "10.00"), 45, "o", "d")
    assert row is not None and row["excluded_reason"] == "revised 03-Nov-2026"


def test_prices_not_confirmed_by_the_hindi_table_are_listed() -> None:
    rows = [{"sl_no": 1, "ceiling_price": "8.11"}, {"sl_no": 2, "ceiling_price": "2.09"}]
    assert hindi_mismatches(rows, {1: "8.11", 2: "2.90"}) == [2]
    assert hindi_mismatches(rows, {1: "8.11"}) == [2]
