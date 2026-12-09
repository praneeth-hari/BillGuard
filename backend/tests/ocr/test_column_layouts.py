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
    assert item.pack_units == 10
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


def _rate_and_mrp_rows(
    qty: str = "2", mrp: str = "55.98", rate: str = "70.98", amount: str = "141.96",
    mrp_conf: float = 0.95, pack: str | None = None,
) -> list[OcrRow]:
    head = [("Item", 100, 200), ("Batch", 330, 380), ("Qty", 520, 560), ("MRP", 620, 660),
            ("Rate", 720, 760), ("Amount", 820, 880)]
    line = [("Avomine Tablet", 100, 240), ("B42041", 330, 400), (qty, 545, 560),
            (mrp, 610, 660), (rate, 710, 760), (amount, 820, 880)]
    if pack is not None:
        head.insert(1, ("Pack", 260, 300))
        line.insert(1, (pack, 270, 290))
    header = _row(100, head)
    boxes = [_box(t, x0, x1, 140, conf=mrp_conf if t == mrp else 0.95) for t, x0, x1 in line]
    body = OcrRow(page=1, y_center=140, boxes=boxes, text=" ".join(t for t, _, _ in line),
                  confidence=0.95)
    footer = _row(200, [("Net Amount", 700, 800), (amount, 820, 880)])
    return [header, body, footer]


def test_printed_mrp_is_read_when_bill_has_rate_and_mrp_columns() -> None:
    item = extract_bill_from_ocr(_rate_and_mrp_rows()).items[0]
    assert item.unit_price == Decimal("70.98")
    assert item.mrp == Decimal("55.98")


def test_mrp_only_column_is_the_price_charged_not_a_limit() -> None:
    header = _row(100, [("Item", 100, 200), ("Qty", 520, 560), ("MRP", 620, 660),
                        ("Amount", 820, 880)])
    body = _row(140, [("Avomine Tablet", 100, 240), ("2", 545, 560), ("55.98", 610, 660),
                      ("111.96", 820, 880)])
    item = extract_bill_from_ocr([header, body]).items[0]
    assert item.unit_price == Decimal("55.98")
    assert item.mrp is None


def test_unsure_or_inconsistent_printed_mrp_is_not_used() -> None:
    unsure = extract_bill_from_ocr(_rate_and_mrp_rows(mrp_conf=0.6)).items[0]
    assert unsure.mrp is None
    does_not_add_up = extract_bill_from_ocr(_rate_and_mrp_rows(amount="999.00")).items[0]
    assert does_not_add_up.mrp is None


def test_printed_pack_mrp_is_converted_to_the_per_unit_price() -> None:
    # 30 tablets at 70.00 per strip of 10 = 210.00; printed MRP 60.00 per strip -> 6.00 each.
    rows = _rate_and_mrp_rows(qty="30", mrp="60.00", rate="70.00", amount="210.00", pack="10")
    item = extract_bill_from_ocr(rows).items[0]
    assert item.unit_price == Decimal("7.00")
    assert item.mrp == Decimal("6.00")
