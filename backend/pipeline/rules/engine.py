"""Rules engine runner and overcharge aggregation."""

from collections import defaultdict
from decimal import Decimal

from pipeline.rules._helpers import round_money
from pipeline.rules.above_mrp import check_above_mrp
from pipeline.rules.arithmetic import check_arithmetic
from pipeline.rules.ceiling_price import check_ceiling_price
from pipeline.rules.duplicate import check_duplicate
from pipeline.rules.expiry import check_expiry
from pipeline.rules.generic_saving import check_generic_saving
from pipeline.rules.models import BillContext, CeilingPrice, Flag, GenericOption

PRICE_OVERCHARGE_CHECKS = frozenset({"above_mrp", "ceiling_price"})


def run_all_checks(
    context: BillContext,
    ceiling_lookup: dict[str, CeilingPrice],
    generic_lookup: dict[tuple[str, str], GenericOption],
) -> list[Flag]:
    """Run all audit checks on a bill and deduplicate couldnt_verify flags per line."""
    raw_flags: list[Flag] = [
        *check_arithmetic(context),
        *check_above_mrp(context),
        *check_ceiling_price(context, ceiling_lookup),
        *check_duplicate(context),
        *check_expiry(context),
        *check_generic_saving(context, generic_lookup),
    ]

    deduped: list[Flag] = []
    seen_unverified_lines: set[int | None] = set()

    for flag in raw_flags:
        if flag.severity == "couldnt_verify":
            if flag.line_no in seen_unverified_lines:
                continue
            seen_unverified_lines.add(flag.line_no)
        deduped.append(flag)

    return deduped


def total_possible_overcharge(flags: list[Flag]) -> Decimal:
    """Sum overcharge amounts without double-counting price checks on the same line."""
    bill_level_total = Decimal(0)
    price_by_line: dict[int, Decimal] = defaultdict(Decimal)
    other_by_line: dict[int, Decimal] = defaultdict(Decimal)

    for flag in flags:
        if flag.severity != "overcharge" or flag.amount is None:
            continue
        if flag.line_no is None:
            bill_level_total += flag.amount
        elif flag.check in PRICE_OVERCHARGE_CHECKS:
            price_by_line[flag.line_no] = max(price_by_line[flag.line_no], flag.amount)
        else:
            other_by_line[flag.line_no] += flag.amount

    total = (
        bill_level_total
        + sum(price_by_line.values(), start=Decimal(0))
        + sum(other_by_line.values(), start=Decimal(0))
    )
    return round_money(total)
