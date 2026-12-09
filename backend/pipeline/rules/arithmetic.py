"""Arithmetic check: line-item multiplication and bill-total summation."""

from dataclasses import replace
from decimal import Decimal

from pipeline.rules._helpers import (
    bill_source,
    build_evidence,
    check_ocr_confidence,
    round_money,
)
from pipeline.rules.constants import ARITHMETIC_TOLERANCE, OCR_CONFIDENCE_THRESHOLD
from pipeline.rules.models import BillContext, Flag


def _extra_digit(read: Decimal, true_if_digit_dropped: Decimal) -> bool:
    """True when `read` is `true_if_digit_dropped` with one extra digit (140.94 and 40.94).

    A scan dropping a digit from a rate is far more likely than a pharmacy printing a rate with
    an extra one, so such a line is not accused.
    """
    longer, shorter = f"{read:.2f}", f"{true_if_digit_dropped:.2f}"
    return len(longer) == len(shorter) + 1 and any(
        longer[:i] + longer[i + 1 :] == shorter for i in range(len(longer))
    )


def check_arithmetic(context: BillContext) -> list[Flag]:
    """Flag line items and bill totals where billed amount exceeds expected by > 1 rupee."""
    flags: list[Flag] = []
    any_low_ocr = False

    for item in context.items:
        arith_conf = (
            item.number_confidence if item.number_confidence is not None else item.ocr_confidence
        )
        item_for_conf = (
            item if arith_conf == item.ocr_confidence else replace(item, ocr_confidence=arith_conf)
        )
        low_ocr = check_ocr_confidence("arithmetic", item_for_conf)
        if low_ocr is not None:
            any_low_ocr = True
            flags.append(low_ocr)
            continue

        expected = item.qty * item.unit_price
        diff = item.amount - expected
        if diff > ARITHMETIC_TOLERANCE:
            # Guard against OCR-truncated unit_price (e.g. 171.20 -> 1.20) when leading digits drop.
            implied_rate = (item.amount / item.qty).quantize(Decimal("0.01")) if item.qty > 0 else Decimal(0)
            ocr_digit_drop = item.unit_price > 0 and (
                (
                    implied_rate > item.unit_price * Decimal(10)
                    and str(implied_rate).endswith(str(item.unit_price.quantize(Decimal("0.01"))))
                )
                or _extra_digit(implied_rate, item.unit_price)
            )
            if ocr_digit_drop or (
                item.mrp is not None
                and item.mrp > 0
                and item.qty > 0
                and item.unit_price < item.mrp * Decimal("0.25")
                and abs((item.amount / item.qty) - item.mrp) <= item.mrp * Decimal("0.30")
            ):
                flags.append(
                    Flag(
                        check="arithmetic",
                        severity="couldnt_verify",
                        line_no=item.line_no,
                        amount=None,
                        evidence=build_evidence(
                            bill_line_text=item.raw_text,
                            rule="arithmetic",
                            values_compared={
                                "qty": str(item.qty),
                                "unit_price": str(item.unit_price),
                                "amount": str(item.amount),
                                "amount_per_qty": str(implied_rate),
                            },
                            formula=(
                                "amount / qty is the unit price with an extra leading digit, "
                                "or unit_price < 0.25 * mrp and amount / qty ~= mrp"
                            ),
                        ),
                        message=(
                            f"Line {item.line_no}: unit price {item.unit_price} looks like a "
                            f"misread of {implied_rate} (amount / qty); could not verify."
                        ),
                    )
                )
                continue

            rounded_diff = round_money(diff)
            flags.append(
                Flag(
                    check="arithmetic",
                    severity="overcharge",
                    line_no=item.line_no,
                    amount=rounded_diff,
                    evidence=build_evidence(
                        bill_line_text=item.raw_text,
                        rule="arithmetic",
                        values_compared={
                            "qty": str(item.qty),
                            "unit_price": str(item.unit_price),
                            "expected_amount": str(expected),
                            "billed_amount": str(item.amount),
                            "difference": str(rounded_diff),
                            "tolerance": str(ARITHMETIC_TOLERANCE),
                        },
                        formula="amount - (qty * unit_price) > 1",
                        **bill_source(item.item_date or context.as_of),
                    ),
                    message=(
                        f"Line {item.line_no}: billed amount {item.amount} exceeds "
                        f"qty * unit_price ({expected}) by {rounded_diff}."
                    ),
                )
            )

    if context.bill_total is not None and (context.items or context.has_unparsed_rows):
        if any_low_ocr or context.has_unparsed_rows:
            reason = (
                "unparsed table rows"
                if context.has_unparsed_rows
                else f"OCR confidence below {OCR_CONFIDENCE_THRESHOLD:.2f}"
            )
            flags.append(
                Flag(
                    check="arithmetic",
                    severity="couldnt_verify",
                    line_no=None,
                    amount=None,
                    evidence=build_evidence(
                        bill_line_text=f"Bill total: {context.bill_total}",
                        rule="arithmetic",
                        values_compared={
                            "bill_total": str(context.bill_total),
                            "ocr_threshold": OCR_CONFIDENCE_THRESHOLD,
                            "has_unparsed_rows": context.has_unparsed_rows,
                        },
                        formula=(
                            "any(line.ocr_confidence < OCR_CONFIDENCE_THRESHOLD) "
                            "or has_unparsed_rows"
                        ),
                    ),
                    message=f"Bill total check skipped due to {reason}.",
                )
            )
            return flags

        lines_sum = sum((item.amount for item in context.items), start=Decimal(0))
        if (
            context.subtotal is not None
            and abs(lines_sum - context.subtotal) > ARITHMETIC_TOLERANCE
        ):
            flags.append(
                Flag(
                    check="arithmetic",
                    severity="couldnt_verify",
                    line_no=None,
                    amount=None,
                    evidence=build_evidence(
                        bill_line_text=f"Subtotal: {context.subtotal}",
                        rule="arithmetic",
                        values_compared={
                            "sum_of_line_amounts": str(lines_sum),
                            "subtotal": str(context.subtotal),
                        },
                        formula="abs(sum(line_amounts) - subtotal) > 1",
                    ),
                    message=(
                        f"Bill total check skipped because extracted lines ({lines_sum}) "
                        f"do not match printed subtotal ({context.subtotal})."
                    ),
                )
            )
            return flags

        tax = context.tax_total or Decimal(0)
        discount = context.discount_total or Decimal(0)
        expected_total = lines_sum + tax - discount
        total_diff = context.bill_total - expected_total

        if total_diff > ARITHMETIC_TOLERANCE:
            tax_missing = context.tax_total is None
            rounded_total_diff = round_money(total_diff)
            flags.append(
                Flag(
                    check="arithmetic",
                    severity="review" if tax_missing else "overcharge",
                    line_no=None,
                    amount=None if tax_missing else rounded_total_diff,
                    evidence=build_evidence(
                        bill_line_text=f"Bill total: {context.bill_total}",
                        rule="arithmetic",
                        values_compared={
                            "bill_total": str(context.bill_total),
                            "sum_of_line_amounts": str(lines_sum),
                            "tax_total": str(tax),
                            "discount_total": str(discount),
                            "expected_total": str(expected_total),
                            "difference": str(rounded_total_diff),
                            "tolerance": str(ARITHMETIC_TOLERANCE),
                        },
                        formula="bill_total - (sum(line_amounts) + tax_total - discount_total) > 1",
                        **bill_source(context.as_of),
                    ),
                    message=(
                        f"Bill total {context.bill_total} exceeds expected total "
                        f"({expected_total}) by {rounded_total_diff}."
                    ),
                )
            )

    return flags
