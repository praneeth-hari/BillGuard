"""Tests for evaluation line alignment with duplicate-name pairs."""

import sys
from decimal import Decimal
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from eval.run_eval import _align_lines

from pipeline.extraction.extractor import ExtractedLine


def test_align_lines_preserves_order_and_qty_for_duplicate_name_pair() -> None:
    """Two lines with the same name align by (name, qty, amount, line order) without swapping."""
    gt_items = [
        {"name": "Dolo 650 Tablet", "qty": 1, "unit_price": "30.00", "amount": "30.00"},
        {"name": "Augmentin 625 Duo Tablet", "qty": 2, "unit_price": "200.00", "amount": "400.00"},
        {"name": "Dolo 650 Tablet", "qty": 1, "unit_price": "30.00", "amount": "30.00"},
    ]
    ext_items = [
        ExtractedLine(
            line_no=1,
            raw_text="1 Dolo 650 Tablet B1 12/2027 1 30.00 30.00",
            name="Dolo 650 Tablet",
            batch="B1",
            expiry="12/2027",
            qty=Decimal(1),
            unit_price=Decimal("30.00"),
            amount=Decimal("30.00"),
            ocr_confidence=0.95,
        ),
        ExtractedLine(
            line_no=2,
            raw_text="2 Augmentin 625 Duo Tablet B2 12/2027 2 200.00 400.00",
            name="Augmentin 625 Duo Tablet",
            batch="B2",
            expiry="12/2027",
            qty=Decimal(2),
            unit_price=Decimal("200.00"),
            amount=Decimal("400.00"),
            ocr_confidence=0.95,
        ),
        ExtractedLine(
            line_no=3,
            raw_text="3 Dolo 650 Tablet B1 12/2027 1 30.00 30.00",
            name="Dolo 650 Tablet",
            batch="B1",
            expiry="12/2027",
            qty=Decimal(1),
            unit_price=Decimal("30.00"),
            amount=Decimal("30.00"),
            ocr_confidence=0.95,
        ),
    ]

    aligned = _align_lines(gt_items, ext_items)
    assert aligned[1].line_no == 1
    assert aligned[2].line_no == 2
    assert aligned[3].line_no == 3
