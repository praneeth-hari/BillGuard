"""Tests for OCR row grouping, footer parsing, extraction, and sample images."""

from datetime import date
from decimal import Decimal
from pathlib import Path

from pipeline.extraction.extractor import extract_bill_from_ocr, parse_footer
from pipeline.ocr.engine import (
    OcrBox,
    OcrRow,
    group_boxes_into_rows,
    preprocess_image,
    run_ocr,
)

SAMPLES_DIR = Path(__file__).resolve().parents[3] / "eval" / "sample_bills"


def _box(text: str, x1: float, y1: float, x2: float, y2: float, conf: float = 0.95) -> OcrBox:
    return OcrBox(
        text=text,
        bbox=[[x1, y1], [x2, y1], [x2, y2], [x1, y2]],
        confidence=conf,
        x_min=x1,
        x_max=x2,
        y_center=(y1 + y2) / 2.0,
        height=y2 - y1,
    )


def test_group_boxes_into_rows_sorts_top_to_bottom_and_left_to_right() -> None:
    """OCR boxes on similar y-centers group into one left-to-right row."""
    boxes = [
        _box("50.00", 500, 102, 560, 120, conf=0.90),
        _box("1 Dolo 650", 40, 100, 200, 118, conf=0.96),
        _box("Subtotal: 50.00", 400, 200, 560, 218, conf=0.92),
    ]
    rows = group_boxes_into_rows(boxes)

    assert len(rows) == 2
    assert rows[0].text == "1 Dolo 650 50.00"
    assert rows[0].confidence == 0.90
    assert rows[1].text == "Subtotal: 50.00"


def test_parse_footer_extracts_subtotal_gst_discount_total_and_date() -> None:
    """Footer parser extracts subtotal, GST rate & amount, discount, total, and date."""
    rows = [
        OcrRow(page=1, y_center=50, boxes=[], text="Bill No: BG-1   Date: 2026-11-15", confidence=0.95),
        OcrRow(page=1, y_center=300, boxes=[], text="Subtotal: Rs. 200.00", confidence=0.95),
        OcrRow(page=1, y_center=330, boxes=[], text="GST (5%): Rs. 10.00", confidence=0.95),
        OcrRow(page=1, y_center=360, boxes=[], text="Discount: Rs. 5.00", confidence=0.95),
        OcrRow(page=1, y_center=390, boxes=[], text="Grand Total: Rs. 205.00", confidence=0.95),
    ]
    footer = parse_footer(rows)

    assert footer.bill_date == date(2026, 11, 15)
    assert footer.subtotal == Decimal("200.00")
    assert footer.tax_total == Decimal("10.00")
    assert footer.gst_rate == Decimal("0.05")
    assert footer.discount_total == Decimal("5.00")
    assert footer.bill_total == Decimal("205.00")


def test_extract_keeps_unparsed_table_rows() -> None:
    """Unparseable rows inside the table body are kept in unparsed_lines."""
    rows = [
        OcrRow(page=1, y_center=100, boxes=[], text="S.No Item Batch Exp Qty Rate Amount", confidence=0.95),
        OcrRow(page=1, y_center=140, boxes=[], text="1 Dolo 650 Tablet B123 12/2027 2 30.00 60.00", confidence=0.92),
        OcrRow(page=1, y_center=180, boxes=[], text="garbled unreadable row", confidence=0.60),
        OcrRow(page=1, y_center=220, boxes=[], text="Grand Total: Rs. 60.00", confidence=0.95),
    ]
    res = extract_bill_from_ocr(rows)

    assert len(res.items) == 1
    assert res.items[0].name == "Dolo 650 Tablet"
    assert res.items[0].qty == Decimal(2)
    assert res.items[0].unit_price == Decimal("30.00")
    assert res.items[0].amount == Decimal("60.00")
    assert len(res.unparsed_lines) == 1
    assert res.unparsed_lines[0].text == "garbled unreadable row"


def test_ocr_and_extraction_on_two_committed_sample_images() -> None:
    """OCR + extraction succeeds on committed sample images bill_001.png and bill_002.png."""
    for name in ("bill_001.png", "bill_002.png"):
        rows = run_ocr(SAMPLES_DIR / name)
        assert len(rows) >= 5
        res = extract_bill_from_ocr(rows)
        assert len(res.items) >= 2
        assert res.footer.bill_total is not None


def test_extract_fixes_numeric_ocr_confusions_and_recovers_missing_amount() -> None:
    """Numeric OCR confusions (O/0, l/1, S/5) are fixed and 1 missing number is recovered."""
    rows = [
        OcrRow(page=1, y_center=100, boxes=[], text="S.No Item Batch Exp Qty Rate Amount", confidence=0.95),
        OcrRow(page=1, y_center=140, boxes=[], text="1 Solvin Tablet B123 12/2027 2 5O.0O 1OO.00", confidence=0.95),
        OcrRow(page=1, y_center=180, boxes=[], text="2 Dolo 650 Tablet B124 12/2027 3 30.00 ???", confidence=0.92),
        OcrRow(page=1, y_center=220, boxes=[], text="Grand Total: Rs. 190.00", confidence=0.95),
    ]
    res = extract_bill_from_ocr(rows)

    assert len(res.items) == 2
    assert res.items[0].name == "Solvin Tablet"
    assert res.items[0].unit_price == Decimal("50.00")
    assert res.items[0].amount == Decimal("100.00")
    assert res.items[0].recovered_field is None

    assert res.items[1].amount == Decimal("90.00")
    assert res.items[1].recovered_field == "amount"
    assert res.items[1].ocr_confidence < 0.92


def test_extract_ignores_total_inside_drug_name_and_splits_glued_batch_expiry() -> None:
    """Medicine names with 'Total' do not trigger footer; glued batch/expiry split cleanly."""
    rows = [
        OcrRow(page=1, y_center=100, boxes=[], text="S.No Item Batch Exp Qty Rate Amount", confidence=0.95),
        OcrRow(page=1, y_center=140, boxes=[], text="1 AlerfixTotal Tablet SR B42071 12/2027 2 235.82 471.64", confidence=0.95),
        OcrRow(page=1, y_center=180, boxes=[], text="2 Alrgee 120mg Tablet B4210312/2027 1 29.93 29.93", confidence=0.95),
        OcrRow(page=1, y_center=220, boxes=[], text="3 AdventForte457mgSyrupTangyOB42252 12/2027 1 100.00 100.00", confidence=0.95),
        OcrRow(page=1, y_center=260, boxes=[], text="Grand Total: Rs. 601.57", confidence=0.95),
    ]
    res = extract_bill_from_ocr(rows)

    assert len(res.items) == 3
    assert res.items[0].name == "AlerfixTotal Tablet SR"
    assert res.items[1].batch == "B42103"
    assert res.items[1].expiry == "12/2027"
    assert res.items[2].batch == "B42252"


def test_preprocess_image_upscales_small_images_to_grayscale() -> None:
    """preprocess_image upscales images with shorter side < 1500px 2x and converts to L."""
    from PIL import Image

    small = Image.new("RGB", (800, 400), "white")
    out_small = preprocess_image(small)
    assert out_small.size == (1600, 800)
    assert out_small.mode == "L"

    large = Image.new("RGB", (2000, 1600), "white")
    out_large = preprocess_image(large)
    assert out_large.size == (2000, 1600)
    assert out_large.mode == "L"


def test_parse_footer_handles_gst_ocr_confusion_gsy() -> None:
    """Footer parser handles OCR confusion GSY(5%) -> tax_total and gst_rate."""
    rows = [
        OcrRow(page=1, y_center=300, boxes=[], text="Subtotal:Rs.1108.04", confidence=0.98),
        OcrRow(page=1, y_center=330, boxes=[], text="GSY(5%):Rs.55.40", confidence=0.89),
        OcrRow(page=1, y_center=360, boxes=[], text="Discount:Rs.0.00", confidence=0.97),
        OcrRow(page=1, y_center=390, boxes=[], text="Grand Total:Rs.1163.44", confidence=0.98),
    ]
    footer = parse_footer(rows)
    assert footer.tax_total == Decimal("55.40")
    assert footer.gst_rate == Decimal("0.05")
    assert footer.bill_total == Decimal("1163.44")
