"""Above-MRP check: billed unit price exceeds printed or reference MRP."""

from pipeline.rules._helpers import build_evidence, check_ocr_confidence, round_money
from pipeline.rules.models import BillContext, Flag


def check_above_mrp(context: BillContext) -> list[Flag]:
    """Flag line items where unit_price > mrp."""
    flags: list[Flag] = []

    for item in context.items:
        low_ocr = check_ocr_confidence("above_mrp", item)
        if low_ocr is not None:
            flags.append(low_ocr)
            continue

        if item.mrp is not None and item.unit_price > item.mrp:
            overcharge = round_money((item.unit_price - item.mrp) * item.qty)
            flags.append(
                Flag(
                    check="above_mrp",
                    severity="overcharge",
                    line_no=item.line_no,
                    amount=overcharge,
                    evidence=build_evidence(
                        bill_line_text=item.raw_text,
                        rule="above_mrp",
                        values_compared={
                            "unit_price": str(item.unit_price),
                            "mrp": str(item.mrp),
                            "qty": str(item.qty),
                        },
                        formula="(unit_price - mrp) * qty",
                    ),
                    message=(
                        f"Line {item.line_no}: unit price {item.unit_price} exceeds "
                        f"MRP {item.mrp} (overcharge {overcharge})."
                    ),
                )
            )

    return flags
