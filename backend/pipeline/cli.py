"""Command-line bill checker: python -m pipeline.cli check <bill.json> --db <path>."""

import argparse
import json
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.models import Drug
from pipeline.extraction.ensemble import add_second_reading
from pipeline.extraction.extractor import ExtractedLine, ExtractionResult, extract_bill_from_ocr
from pipeline.llm_guard.guard import LlmClient, parse_unparsed_row_with_llm
from pipeline.matching.matcher import (
    DrugIndex,
    IndexedDrug,
    find_ceiling_price,
    find_cheapest_generic,
    select_variant_and_unit,
    split_pack_marker,
)
from pipeline.ocr.engine import OcrRow, PreprocessMode, run_ocr
from pipeline.rules.constants import OCR_CONFIDENCE_THRESHOLD
from pipeline.rules.engine import run_all_checks, total_possible_overcharge
from pipeline.rules.expiry import parse_expiry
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


def _unclear_pack_flag(
    line_no: int,
    name: str,
    qty: Decimal,
    unit_price: Decimal,
    variants: tuple[IndexedDrug, ...],
    *,
    readable: bool,
    source_version: str | None,
) -> Flag:
    """Result for a line whose pack size is unknown.

    A price more than twice the MRP of every listed pack needs no pack size to look wrong, so it
    is shown for review. Anything else is "couldn't verify". Neither carries a money amount.
    """
    mrps = [v.mrp for v in variants]
    highest = max((m for m in mrps if m is not None), default=None)
    if readable and highest is not None and None not in mrps and unit_price > 2 * highest:
        return Flag(
            check="above_mrp",
            severity="review",
            line_no=line_no,
            amount=None,
            evidence={
                "bill_line_text": name,
                "rule": "above_mrp",
                "values_compared": {
                    "unit_price": f"{unit_price:.2f}",
                    "mrp": f"{highest:.2f}",
                    "qty": str(qty),
                },
                "formula": "unit_price > 2 * highest listed pack MRP",
                "mrp_source": "dataset",
                "source": "Indian Medicine Dataset",
                "source_version": source_version,
            },
            message=(
                f"Line {line_no}: unit price {unit_price:.2f} is more than twice the highest "
                f"database pack MRP {highest:.2f}; check the MRP on the pack."
            ),
        )

    sizes = sorted({v.units_per_pack for v in variants if v.units_per_pack})
    return Flag(
        check="above_mrp",
        severity="couldnt_verify",
        line_no=line_no,
        amount=None,
        evidence={
            "bill_line_text": name,
            "rule": "unit_normalisation",
            "values_compared": {
                "billed_unit_price": str(unit_price),
                "pack_mrp": str(highest),
                "pack_sizes": ", ".join(str(n) for n in sizes),
            },
            "formula": "pack size from the bill, else 0.5x <= billed_unit_price <= 2x",
            "unit_interpretation": "unclear",
        },
        message=f"Line {line_no}: pack size unclear; could not verify the price.",
    )


def match_bill_data(
    bill_data: dict[str, Any],
    session: Session,
    index: DrugIndex | None = None,
) -> tuple[
    BillContext,
    dict[str, CeilingPrice],
    dict[tuple[str, str], GenericOption],
    dict[int, str],
    dict[int, dict[str, Any]],
    dict[int, str],
    list[Flag],
]:
    """Match bill items against reference datasets and build BillContext."""
    if index is None:
        item_names = [
            split_pack_marker(str(it.get("name", "")))[0]
            for it in bill_data.get("items", [])
            if it.get("name")
        ]
        drug_index = (
            DrugIndex.from_session_for_names(session, item_names)
            if item_names
            else DrugIndex([])
        )
    else:
        drug_index = index
    raw_items = bill_data.get("items", [])

    line_items: list[LineItem] = []
    generic_lookup: dict[tuple[str, str], GenericOption] = {}
    ceiling_lookup: dict[str, CeilingPrice] = {}
    unit_interpretations: dict[int, str] = {}
    ceiling_conversions: dict[int, dict[str, Any]] = {}
    recovered_fields: dict[int, str] = {}
    extra_unverified: list[Flag] = []
    bill_as_of = _to_date(bill_data.get("bill_date") or bill_data.get("as_of"))
    if bill_as_of is None and raw_items:
        bill_as_of = _to_date(raw_items[0].get("date"))

    drug_source_version = (
        session.scalars(select(Drug.source_version).limit(1)).first()
        if session is not None
        else None
    )

    for idx, raw in enumerate(raw_items, start=1):
        name = str(raw["name"])
        qty = Decimal(str(raw["qty"]))
        unit_price = Decimal(str(raw["unit_price"]))
        amount = Decimal(str(raw["amount"]))
        explicit_mrp = _to_decimal(raw.get("mrp"))
        batch = raw.get("batch")
        item_date = _to_date(raw.get("date")) or bill_as_of
        ocr_conf = float(raw.get("ocr_confidence", 1.0))
        if raw.get("recovered_field"):
            recovered_fields[idx] = str(raw["recovered_field"])

        match_name, name_pack_units = split_pack_marker(name)
        pack_units = raw.get("pack_units") or name_pack_units
        match_res = drug_index.match(match_name)
        drug_match = match_res.drug_match if match_res is not None else None

        resolved_mrp = explicit_mrp
        mrp_source = "bill"
        matched_drug = match_res.drug if match_res is not None else None
        if match_res is not None:
            matched_drug, unit_res = select_variant_and_unit(match_res, unit_price, pack_units)
            unit_interpretations[idx] = unit_res.interpretation
            if explicit_mrp is None and unit_res.reference_mrp is not None:
                resolved_mrp = unit_res.reference_mrp
                mrp_source = "dataset"
            if unit_res.interpretation == "unclear" and explicit_mrp is None:
                number_conf = raw.get("number_confidence")
                confidence = min(ocr_conf, float(number_conf)) if number_conf is not None else ocr_conf
                extra_unverified.append(
                    _unclear_pack_flag(
                        idx,
                        name,
                        qty,
                        unit_price,
                        match_res.variants or (matched_drug,),
                        readable=confidence >= OCR_CONFIDENCE_THRESHOLD,
                        source_version=drug_source_version,
                    )
                )

            if drug_match is not None and matched_drug.composition:
                if unit_res.interpretation != "unclear" and matched_drug.unit_type:
                    gen = find_cheapest_generic(
                        matched_drug.composition,
                        session,
                        strength=matched_drug.strength,
                        form=matched_drug.form,
                        unit_type=matched_drug.unit_type,
                    )
                    if gen is not None:
                        if unit_res.interpretation == "per_pack" and matched_drug.units_per_pack:
                            gen = replace(
                                gen,
                                unit_price=(
                                    gen.unit_price * Decimal(matched_drug.units_per_pack)
                                ).quantize(Decimal("0.01")),
                            )
                        generic_lookup[
                            (matched_drug.composition, matched_drug.strength or "")
                        ] = gen

                ceiling = find_ceiling_price(matched_drug, session, as_of=bill_as_of)
                if ceiling is not None and unit_res.interpretation != "unclear":
                    per_unit_price = ceiling.ceiling_price
                    if unit_res.interpretation == "per_pack" and matched_drug.units_per_pack:
                        converted = per_unit_price * Decimal(matched_drug.units_per_pack)
                        ceiling_lookup[drug_match.drug_id] = replace(
                            ceiling, ceiling_price=converted
                        )
                        ceiling_conversions[idx] = {
                            "unit_interpretation": "per_pack",
                            "units_per_pack": matched_drug.units_per_pack,
                            "per_unit_ceiling_price": f"{per_unit_price:.2f}",
                            "converted_ceiling_price": f"{converted:.2f}",
                        }
                    elif unit_res.interpretation == "per_unit":
                        ceiling_lookup[drug_match.drug_id] = ceiling
                        ceiling_conversions[idx] = {
                            "unit_interpretation": "per_unit",
                            "per_unit_ceiling_price": f"{per_unit_price:.2f}",
                        }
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
                mrp_source=mrp_source,
                mrp_source_version=drug_source_version if mrp_source == "dataset" else None,
                batch=batch,
                expiry=parse_expiry(raw.get("expiry")),
                item_date=item_date,
                ocr_confidence=ocr_conf,
                number_confidence=(
                    float(raw["number_confidence"])
                    if raw.get("number_confidence") is not None
                    else None
                ),
                match=drug_match,
            )
        )

    context = BillContext(
        bill_total=_to_decimal(bill_data.get("bill_total")),
        gst_rate=Decimal(str(bill_data.get("gst_rate", "0"))),
        items=line_items,
        tax_total=_to_decimal(bill_data.get("tax_total")),
        discount_total=_to_decimal(bill_data.get("discount_total")),
        as_of=bill_as_of,
        has_unparsed_rows=bool(bill_data.get("has_unparsed_rows", False)),
        subtotal=_to_decimal(bill_data.get("subtotal")),
    )
    return (
        context,
        ceiling_lookup,
        generic_lookup,
        unit_interpretations,
        ceiling_conversions,
        recovered_fields,
        extra_unverified,
    )


def run_rules_on_matched(
    context: BillContext,
    ceiling_lookup: dict[str, CeilingPrice],
    generic_lookup: dict[tuple[str, str], GenericOption],
    unit_interpretations: dict[int, str],
    ceiling_conversions: dict[int, dict[str, Any]],
    recovered_fields: dict[int, str],
    extra_unverified: list[Flag],
) -> tuple[list[LineItem], list[Flag], Decimal]:
    """Run deterministic rules engine on matched bill context and enrich evidence."""
    engine_flags = run_all_checks(context, ceiling_lookup, generic_lookup)

    enriched_flags: list[Flag] = []
    for flag in engine_flags:
        new_ev = dict(flag.evidence)
        changed = False
        if (
            flag.check == "above_mrp"
            and flag.line_no in unit_interpretations
            and "unit_interpretation" not in new_ev
        ):
            new_ev["unit_interpretation"] = unit_interpretations[flag.line_no]
            changed = True
        if flag.check == "ceiling_price" and flag.line_no in ceiling_conversions:
            new_ev.update(ceiling_conversions[flag.line_no])
            changed = True
        if flag.line_no in recovered_fields:
            new_ev["recovered_field"] = recovered_fields[flag.line_no]
            changed = True
        enriched_flags.append(replace(flag, evidence=new_ev) if changed else flag)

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
    return context.items, deduped_flags, total


def check_bill_data(
    bill_data: dict[str, Any],
    session: Session,
    index: DrugIndex | None = None,
) -> tuple[list[LineItem], list[Flag], Decimal]:
    """Match bill items, run the rules engine, and return items, flags, and total overcharge."""
    (
        context,
        ceiling_lookup,
        generic_lookup,
        unit_interpretations,
        ceiling_conversions,
        recovered_fields,
        extra_unverified,
    ) = match_bill_data(bill_data, session, index=index)
    return run_rules_on_matched(
        context,
        ceiling_lookup,
        generic_lookup,
        unit_interpretations,
        ceiling_conversions,
        recovered_fields,
        extra_unverified,
    )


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


def extraction_to_bill_dict(extraction: ExtractionResult) -> dict[str, Any]:
    """Convert an ExtractionResult into the bill_data dict expected by check_bill_data."""
    bill_date_str = (
        extraction.footer.bill_date.isoformat() if extraction.footer.bill_date else None
    )
    items = [
        {
            "name": item.name,
            "raw_text": item.raw_text,
            "qty": str(item.qty),
            "unit_price": str(item.unit_price),
            "amount": str(item.amount),
            "batch": item.batch,
            "expiry": item.expiry,
            "date": bill_date_str,
            "ocr_confidence": (
                min(item.ocr_confidence, 0.75)
                if item.source != "llm" and abs(item.amount - (item.qty * item.unit_price)) > Decimal(1)
                else item.ocr_confidence
            ),
            "number_confidence": item.number_confidence,
            "recovered_field": item.recovered_field,
            "mrp": str(item.mrp) if item.mrp is not None else None,
            "pack_units": item.pack_units,
        }
        for item in extraction.items
    ]
    return {
        "bill_date": bill_date_str,
        "subtotal": str(extraction.footer.subtotal)
        if extraction.footer.subtotal is not None
        else None,
        "bill_total": str(extraction.footer.bill_total)
        if extraction.footer.bill_total is not None
        else None,
        "tax_total": str(extraction.footer.tax_total)
        if extraction.footer.tax_total is not None
        else None,
        "discount_total": str(extraction.footer.discount_total)
        if extraction.footer.discount_total is not None
        else None,
        "gst_rate": str(extraction.footer.gst_rate)
        if extraction.footer.gst_rate is not None
        else "0.05",
        "has_unparsed_rows": bool(extraction.unparsed_lines),
        "items": items,
    }


def check_bill_image(
    image_path: Path,
    session: Session,
    index: DrugIndex | None = None,
    use_llm_fallback: bool = False,
    llm_client: LlmClient | None = None,
    preprocess: bool = True,
    preprocess_mode: PreprocessMode | None = None,
) -> tuple[ExtractionResult, list[LineItem], list[Flag], Decimal]:
    """Run OCR -> extraction -> (optional LLM fallback) -> matching -> rules."""
    ocr_rows = run_ocr(image_path, preprocess=preprocess, preprocess_mode=preprocess_mode)
    extraction = add_second_reading(image_path, extract_bill_from_ocr(ocr_rows))

    if use_llm_fallback and extraction.unparsed_lines:
        recovered_items: list[ExtractedLine] = list(extraction.items)
        remaining_unparsed: list[OcrRow] = []
        next_line_no = len(recovered_items) + 1
        for row in extraction.unparsed_lines:
            parsed = parse_unparsed_row_with_llm(
                row.text,
                ocr_confidence=row.confidence,
                line_no=next_line_no,
                client=llm_client,
            )
            if parsed is not None:
                recovered_items.append(parsed)
                next_line_no += 1
            else:
                remaining_unparsed.append(row)
        extraction = ExtractionResult(
            items=recovered_items,
            unparsed_lines=remaining_unparsed,
            footer=extraction.footer,
        )

    bill_data = extraction_to_bill_dict(extraction)
    items, flags, total = check_bill_data(bill_data, session, index=index)
    return extraction, items, flags, total


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="BillGuard CLI bill checker.")
    sub = parser.add_subparsers(dest="command", required=True)

    check_p = sub.add_parser("check", help="Check a JSON bill against reference data.")
    check_p.add_argument("bill_file", type=Path, help="Path to bill JSON file")
    check_p.add_argument("--db", required=True, help="SQLite file path or SQLAlchemy DB URL")

    img_p = sub.add_parser("check-image", help="Run OCR + extraction + rules on a bill image.")
    img_p.add_argument("image_file", type=Path, help="Path to bill PNG/JPG/PDF")
    img_p.add_argument("--db", required=True, help="SQLite file path or SQLAlchemy DB URL")
    img_p.add_argument(
        "--llm-fallback",
        action="store_true",
        help="Use Ollama LLM fallback for unparsed table rows",
    )

    args = parser.parse_args()
    if args.command == "check":
        bill_data = json.loads(args.bill_file.read_text(encoding="utf-8"))
        engine = create_engine(_to_db_url(args.db))
        session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
        with session_factory() as session:
            items, flags, total = check_bill_data(bill_data, session)
        engine.dispose()
        print(format_report(args.bill_file, items, flags, total))
    elif args.command == "check-image":
        engine = create_engine(_to_db_url(args.db))
        session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
        with session_factory() as session:
            extraction, items, flags, total = check_bill_image(
                args.image_file,
                session,
                use_llm_fallback=args.llm_fallback,
            )
        engine.dispose()
        print(format_report(args.image_file, items, flags, total))
        if extraction.unparsed_lines:
            print(f"\nUnparsed table rows ({len(extraction.unparsed_lines)}):")
            for row in extraction.unparsed_lines:
                print(f"  - {row.text}")


if __name__ == "__main__":
    main()
