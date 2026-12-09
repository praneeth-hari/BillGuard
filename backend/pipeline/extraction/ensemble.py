"""Combine two independent readings of the same bill into one.

BillGuard reads every bill twice, with two different OCR engines. Where they agree, the line is
kept. Where they disagree, the reading whose numbers add up (quantity x rate = amount) wins.
When they disagree and neither adds up, the numbers are marked unreliable (number confidence 0),
which every price check treats as "couldn't verify". A reading that its own parser already
rejected (number confidence 0 or a recomputed field) is not counted as a disagreement. The engines
never vote on a price.

Pure functions, no I/O.
"""

import dataclasses
from decimal import Decimal
from pathlib import Path

from rapidfuzz import fuzz

from pipeline.extraction.extractor import (
    ExtractedFooter,
    ExtractedLine,
    ExtractionResult,
    extract_bill_from_ocr,
)
from pipeline.matching.matcher import normalise_bill_drug_name
from pipeline.ocr.ocria import run_ocria

NAME_MATCH_MIN = 70.0  # fuzzy name score (0-100) to treat two lines as the same bill line
UNPARSED_COVERED_MIN = 85.0  # a leftover row this similar to a read line is not "unread"
_ABS_TOLERANCE = Decimal("0.02")
_REL_TOLERANCE = Decimal("0.005")


def _numbers_rejected(line: ExtractedLine) -> bool:
    """True when the parser itself did not trust the numbers (recomputed or scrambled columns)."""
    return bool(line.recovered_field) or (
        line.number_confidence is not None and line.number_confidence <= 0
    )


def line_adds_up(line: ExtractedLine) -> bool:
    """True when the numbers were read directly and quantity x rate reproduces the amount."""
    if _numbers_rejected(line):
        return False
    tolerance = max(_ABS_TOLERANCE, abs(line.amount) * _REL_TOLERANCE)
    return abs(line.qty * line.unit_price - line.amount) <= tolerance


def _same_numbers(a: ExtractedLine, b: ExtractedLine) -> bool:
    return (a.qty, a.unit_price, a.amount) == (b.qty, b.unit_price, b.amount)


def _name_score(a: ExtractedLine, b: ExtractedLine) -> float:
    return float(fuzz.token_set_ratio(normalise_bill_drug_name(a.name), normalise_bill_drug_name(b.name)))


def _fuller_name(chosen: ExtractedLine, other: ExtractedLine) -> ExtractedLine:
    """If one reader's name is a word-for-word subset of the other's, keep the fuller name."""
    mine = set(normalise_bill_drug_name(chosen.name).split())
    theirs = set(normalise_bill_drug_name(other.name).split())
    extra = theirs - mine
    # Only words count: stray batch or expiry digits glued onto a name must not win.
    if mine and mine < theirs and all(w.isalpha() and len(w) >= 4 for w in extra):
        return dataclasses.replace(chosen, name=other.name)
    return chosen


def choose_line(primary: ExtractedLine, second: ExtractedLine) -> ExtractedLine:
    """Pick the better reading of one bill line (the second reader's name reads better)."""
    if _same_numbers(primary, second):
        return _fuller_name(second, primary)
    primary_ok, second_ok = line_adds_up(primary), line_adds_up(second)
    if second_ok and not primary_ok:
        return _fuller_name(second, primary)
    if primary_ok and not second_ok:
        return _fuller_name(primary, second)
    if primary_ok and second_ok:
        if second.ocr_confidence >= primary.ocr_confidence:
            return _fuller_name(second, primary)
        return _fuller_name(primary, second)
    # Neither adds up. A clean reading still stands against one its own parser rejected, so a
    # real calculation error is not hidden by the other reader scrambling the columns.
    if _numbers_rejected(second) and not _numbers_rejected(primary):
        return _fuller_name(primary, second)
    if _numbers_rejected(primary) and not _numbers_rejected(second):
        return _fuller_name(second, primary)
    return dataclasses.replace(_fuller_name(primary, second), number_confidence=0.0)


def merge_lines(primary: list[ExtractedLine], second: list[ExtractedLine]) -> list[ExtractedLine]:
    """Pair lines across the two readings by name, choose the better of each pair, keep the rest."""
    used: set[int] = set()
    merged: list[ExtractedLine] = []
    for line in primary:
        best_index, best_score = None, 0.0
        for j, other in enumerate(second):
            if j in used:
                continue
            score = _name_score(line, other)
            if score > best_score:
                best_index, best_score = j, score
        if best_index is None or best_score < NAME_MATCH_MIN:
            merged.append(line)
            continue
        used.add(best_index)
        merged.append(choose_line(line, second[best_index]))
    merged.extend(other for j, other in enumerate(second) if j not in used)
    return [dataclasses.replace(line, line_no=n) for n, line in enumerate(merged, start=1)]


def _merge_footers(primary: ExtractedFooter, second: ExtractedFooter) -> ExtractedFooter:
    """Keep the primary footer; fill only the fields it could not read."""
    values = {
        f.name: getattr(primary, f.name)
        if getattr(primary, f.name) is not None
        else getattr(second, f.name)
        for f in dataclasses.fields(ExtractedFooter)
    }
    return ExtractedFooter(**values)


def merge_extractions(primary: ExtractionResult, second: ExtractionResult) -> ExtractionResult:
    """Merge two full extractions. Leftover rows that a merged line already explains are dropped."""
    items = merge_lines(primary.items, second.items)
    names = [normalise_bill_drug_name(item.name) for item in items if item.name]
    leftovers = []
    for row in primary.unparsed_lines:
        text = normalise_bill_drug_name(row.text)
        covered = any(fuzz.partial_ratio(name, text) >= UNPARSED_COVERED_MIN for name in names if name)
        if not covered:
            leftovers.append(row)
    if not items:
        leftovers = list(primary.unparsed_lines)
    return ExtractionResult(
        items=items,
        unparsed_lines=leftovers,
        footer=_merge_footers(primary.footer, second.footer),
    )


def add_second_reading(file_path: Path, primary: ExtractionResult) -> ExtractionResult:
    """Read the bill with the second OCR engine and merge; unchanged if it is unavailable."""
    rows = run_ocria(file_path)
    if not rows:
        return primary
    return merge_extractions(primary, extract_bill_from_ocr(rows))
