"""NPPA ceiling price check for scheduled formulations."""

from decimal import Decimal

from pipeline.rules._helpers import (
    build_evidence,
    check_match_confidence,
    check_ocr_confidence,
    round_money,
)
from pipeline.rules.models import BillContext, CeilingPrice, Flag


def check_ceiling_price(
    context: BillContext,
    ceiling_lookup: dict[str, CeilingPrice],
) -> list[Flag]:
    """Flag line items whose unit price exceeds NPPA ceiling_price * (1 + gst_rate)."""
    flags: list[Flag] = []

    for item in context.items:
        low_ocr = check_ocr_confidence("ceiling_price", item)
        if low_ocr is not None:
            flags.append(low_ocr)
            continue

        low_match = check_match_confidence("ceiling_price", item)
        if low_match is not None:
            flags.append(low_match)
            continue

        assert item.match is not None
        ceiling = ceiling_lookup.get(item.match.drug_id)
        if ceiling is None:
            continue

        allowed = ceiling.ceiling_price * (Decimal(1) + context.gst_rate)
        if item.unit_price > allowed:
            overcharge = round_money((item.unit_price - allowed) * item.qty)
            flags.append(
                Flag(
                    check="ceiling_price",
                    severity="overcharge",
                    line_no=item.line_no,
                    amount=overcharge,
                    evidence=build_evidence(
                        bill_line_text=item.raw_text,
                        rule="ceiling_price",
                        values_compared={
                            "unit_price": str(item.unit_price),
                            "ceiling_price": str(ceiling.ceiling_price),
                            "gst_rate": str(context.gst_rate),
                            "allowed_unit_price": str(allowed),
                            "qty": str(item.qty),
                        },
                        formula="(unit_price - (ceiling_price * (1 + gst_rate))) * qty",
                        order_no=ceiling.order_no,
                        effective_date=ceiling.effective_date.isoformat(),
                        source_version=ceiling.source_version,
                    ),
                    message=(
                        f"Line {item.line_no}: unit price {item.unit_price} exceeds NPPA "
                        f"allowed price {allowed} (order {ceiling.order_no})."
                    ),
                )
            )

    return flags
