"""Generic saving check: cheaper Jan Aushadhi equivalent available."""

from pipeline.rules._helpers import (
    build_evidence,
    check_match_confidence,
    check_ocr_confidence,
    round_money,
)
from pipeline.rules.models import BillContext, Flag, GenericOption


def _normalise_key(composition: str, strength: str) -> tuple[str, str]:
    return (
        " ".join(composition.strip().lower().split()),
        " ".join(strength.strip().lower().split()),
    )


def check_generic_saving(
    context: BillContext,
    generic_lookup: dict[tuple[str, str], GenericOption],
) -> list[Flag]:
    """Flag items where a cheaper Jan Aushadhi generic equivalent exists."""
    flags: list[Flag] = []
    normalised_lookup = {
        _normalise_key(comp, strength): option
        for (comp, strength), option in generic_lookup.items()
    }

    for item in context.items:
        low_ocr = check_ocr_confidence("generic_saving", item)
        if low_ocr is not None:
            flags.append(low_ocr)
            continue

        low_match = check_match_confidence("generic_saving", item)
        if low_match is not None:
            flags.append(low_match)
            continue

        assert item.match is not None
        key = _normalise_key(item.match.composition, item.match.strength)
        option = generic_lookup.get((item.match.composition, item.match.strength))
        if option is None:
            option = normalised_lookup.get(key)
        if option is None:
            continue

        if option.unit_price < item.unit_price:
            possible_saving = round_money((item.unit_price - option.unit_price) * item.qty)
            flags.append(
                Flag(
                    check="generic_saving",
                    severity="info",
                    line_no=item.line_no,
                    amount=None,
                    evidence=build_evidence(
                        bill_line_text=item.raw_text,
                        rule="generic_saving",
                        values_compared={
                            "billed_unit_price": str(item.unit_price),
                            "generic_unit_price": str(option.unit_price),
                            "qty": str(item.qty),
                            "possible_saving": str(possible_saving),
                        },
                        formula="(unit_price - generic_unit_price) * qty",
                        drug_code=option.drug_code,
                        generic_name=option.generic_name,
                        source_version=option.source_version,
                        unit_type=option.unit_type,
                    ),
                    message=(
                        f"Line {item.line_no}: Jan Aushadhi has {option.generic_name} "
                        f"({option.drug_code}) at {option.unit_price}/unit; "
                        f"possible saving {possible_saving}."
                    ),
                )
            )

    return flags
