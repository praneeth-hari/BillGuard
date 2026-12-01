"""Duplicate billing check: same drug/name, item_date, and batch (with 1-char OCR tolerance)."""

from pipeline.rules._helpers import build_evidence
from pipeline.rules.models import BillContext, Flag, LineItem


def _normalise_text(value: str) -> str:
    return " ".join(value.strip().lower().split())


def _item_key(item: LineItem) -> str:
    if item.match is not None and item.match.drug_id:
        return f"drug:{item.match.drug_id}"
    return f"name:{_normalise_text(item.name)}"


def _levenshtein_le_1(a: str, b: str) -> bool:
    """Return True if Levenshtein edit distance between a and b is <= 1."""
    if a == b:
        return True
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la == lb:
        return sum(ca != cb for ca, cb in zip(a, b, strict=True)) <= 1
    # Ensure a is the shorter string
    if la > lb:
        a, b = b, a
        la, lb = lb, la
    i = j = diffs = 0
    while i < la and j < lb:
        if a[i] != b[j]:
            diffs += 1
            if diffs > 1:
                return False
            j += 1
        else:
            i += 1
            j += 1
    return True


def _batches_match(b1: str, b2: str) -> bool:
    if b1 == b2:
        return True
    if len(b1) >= 5 and len(b2) >= 5:
        return _levenshtein_le_1(b1, b2)
    return False


def check_duplicate(context: BillContext) -> list[Flag]:
    """Flag duplicate line items sharing drug/name, item_date, and matching batch."""
    flags: list[Flag] = []
    seen: list[tuple[str, str, LineItem]] = []

    for item in context.items:
        if item.item_date is None or item.batch is None:
            continue

        item_id = _item_key(item)
        norm_batch = _normalise_text(item.batch)
        if not item_id.split(":", 1)[1] or not norm_batch:
            continue

        matched_first: LineItem | None = None
        for seen_id, seen_batch, first in seen:
            if (
                seen_id == item_id
                and first.item_date == item.item_date
                and _batches_match(seen_batch, norm_batch)
            ):
                matched_first = first
                break

        if matched_first is not None:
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
                            "item_key": item_id,
                            "item_date": item.item_date.isoformat(),
                            "batch": norm_batch,
                            "first_batch": _normalise_text(matched_first.batch or ""),
                            "first_line_no": matched_first.line_no,
                            "duplicate_line_no": item.line_no,
                        },
                        formula="same(drug_or_name, item_date) and (batch1 == batch2 or lev<=1)",
                    ),
                    message=(
                        f"Line {item.line_no}: possible duplicate of line {matched_first.line_no} "
                        f"({item.name}, batch {item.batch}, date {item.item_date})."
                    ),
                )
            )
        else:
            seen.append((item_id, norm_batch, item))

    return flags
