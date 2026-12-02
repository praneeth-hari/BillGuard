"""Expiry check: flag medicines whose printed expiry is before, or close to, the bill date.

This is a safety check, not a price check: it never carries a rupee amount.
"""

from datetime import date, timedelta

from pipeline.rules._helpers import build_evidence
from pipeline.rules.constants import OCR_CONFIDENCE_THRESHOLD
from pipeline.rules.models import BillContext, Flag, LineItem

NEAR_EXPIRY_DAYS = 60
# A printed expiry further than this from the bill date is far more likely an OCR slip
# than a real expired or near-expiry pack, so it is ignored instead of flagged.
MAX_PLAUSIBLE_YEARS_BEFORE = 3


def parse_expiry(value: str | None) -> date | None:
    """Parse 'MM/YYYY' or 'MM/YY' into the last day of that month (packs are valid to month end)."""
    if not value:
        return None
    parts = value.strip().split("/")
    if len(parts) != 2 or not all(p.isdigit() for p in parts):
        return None
    month, year = int(parts[0]), int(parts[1])
    if len(parts[1]) == 2:
        year += 2000
    if not (1 <= month <= 12) or not (2000 <= year <= 2100):
        return None
    next_month = date(year + (month == 12), month % 12 + 1, 1)
    return next_month - timedelta(days=1)


def _reference_date(item: LineItem, context: BillContext) -> date | None:
    return item.item_date or context.as_of


def check_expiry(context: BillContext) -> list[Flag]:
    """Flag expired (review) and soon-to-expire (info) packs; skip anything uncertain."""
    flags: list[Flag] = []
    for item in context.items:
        if item.expiry is None or item.ocr_confidence < OCR_CONFIDENCE_THRESHOLD:
            continue
        reference = _reference_date(item, context)
        if reference is None:
            continue

        days_left = (item.expiry - reference).days
        if days_left < -365 * MAX_PLAUSIBLE_YEARS_BEFORE:
            continue
        if days_left >= NEAR_EXPIRY_DAYS:
            continue

        expired = days_left < 0
        values = {
            "expiry": item.expiry.isoformat(),
            "bill_date": reference.isoformat(),
            "days_left": days_left,
            "near_expiry_days": NEAR_EXPIRY_DAYS,
        }
        flags.append(
            Flag(
                check="expiry",
                severity="review" if expired else "info",
                line_no=item.line_no,
                amount=None,
                evidence=build_evidence(
                    bill_line_text=item.raw_text,
                    rule="expiry",
                    values_compared=values,
                    formula=(
                        "expiry_month_end < bill_date"
                        if expired
                        else f"0 <= expiry_month_end - bill_date < {NEAR_EXPIRY_DAYS} days"
                    ),
                ),
                message=(
                    f"Line {item.line_no}: {item.name} shows expiry "
                    f"{item.expiry.strftime('%m/%Y')}, "
                    + (
                        "before the bill date."
                        if expired
                        else f"which is {days_left} days after the bill date."
                    )
                ),
            )
        )
    return flags
