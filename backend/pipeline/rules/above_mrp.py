"""Above-MRP check: billed unit price exceeds printed or reference MRP."""

from pipeline.rules._helpers import (
    bill_source,
    build_evidence,
    check_ocr_confidence,
    round_money,
)
from pipeline.rules.constants import FUZZY_MRP_THRESHOLD
from pipeline.rules.models import BillContext, Flag


def check_above_mrp(context: BillContext) -> list[Flag]:
    """Flag line items where unit_price > mrp (review if fuzzy match < 0.95)."""
    flags: list[Flag] = []

    for item in context.items:
        low_ocr = check_ocr_confidence("above_mrp", item)
        if low_ocr is not None:
            flags.append(low_ocr)
            continue

        if item.mrp is not None and item.unit_price > item.mrp:
            if item.match is not None and item.match.match_score < FUZZY_MRP_THRESHOLD:
                flags.append(
                    Flag(
                        check="above_mrp",
                        severity="review",
                        line_no=item.line_no,
                        amount=None,
                        evidence=build_evidence(
                            bill_line_text=item.raw_text,
                            rule="above_mrp",
                            values_compared={
                                "unit_price": str(round_money(item.unit_price)),
                                "mrp": str(round_money(item.mrp)),
                                "match_score": item.match.match_score,
                                "threshold": FUZZY_MRP_THRESHOLD,
                            },
                            formula="match_score < FUZZY_MRP_THRESHOLD",
                        ),
                        message=(
                            f"Line {item.line_no}: unit price {round_money(item.unit_price)} "
                            f"exceeds matched MRP {round_money(item.mrp)}, but match confidence "
                            f"({item.match.match_score:.2f} < {FUZZY_MRP_THRESHOLD:.2f}); please review."
                        ),
                    )
                )
                continue

            if item.mrp_source == "dataset":
                # The bill prints no MRP. A database MRP may be out of date (prices of
                # non-scheduled drugs can rise every year), so it never supports an accusation.
                flags.append(
                    Flag(
                        check="above_mrp",
                        severity="review",
                        line_no=item.line_no,
                        amount=None,
                        evidence=build_evidence(
                            bill_line_text=item.raw_text,
                            rule="above_mrp",
                            values_compared={
                                "unit_price": str(round_money(item.unit_price)),
                                "mrp": str(round_money(item.mrp)),
                                "qty": str(item.qty),
                            },
                            formula="unit_price > dataset_mrp (bill prints no MRP)",
                            mrp_source="dataset",
                            source="Indian Medicine Dataset",
                            source_version=item.mrp_source_version,
                        ),
                        message=(
                            f"Line {item.line_no}: unit price {round_money(item.unit_price)} is "
                            f"higher than the database MRP {round_money(item.mrp)}. The bill "
                            "prints no MRP and the database price may be out of date; "
                            "check the MRP on the pack."
                        ),
                    )
                )
                continue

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
                        mrp_source="bill",
                        **bill_source(item.item_date or context.as_of),
                    ),
                    message=(
                        f"Line {item.line_no}: unit price {item.unit_price} exceeds "
                        f"MRP {item.mrp} (overcharge {overcharge})."
                    ),
                )
            )

    return flags
