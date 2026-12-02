"""Header-driven column reading on synthetic layouts (no real bills)."""

from decimal import Decimal

from pipeline.extraction.columns import detect_layout, normalise_expiry
from pipeline.extraction.extractor import extract_bill_from_ocr
from pipeline.ocr.engine import OcrBox, OcrRow


def _box(text: str, x0: float, x1: float, y: float, conf: float = 0.95) -> OcrBox:
    pts = [[x0, y - 5], [x1, y - 5], [x1, y + 5], [x0, y + 5]]
    return OcrBox(text, pts, conf, x0, x1, y - 5, y + 5)


def _row(y: float, cells: list[tuple[str, float, float]]) -> OcrRow:
    boxes = [_box(t, a, b, y) for t, a, b in cells]
    return OcrRow(page=1, y_center=y, boxes=boxes, text=" ".join(t for t, _, _ in cells), confidence=0.95)


def _pack_layout_rows() -> list[OcrRow]:
    header = _row(
        100,
        [("Product", 100, 200), ("Pack", 300, 360), ("Batch", 420, 490), ("Exp", 540, 590),
         ("Qty", 640, 690), ("MRP", 740, 800), ("Dis. Amount", 850, 960), ("Amount", 1050, 1130)],
    )
    first = _row(
        140,
        [("Alphacold Tablets", 100, 240), ("10", 310, 340), ("AB123", 420, 490), ("4/25", 540, 590),
         ("30", 650, 680), ("70.00", 740, 800), ("0.00", 870, 920), ("210.00", 1050, 1130)],
    )
    wrapped = _row(170, [("Forte", 100, 150)])
    manufacturer = _row(200, [("Mnf By: Synthetic Pharma", 100, 300)])
    footer = _row(260, [("Net Amount", 900, 1000), ("210", 1050, 1100)])
    return [header, first, wrapped, manufacturer, footer]


def test_pack_size_mrp_layout_is_read_by_header() -> None:
    res = extract_bill_from_ocr(_pack_layout_rows())
    assert len(res.items) == 1
    item = res.items[0]
    assert item.name == "Alphacold Tablets Forte"
    assert item.qty == Decimal(30)
    assert item.amount == Decimal("210.00")
    assert item.unit_price == Decimal("7.00")  # 70.00 per pack of 10
    assert item.expiry == "04/2025"
    assert item.batch == "AB123"
    assert (item.number_confidence or 0) > 0.8


def test_amounts_that_do_not_add_up_get_zero_number_confidence() -> None:
    rows = _pack_layout_rows()
    rows[1] = _row(
        140,
        [("Alphacold Tablets", 100, 240), ("10", 310, 340), ("AB123", 420, 490), ("4/25", 540, 590),
         ("30", 650, 680), ("70.00", 740, 800), ("0.00", 870, 920), ("999.00", 1050, 1130)],
    )
    item = extract_bill_from_ocr(rows).items[0]
    assert item.number_confidence == 0.0


def test_standard_layout_still_uses_the_fixed_parser() -> None:
    header = _row(
        100,
        [("Item", 100, 160), ("Batch", 300, 360), ("Exp", 420, 470), ("Qty", 540, 580),
         ("Rate", 660, 710), ("Amount", 800, 880)],
    )
    layout = detect_layout([header], 0)
    assert layout is not None and layout.is_standard


def test_expiry_formats_are_normalised() -> None:
    assert normalise_expiry("Jun-2019") == "06/2019"
    assert normalise_expiry("4/25") == "04/2025"
    assert normalise_expiry("06/2027") == "06/2027"
    assert normalise_expiry("garbage") is None
