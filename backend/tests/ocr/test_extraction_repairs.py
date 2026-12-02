"""Tests for the OCR repair rules in the extractor (all synthetic text, no real bills)."""

from decimal import Decimal

from pipeline.extraction.extractor import _is_header_row, extract_bill_from_ocr
from pipeline.matching.matcher import normalise_bill_drug_name
from pipeline.ocr.engine import OcrBox, OcrRow

HEADER = "S.No Item Batch Exp Qty Rate Amount"


def _rows(*texts: str) -> list[OcrRow]:
    rows = [OcrRow(page=1, y_center=100, boxes=[], text=HEADER, confidence=0.95)]
    for i, text in enumerate(texts, start=1):
        rows.append(OcrRow(page=1, y_center=100 + 40 * i, boxes=[], text=text, confidence=0.95))
    rows.append(OcrRow(page=1, y_center=900, boxes=[], text="Grand Total: Rs. 1.00", confidence=0.95))
    return rows


def test_header_with_misread_letters_is_still_a_header() -> None:
    assert _is_header_row("S.No tem Batch Exp aty Rate Amount")
    assert not _is_header_row("12 MG Road, Secunderabad, Telangana")


def test_name_that_swallowed_batch_and_expiry_is_split() -> None:
    res = extract_bill_from_ocr(_rows("1 AncoolOralSuspensionSugarFreB4206112/2027 3 154.40 463.20"))
    assert len(res.items) == 1
    item = res.items[0]
    assert item.batch == "B42061"
    assert item.expiry == "12/2027"
    assert "42061" not in item.name


def test_batch_with_dot_before_expiry_is_split() -> None:
    res = extract_bill_from_ocr(_rows("1 Ascoril Syrup B42033.12/2027 1 116.10 116.10"))
    assert res.items[0].batch == "B42033"
    assert res.items[0].expiry == "12/2027"


def test_fused_decimals_are_split() -> None:
    res = extract_bill_from_ocr(_rows("3 AffusinTabletPR B42303 12/2027 2 268.80.537.60"))
    assert res.items[0].unit_price == Decimal("268.80")
    assert res.items[0].amount == Decimal("537.60")


def test_decimal_broken_by_a_space_is_joined() -> None:
    boxes = [
        OcrBox("2 Acogut Tablet B42332 12/2027 1", [[0, 0], [1, 0], [1, 1], [0, 1]], 0.9, 0, 1, 0, 1),
        OcrBox("215.", [[2, 0], [3, 0], [3, 1], [2, 1]], 0.9, 2, 3, 0, 1),
        OcrBox("46", [[4, 0], [5, 0], [5, 1], [4, 1]], 0.9, 4, 5, 0, 1),
        OcrBox("215.46", [[6, 0], [7, 0], [7, 1], [6, 1]], 0.9, 6, 7, 0, 1),
    ]
    row = OcrRow(page=1, y_center=140, boxes=boxes, text="2 Acogut Tablet B42332 12/2027 1 215. 46 215.46", confidence=0.9)
    rows = [OcrRow(page=1, y_center=100, boxes=[], text=HEADER, confidence=0.95), row]
    res = extract_bill_from_ocr(rows)
    assert res.items[0].unit_price == Decimal("215.46")


def test_qty_glued_to_rate_is_split_only_when_it_reproduces_the_amount() -> None:
    ok = extract_bill_from_ocr(_rows("1 Ascoril Syrup B42501 12/2027 3116.10 348.30"))
    assert ok.items[0].qty == Decimal(3)
    assert ok.items[0].unit_price == Decimal("116.10")

    # 3 x 116.10 is not 400.00, so the row is left unread instead of guessed.
    bad = extract_bill_from_ocr(_rows("1 Ascoril Syrup B42501 12/2027 3116.10 400.00"))
    assert bad.items == []


def test_expiry_with_a_stray_digit_is_repaired_and_name_stays_clean() -> None:
    res = extract_bill_from_ocr(_rows("1 Adilip 135 Tablet DR B42203 312/2027 2 181.80 363.60"))
    item = res.items[0]
    assert item.expiry == "12/2027"
    assert item.name == "Adilip 135 Tablet DR"


def test_name_normalisation_ignores_missing_spaces() -> None:
    assert normalise_bill_drug_name("Azulix1MF TabletPR") == normalise_bill_drug_name(
        "Azulix 1 MF Tablet PR"
    )
