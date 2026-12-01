"""Command-line bill checker: python -m pipeline.cli check <bill.json> --db <path>."""

import argparse
import json
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from pipeline.matching.matcher import (
    DrugIndex,
    find_cheapest_generic,
    resolve_unit_mrp,
)
from pipeline.rules.engine import run_all_checks, total_possible_overcharge
from pipeline.rules.models import (
    BillContext,
    CeilingPrice,
    Flag,
    GenericOption,
    LineItem,
)


def _to_db_url(db_arg: str) -> str:
    if "://" in db_arg:
        return db_arg
    return f"sqlite:///{Path(db_arg).resolve()}"


def _to_decimal(val: Any) -> Decimal | None:
    if val is None:
        return None
    return Decimal(str(val))


def _to_date(val: Any) -> date | None:
    if val is None:
        return None
    return date.fromisoformat(str(val))


def check_bill_data(
    bill_data: dict[str, Any],
    session: Session,
    index: DrugIndex | None = None,
) -> tuple[list[LineItem], list[Flag], Decimal]:
    """Match bill items, run the rules engine, and return items, flags, and total overcharge."""
    drug_index = index if index is not None else DrugIndex.from_session(session)
    raw_items = bill_data.get("items", [])

    line_items: list[LineItem] = []
    generic_lookup: dict[tuple[str, str], GenericOption] = {}
    ceiling_lookup: dict[str, CeilingPrice] = {}
    unit_interpretations: dict[int, str] = {}
    extra_unverified: list[Flag] = []

    for idx, raw in enumerate(raw_items, start=1):
        name = str(raw["name"])
        qty = Decimal(str(raw["qty"]))
        unit_price = Decimal(str(raw["unit_price"]))
        amount = Decimal(str(raw["amount"]))
        explicit_mrp = _to_decimal(raw.get("mrp"))
        batch = raw.get("batch")
        item_date = _to_date(raw.get("date"))
        ocr_conf = float(raw.get("ocr_confidence", 1.0))

        match_res = drug_index.match(name)
        drug_match = match_res.drug_match if match_res is not None else None

        resolved_mrp = explicit_mrp
        if match_res is not None:
            unit_res = resolve_unit_mrp(match_res.drug, unit_price)
            unit_interpretations[idx] = unit_res.interpretation
            if explicit_mrp is None:
                resolved_mrp = unit_res.reference_mrp
            if unit_res.interpretation == "unclear":
                extra_unverified.append(
                    Flag(
                        check="above_mrp",
                        severity="couldnt_verify",
                        line_no=idx,
                        amount=None,
                        evidence={
                            "bill_line_text": name,
                            "rule": "unit_normalisation",
                            "values_compared": {
                                "billed_unit_price": str(unit_price),
                                "pack_mrp": str(match_res.drug.mrp),
                                "mrp_per_unit": str(match_res.drug.mrp_per_unit),
                            },
                            "formula": "0.5x <= billed_unit_price <= 2x",
                            "unit_interpretation": "unclear",
                        },
                        message=(
                            f"Line {idx}: billed unit price {unit_price} does not clearly "
                            "match pack MRP or per-unit MRP; could not verify."
                        ),
                    )
                )

            if drug_match is not None and drug_match.composition:
                gen = find_cheapest_generic(drug_match.composition, session)
                if gen is not None:
                    generic_lookup[(drug_match.composition, drug_match.strength)] = gen
        elif explicit_mrp is None:
            extra_unverified.append(
                Flag(
                    check="drug_matching",
                    severity="couldnt_verify",
                    line_no=idx,
                    amount=None,
                    evidence={
                        "bill_line_text": name,
                        "rule": "drug_matching",
                        "values_compared": {"name": name},
                        "formula": "match_score >= 0.85",
                    },
                    message=f"Line {idx}: could not match '{name}' to reference dataset.",
                )
            )

        line_items.append(
            LineItem(
                line_no=idx,
                raw_text=raw.get("raw_text", f"{name} x{qty} @ {unit_price} = {amount}"),
                name=name,
                qty=qty,
                unit_price=unit_price,
                amount=amount,
                mrp=resolved_mrp,
                batch=batch,
                item_date=item_date,
                ocr_confidence=ocr_conf,
                match=drug_match,
            )
        )

    context = BillContext(
        bill_total=_to_decimal(bill_data.get("bill_total")),
        gst_rate=Decimal(str(bill_data.get("gst_rate", "0"))),
        items=line_items,
        tax_total=_to_decimal(bill_data.get("tax_total")),
        discount_total=_to_decimal(bill_data.get("discount_total")),
    )

    engine_flags = run_all_checks(context, ceiling_lookup, generic_lookup)

    enriched_flags: list[Flag] = []
    for flag in engine_flags:
        if (
            flag.check == "above_mrp"
            and flag.line_no in unit_interpretations
            and "unit_interpretation" not in flag.evidence
        ):
            new_ev = dict(flag.evidence)
            new_ev["unit_interpretation"] = unit_interpretations[flag.line_no]
            enriched_flags.append(replace(flag, evidence=new_ev))
        else:
            enriched_flags.append(flag)

    all_flags = [*enriched_flags, *extra_unverified]
    deduped_flags: list[Flag] = []
    seen_unverified: set[int | None] = set()
    for flag in all_flags:
        if flag.severity == "couldnt_verify":
            if flag.line_no in seen_unverified:
                continue
            seen_unverified.add(flag.line_no)
        deduped_flags.append(flag)

    total = total_possible_overcharge(deduped_flags)
    return line_items, deduped_flags, total


def format_report(
    bill_path: Path,
    items: list[LineItem],
    flags: list[Flag],
    total: Decimal,
) -> str:
    """Format a human-readable audit report for a checked bill."""
    lines: list[str] = [f"=== BillGuard Audit Report: {bill_path.name} ==="]
    flags_by_line: dict[int | None, list[Flag]] = {}
    for flag in flags:
        flags_by_line.setdefault(flag.line_no, []).append(flag)

    for item in items:
        match_info = (
            f"matched={item.match.drug_id} score={item.match.match_score}"
            if item.match
            else "unmatched"
        )
        lines.append(
            f"\nLine {item.line_no}: {item.name} | qty={item.qty} "
            f"unit_price={item.unit_price} amount={item.amount} ({match_info})"
        )
        line_flags = flags_by_line.get(item.line_no, [])
        if not line_flags:
            lines.append("  [OK] No flags")
        for flag in line_flags:
            amt_str = f" | overcharge=Rs.{flag.amount}" if flag.amount is not None else ""
            lines.append(f"  [{flag.severity.upper()}] {flag.check}{amt_str}: {flag.message}")
            lines.append(f"    evidence: {json.dumps(flag.evidence)}")

    bill_flags = flags_by_line.get(None, [])
    if bill_flags:
        lines.append("\nBill-level flags:")
        for flag in bill_flags:
            amt_str = f" | overcharge=Rs.{flag.amount}" if flag.amount is not None else ""
            lines.append(f"  [{flag.severity.upper()}] {flag.check}{amt_str}: {flag.message}")
            lines.append(f"    evidence: {json.dumps(flag.evidence)}")

    lines.append(f"\nTotal possible overcharge: Rs. {total:.2f}")
    return "\n".join(lines)


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="BillGuard CLI bill checker.")
    sub = parser.add_subparsers(dest="command", required=True)

    check_p = sub.add_parser("check", help="Check a JSON bill against reference data.")
    check_p.add_argument("bill_file", type=Path, help="Path to bill JSON file")
    check_p.add_argument("--db", required=True, help="SQLite file path or SQLAlchemy DB URL")

    args = parser.parse_args()
    if args.command == "check":
        bill_data = json.loads(args.bill_file.read_text(encoding="utf-8"))
        engine = create_engine(_to_db_url(args.db))
        session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
        with session_factory() as session:
            items, flags, total = check_bill_data(bill_data, session)
        engine.dispose()
        print(format_report(args.bill_file, items, flags, total))


if __name__ == "__main__":
    main()
