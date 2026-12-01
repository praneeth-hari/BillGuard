"""Duplicate billing check: same normalised name, item_date, and batch."""

from datetime import date

from pipeline.rules._helpers import build_evidence
from pipeline.rules.models import BillContext, Flag, LineItem


def _normalise_text(value: str) -> str:
    return " ".join(value.strip().lower().split())


def check_duplicate(context: BillContext) -> list[Flag]:
    """Flag duplicate line items sharing normalised name, item_date, and batch."""
    flags: list[Flag] = []
    seen: dict[tuple[str, date, str], LineItem] = {}

    for item in context.items:
        if item.item_date is None or item.batch is None:
            continue

        norm_name = _normalise_text(item.name)
        norm_batch = _normalise_text(item.batch)
        if not norm_name or not norm_batch:
            continue

        key = (norm_name, item.item_date, norm_batch)
        if key in seen:
            first = seen[key]
            flags.append(
                Flag(
                    check="duplicate",
                    severity="review",
                    line_no=item.line_no,
                    amount=None,
                    evidence=build_evidence(
                        bill_line_text=item.raw_text,
                        rule="duplicate",
                        values_compared={
                            "normalised_name": norm_name,
                            "item_date": item.item_date.isoformat(),
                            "batch": norm_batch,
                            "first_line_no": first.line_no,
                            "duplicate_line_no": item.line_no,
                        },
                        formula="same(normalised_name, item_date, batch)",
                    ),
                    message=(
                        f"Line {item.line_no}: possible duplicate of line {first.line_no} "
                        f"({item.name}, batch {item.batch}, date {item.item_date})."
                    ),
                )
            )
        else:
            seen[key] = item

    return flags
