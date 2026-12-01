"""Arithmetic check: line-item multiplication and bill-total summation."""

from decimal import Decimal

from pipeline.rules._helpers import build_evidence, check_ocr_confidence, round_money
from pipeline.rules.constants import ARITHMETIC_TOLERANCE, OCR_CONFIDENCE_THRESHOLD
from pipeline.rules.models import BillContext, Flag


def check_arithmetic(context: BillContext) -> list[Flag]:
    """Flag line items and bill totals where billed amount exceeds expected by > 1 rupee."""
    flags: list[Flag] = []
    any_low_ocr = False

    for item in context.items:
        low_ocr = check_ocr_confidence("arithmetic", item)
        if low_ocr is not None:
            any_low_ocr = True
            flags.append(low_ocr)
            continue

        expected = item.qty * item.unit_price
        diff = item.amount - expected
        if diff > ARITHMETIC_TOLERANCE:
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
            tax_and_discount_missing = (
                context.tax_total is None and context.discount_total is None
            )
            rounded_total_diff = round_money(total_diff)
            flags.append(
                Flag(
                    check="arithmetic",
                    severity="review" if tax_and_discount_missing else "overcharge",
                    line_no=None,
                    amount=None if tax_and_discount_missing else rounded_total_diff,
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
                    ),
                    message=(
                        f"Bill total {context.bill_total} exceeds expected total "
                        f"({expected_total}) by {rounded_total_diff}."
                    ),
                )
            )

    return flags
