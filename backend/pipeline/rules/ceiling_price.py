"""NPPA ceiling price check for scheduled formulations."""

from datetime import date
from decimal import Decimal

from pipeline.rules._helpers import (
    build_evidence,
    check_match_confidence,
    check_ocr_confidence,
    round_money,
)
from pipeline.rules.constants import MAX_REFERENCE_AGE_DAYS
from pipeline.rules.models import BillContext, CeilingPrice, Flag


def check_ceiling_price(
    context: BillContext,
    ceiling_lookup: dict[str, CeilingPrice],
) -> list[Flag]:
    """Flag line items whose unit price exceeds NPPA ceiling_price * (1 + gst_rate)."""
    flags: list[Flag] = []
    ref_date = context.as_of or date.today()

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

        age_days = (ref_date - ceiling.effective_date).days
        if age_days > MAX_REFERENCE_AGE_DAYS:
            flags.append(
                Flag(
                    check="ceiling_price",
                    severity="review",
                    line_no=item.line_no,
                    amount=None,
                    evidence=build_evidence(
                        bill_line_text=item.raw_text,
                        rule="ceiling_price",
                        values_compared={
                            "effective_date": ceiling.effective_date.isoformat(),
                            "as_of": ref_date.isoformat(),
                            "age_days": age_days,
                            "max_age_days": MAX_REFERENCE_AGE_DAYS,
                        },
                        formula="(as_of - effective_date).days > MAX_REFERENCE_AGE_DAYS",
                        order_no=ceiling.order_no,
                        effective_date=ceiling.effective_date.isoformat(),
                        source_version=ceiling.source_version,
                    ),
                    message=(
                        f"Reference price list may be outdated "
                        f"(effective {ceiling.effective_date.isoformat()}); please verify."
                    ),
                )
            )
            continue

        allowed = ceiling.ceiling_price * (Decimal(1) + context.gst_rate)
        if item.unit_price > allowed:
            overcharge = round_money((item.unit_price - allowed) * item.qty)
            rounded_allowed = round_money(allowed)
            rounded_ceiling = round_money(ceiling.ceiling_price)
            rounded_unit_price = round_money(item.unit_price)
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
                            "unit_price": str(rounded_unit_price),
                            "ceiling_price": str(rounded_ceiling),
                            "gst_rate": str(context.gst_rate),
                            "allowed_unit_price": str(rounded_allowed),
                            "qty": str(item.qty),
                        },
                        formula="(unit_price - (ceiling_price * (1 + gst_rate))) * qty",
                        source="NPPA ceiling prices (DPCO 2013)",
                        order_no=ceiling.order_no,
                        effective_date=ceiling.effective_date.isoformat(),
                        source_version=ceiling.source_version,
                    ),
                    message=(
                        f"Line {item.line_no}: unit price {rounded_unit_price} exceeds NPPA "
                        f"allowed price {rounded_allowed} (order {ceiling.order_no})."
                    ),
                )
            )

    return flags
