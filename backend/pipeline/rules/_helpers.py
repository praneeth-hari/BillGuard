"""Shared evidence, rounding, and confidence helpers for rules checks."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from pipeline.rules.constants import DRUG_MATCH_THRESHOLD, OCR_CONFIDENCE_THRESHOLD
from pipeline.rules.models import BILL_SOURCE, Flag, LineItem

_TWO_PLACES = Decimal("0.01")


def round_money(value: Decimal) -> Decimal:
    """Round a Decimal money amount to 2 decimal places using ROUND_HALF_UP."""
    return value.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)


def build_evidence(
    bill_line_text: str,
    rule: str,
    values_compared: dict[str, Any],
    formula: str,
    **extra: Any,
) -> dict[str, Any]:
    """Build a structured evidence dictionary with required audit fields."""
    evidence: dict[str, Any] = {
        "bill_line_text": bill_line_text,
        "rule": rule,
        "values_compared": values_compared,
        "formula": formula,
    }
    evidence.update(extra)
    return evidence


def bill_source(bill_date: date | None) -> dict[str, str | None]:
    """Source fields for evidence taken from the bill itself."""
    return {
        "source": BILL_SOURCE,
        "source_version": None,
        "effective_date": bill_date.isoformat() if bill_date else None,
    }


def check_ocr_confidence(check: str, item: LineItem) -> Flag | None:
    """Return a couldnt_verify flag if OCR confidence is below threshold.

    Every price check compares money values, so the number columns' confidence counts too:
    a rate OCR could not read well (or had to be recomputed) is never used to accuse.
    """
    confidence = item.ocr_confidence
    if item.number_confidence is not None:
        confidence = min(confidence, item.number_confidence)
    if confidence < OCR_CONFIDENCE_THRESHOLD:
        return Flag(
            check=check,
            severity="couldnt_verify",
            line_no=item.line_no,
            amount=None,
            evidence=build_evidence(
                bill_line_text=item.raw_text,
                rule=check,
                values_compared={
                    "ocr_confidence": confidence,
                    "threshold": OCR_CONFIDENCE_THRESHOLD,
                },
                formula="ocr_confidence < OCR_CONFIDENCE_THRESHOLD",
            ),
            message=(
                f"Line {item.line_no}: OCR confidence {confidence:.2f} "
                f"is below {OCR_CONFIDENCE_THRESHOLD:.2f}; could not verify."
            ),
        )
    return None


def check_match_confidence(check: str, item: LineItem) -> Flag | None:
    """Return a couldnt_verify flag if drug match is missing or below threshold."""
    if item.match is None or item.match.match_score < DRUG_MATCH_THRESHOLD:
        score = item.match.match_score if item.match is not None else None
        return Flag(
            check=check,
            severity="couldnt_verify",
            line_no=item.line_no,
            amount=None,
            evidence=build_evidence(
                bill_line_text=item.raw_text,
                rule=check,
                values_compared={
                    "match_score": score,
                    "threshold": DRUG_MATCH_THRESHOLD,
                },
                formula="match is None or match_score < DRUG_MATCH_THRESHOLD",
            ),
            message=(
                f"Line {item.line_no}: drug match confidence is insufficient "
                f"(< {DRUG_MATCH_THRESHOLD:.2f}); could not verify."
            ),
        )
    return None
