"""Two-reader consensus rules (synthetic lines only)."""

from decimal import Decimal

from pipeline.extraction.ensemble import choose_line, line_adds_up, merge_extractions, merge_lines
from pipeline.extraction.extractor import ExtractedFooter, ExtractedLine, ExtractionResult
from pipeline.ocr.engine import OcrRow


def _line(name: str, qty: str, rate: str, amount: str, conf: float = 0.9, **kw) -> ExtractedLine:
    return ExtractedLine(
        line_no=1, raw_text=name, name=name, batch=None, expiry=None, qty=Decimal(qty),
        unit_price=Decimal(rate), amount=Decimal(amount), ocr_confidence=conf, **kw,
    )


def test_line_that_adds_up_is_trusted() -> None:
    assert line_adds_up(_line("Ascoril Syrup", "3", "116.10", "348.30"))
    assert not line_adds_up(_line("Ascoril Syrup", "33", "116.10", "348.30"))


def test_recovered_or_zero_confidence_numbers_are_not_trusted() -> None:
    assert not line_adds_up(_line("A", "1", "10", "10", recovered_field="unit_price"))
    assert not line_adds_up(_line("A", "1", "10", "10", number_confidence=0.0))


def test_when_readers_disagree_the_one_that_adds_up_wins() -> None:
    first = _line("Augmentin DDS", "33", "155.70", "467.10")  # misread quantity
    second = _line("Augmentin DDS Suspension", "3", "155.70", "467.10")
    assert choose_line(first, second).qty == Decimal(3)
    assert choose_line(second, first).qty == Decimal(3)


def test_agreement_keeps_the_numbers() -> None:
    first = _line("Aztor Asp", "2", "34.65", "69.30")
    second = _line("Aztor Asp 75 Capsule", "2", "34.65", "69.30")
    chosen = choose_line(first, second)
    assert chosen.amount == Decimal("69.30")
    assert chosen.name == "Aztor Asp 75 Capsule"


def test_planted_arithmetic_error_survives_when_both_readers_agree() -> None:
    first = _line("Advent 625 Tablet", "1", "201.10", "221.10")
    second = _line("Advent 625 Tablet", "1", "201.10", "221.10")
    chosen = choose_line(first, second)
    assert chosen.amount == Decimal("221.10")  # left for the arithmetic rule to flag


def test_disagreement_with_neither_adding_up_means_couldnt_verify() -> None:
    first = _line("Cefix 200", "2", "88.00", "170.00")
    second = _line("Cefix 200", "2", "86.00", "170.00")
    assert choose_line(first, second).number_confidence == 0.0


def test_reading_rejected_by_its_own_parser_does_not_veto_a_clean_one() -> None:
    clean = _line("Alerfix Total Tablet", "2", "235.82", "491.64", number_confidence=0.99)
    scrambled = _line("Alerfix Total Tablet", "235.82", "491.64", "2", number_confidence=0.0)
    for chosen in (choose_line(clean, scrambled), choose_line(scrambled, clean)):
        assert (chosen.qty, chosen.unit_price, chosen.amount) == (clean.qty, clean.unit_price, clean.amount)
        assert chosen.number_confidence == 0.99


def test_lines_only_one_reader_found_are_kept() -> None:
    merged = merge_lines(
        [_line("Dolo 650 Tablet", "1", "30.00", "30.00")],
        [_line("Dolo 650 Tablet", "1", "30.00", "30.00"), _line("Zerodol SP Tablet", "2", "50.00", "100.00")],
    )
    assert [m.name for m in merged] == ["Dolo 650 Tablet", "Zerodol SP Tablet"]
    assert [m.line_no for m in merged] == [1, 2]


def test_leftover_row_explained_by_a_merged_line_is_dropped() -> None:
    row = OcrRow(page=1, y_center=10, boxes=[], text="1 Advent 625 Tablet B42431 12/2027 201.10 221.10", confidence=0.9)
    other = OcrRow(page=1, y_center=20, boxes=[], text="Some unexplained text row", confidence=0.9)
    primary = ExtractionResult(items=[], unparsed_lines=[row, other], footer=ExtractedFooter())
    second = ExtractionResult(
        items=[_line("Advent 625 Tablet", "1", "201.10", "221.10")],
        unparsed_lines=[],
        footer=ExtractedFooter(bill_total=Decimal("221.10")),
    )
    merged = merge_extractions(primary, second)
    assert len(merged.items) == 1
    assert merged.unparsed_lines == [other]
    assert merged.footer.bill_total == Decimal("221.10")


def test_tilted_rows_are_levelled_before_grouping() -> None:
    from pipeline.ocr.engine import OcrBox
    from pipeline.ocr.ocria import _group_with_tilt_correction

    def box(text: str, x: float, y: float) -> OcrBox:
        return OcrBox(text, [[x, y - 6], [x + 40, y - 6], [x + 40, y + 6], [x, y + 6]], 0.9, x, x + 40, y, 12.0)

    slope = 0.03  # a 1.7 degree tilt: the right of each row sits lower than the left
    boxes = []
    for row, y0 in enumerate((100.0, 140.0)):
        for col, x in enumerate((0.0, 120.0, 240.0, 360.0, 480.0)):
            boxes.append(box(f"r{row}c{col}", x, y0 + slope * x))
    rows = _group_with_tilt_correction(boxes, 1)
    assert [len(r.boxes) for r in rows] == [5, 5]


def test_fuller_name_is_kept_when_the_other_is_a_subset() -> None:
    first = _line("Pantoprazole Gastro Resistant Tablets IP 40 mg", "10", "1.21", "12.10")
    second = _line("Gastro Resistant Tablets IP 40 mg", "10", "1.21", "12.10")
    assert choose_line(first, second).name == first.name
