"""Shared plain-language check labels and human-readable flag display builder."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

CHECK_LABELS: dict[str, str] = {
    "arithmetic": "Calculation error",
    "above_mrp": "Charged above MRP",
    "ceiling_price": "Above government ceiling price",
    "duplicate": "Possible duplicate item",
    "generic_saving": "Cheaper generic available",
}

VALUES_COMPARED_LABELS: dict[str, str] = {
    "mrp": "MRP",
    "qty": "Qty",
    "unit_price": "Unit price",
    "ceiling_price": "Ceiling price",
    "gst_rate": "GST rate",
    "allowed_unit_price": "Allowed unit price",
    "expected_amount": "Expected amount",
    "billed_amount": "Billed amount",
    "difference": "Difference",
    "tolerance": "Tolerance",
    "bill_total": "Bill total",
    "sum_of_line_amounts": "Sum of line amounts",
    "tax_total": "Tax total",
    "discount_total": "Discount total",
    "expected_total": "Expected total",
    "subtotal": "Subtotal",
    "billed_unit_price": "Billed unit price",
    "generic_unit_price": "Generic unit price",
    "possible_saving": "Possible saving",
    "ocr_confidence": "OCR confidence",
    "ocr_threshold": "OCR threshold",
    "match_score": "Match score",
    "threshold": "Match threshold",
    "effective_date": "Effective date",
    "as_of": "Bill date",
    "age_days": "Age (days)",
    "max_age_days": "Max age (days)",
    "first_line_no": "First line no.",
    "duplicate_line_no": "Duplicate line no.",
    "item_date": "Item date",
    "batch": "Batch",
    "first_batch": "First batch",
    "item_key": "Item key",
    "has_unparsed_rows": "Has unparsed rows",
}

_MONEY_COMPARE_KEYS: frozenset[str] = frozenset(
    {
        "unit_price",
        "mrp",
        "ceiling_price",
        "allowed_unit_price",
        "expected_amount",
        "billed_amount",
        "difference",
        "tolerance",
        "bill_total",
        "sum_of_line_amounts",
        "tax_total",
        "discount_total",
        "expected_total",
        "subtotal",
        "billed_unit_price",
        "generic_unit_price",
        "possible_saving",
    }
)


def format_compared_label(key: str) -> str:
    """Return proper-case human label (with acronyms in capitals) for values_compared keys."""
    return VALUES_COMPARED_LABELS.get(key, key.replace("_", " ").capitalize())


def format_compared_entries(values_compared: dict[str, Any]) -> list[dict[str, str]]:
    """Convert raw values_compared dict into ordered {label, value} entries."""
    entries: list[dict[str, str]] = []
    for key, val in values_compared.items():
        label = format_compared_label(key)
        if val is None:
            formatted = "—"
        elif key in _MONEY_COMPARE_KEYS:
            formatted = _fmt_rs(val) or str(val)
        else:
            formatted = str(val)
        entries.append({"key": key, "label": label, "value": formatted})
    return entries


def get_check_label(check: str) -> str:
    """Return the plain-language label for a rule check code."""
    return CHECK_LABELS.get(check, check.replace("_", " ").capitalize())


def _fmt_rs(value: Any) -> str | None:
    if value is None or value == "":
        return None
    try:
        dec = Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return f"₹{value}"
    return f"₹{dec}"


def _fmt_qty(value: Any) -> str:
    if value is None or value == "":
        return "1"
    try:
        dec = Decimal(str(value))
        if dec == dec.to_integral_value():
            return str(int(dec))
        return format(dec.normalize(), "f")
    except (InvalidOperation, ValueError):
        return str(value)


def _fmt_date(value: Any) -> str | None:
    if not value:
        return None
    try:
        parsed = date.fromisoformat(str(value))
        return f"{parsed.day} {parsed.strftime('%b %Y')}"
    except ValueError:
        return str(value)


def _format_source_reference(evidence: dict[str, Any], default: str) -> str:
    source_version = evidence.get("source_version")
    if not source_version:
        return default
    sv = str(source_version)
    if sv.startswith("imd"):
        return f"Indian medicine dataset ({sv})"
    if sv.startswith(("pmbjp", "jan")):
        return f"Jan Aushadhi (PMBJP) generic list ({sv})"
    if sv.startswith("nppa"):
        return _format_nppa_reference(evidence)
    return f"{default} ({sv})"


def _format_nppa_reference(evidence: dict[str, Any]) -> str:
    order_no = evidence.get("order_no")
    eff_date = _fmt_date(evidence.get("effective_date"))
    source_version = evidence.get("source_version")

    parts = ["NPPA ceiling price list"]
    if order_no:
        parts.append(f"order {order_no}")
    if eff_date:
        parts.append(f"effective {eff_date}")
    elif source_version:
        parts.append(f"({source_version})")
    return ", ".join(parts)


def is_stale_reference(evidence: dict[str, Any]) -> bool:
    """Return True when evidence records age_days > max_age_days."""
    vc = evidence.get("values_compared") or {}
    age_days = vc.get("age_days")
    max_age_days = vc.get("max_age_days")
    if isinstance(age_days, (int, float)) and isinstance(max_age_days, (int, float)):
        return age_days > max_age_days
    return False


def build_flag_display(
    *,
    check: str,
    severity: str,
    amount: Decimal | str | None,
    evidence: dict[str, Any] | None,
    message: str = "",
) -> dict[str, Any]:
    """Build consistent human-readable display fields for a stored or evaluated flag."""
    ev = evidence or {}
    vc: dict[str, Any] = ev.get("values_compared") if isinstance(ev.get("values_compared"), dict) else {}
    title = get_check_label(check)
    stale = is_stale_reference(ev)
    compared_entries = format_compared_entries(vc)

    amount_text = (
        "Not counted"
        if severity in ("review", "couldnt_verify") or amount is None
        else (_fmt_rs(amount) or "Not counted")
    )

    if severity == "couldnt_verify":
        summary = _build_couldnt_verify_summary(check, vc, message)
        reference = _default_reference_for_check(check, ev)
        calculation = "Not calculated (could not verify)"
        return {
            "title": title,
            "summary": summary,
            "reference": reference,
            "calculation": calculation,
            "amount_text": "Not counted",
            "stale": stale,
            "values_compared": compared_entries,
        }

    if check == "above_mrp":
        unit_price = _fmt_rs(vc.get("unit_price"))
        mrp = _fmt_rs(vc.get("mrp"))
        qty = _fmt_qty(vc.get("qty"))
        reference = _format_source_reference(ev, "MRP printed on bill")
        if severity == "review":
            summary = (
                f"Unit price {unit_price} is higher than matched MRP {mrp}, "
                "but medicine match confidence is below 95%."
                if unit_price and mrp
                else message
            )
            calculation = "Not counted (needs manual review)"
        else:
            summary = (
                f"Unit price {unit_price} is higher than MRP {mrp}."
                if unit_price and mrp
                else message
            )
            calculation = (
                f"({unit_price} \u2212 {mrp}) \u00d7 {qty} = {amount_text}"
                if unit_price and mrp and amount is not None
                else amount_text
            )
        return {
            "title": title,
            "summary": summary,
            "reference": reference,
            "calculation": calculation,
            "amount_text": amount_text,
            "stale": stale,
            "values_compared": compared_entries,
        }

    if check == "ceiling_price":
        reference = _format_nppa_reference(ev)
        if stale:
            age_days = vc.get("age_days")
            max_age_days = vc.get("max_age_days")
            summary = (
                f"NPPA ceiling price list is {age_days} days old "
                f"(older than {max_age_days} days); please verify."
            )
            calculation = "Not counted (reference price list is outdated)"
        else:
            unit_price = _fmt_rs(vc.get("unit_price"))
            allowed = _fmt_rs(vc.get("allowed_unit_price"))
            ceiling = _fmt_rs(vc.get("ceiling_price"))
            qty = _fmt_qty(vc.get("qty"))
            summary = (
                f"Unit price {unit_price} exceeds allowed NPPA price {allowed} "
                f"(ceiling {ceiling} plus GST)."
                if unit_price and allowed and ceiling
                else message
            )
            calculation = (
                f"({unit_price} \u2212 {allowed}) \u00d7 {qty} = {amount_text}"
                if unit_price and allowed and amount is not None
                else amount_text
            )
        return {
            "title": title,
            "summary": summary,
            "reference": reference,
            "calculation": calculation,
            "amount_text": amount_text,
            "stale": stale,
            "values_compared": compared_entries,
        }

    if check == "arithmetic":
        if "expected_amount" in vc and "billed_amount" in vc:
            qty = _fmt_qty(vc.get("qty"))
            unit_price = _fmt_rs(vc.get("unit_price"))
            expected = _fmt_rs(vc.get("expected_amount"))
            billed = _fmt_rs(vc.get("billed_amount"))
            summary = f"Line total {billed} is higher than {qty} \u00d7 {unit_price} ({expected})."
            reference = "Bill line arithmetic"
            calculation = f"{billed} \u2212 ({qty} \u00d7 {unit_price}) = {amount_text}"
        elif "bill_total" in vc and "expected_total" in vc:
            bill_total = _fmt_rs(vc.get("bill_total"))
            lines_sum = _fmt_rs(vc.get("sum_of_line_amounts"))
            tax = _fmt_rs(vc.get("tax_total")) or "₹0.00"
            discount = _fmt_rs(vc.get("discount_total")) or "₹0.00"
            expected_total = _fmt_rs(vc.get("expected_total"))
            diff = _fmt_rs(vc.get("difference"))
            summary = f"Bill total {bill_total} is higher than expected total {expected_total}."
            reference = "Bill summary arithmetic"
            if severity == "review":
                calculation = "Not counted (tax not printed on bill; needs review)"
            else:
                calculation = (
                    f"{bill_total} \u2212 ({lines_sum} + {tax} \u2212 {discount}) = {diff}"
                )
        else:
            summary = message or "Bill arithmetic mismatch."
            reference = "Bill arithmetic"
            calculation = amount_text
        return {
            "title": title,
            "summary": summary,
            "reference": reference,
            "calculation": calculation,
            "amount_text": amount_text,
            "stale": stale,
            "values_compared": compared_entries,
        }

    if check == "duplicate":
        first_line = vc.get("first_line_no")
        item_date = _fmt_date(vc.get("item_date"))
        batch = vc.get("batch")
        summary = (
            f"Matches line {first_line} on {item_date} (batch {batch})."
            if first_line and item_date and batch
            else (message or "Possible duplicate billing line.")
        )
        return {
            "title": title,
            "summary": summary,
            "reference": "Same-bill line comparison",
            "calculation": "Not counted (needs manual review)",
            "amount_text": "Not counted",
            "stale": stale,
            "values_compared": compared_entries,
        }

    if check == "generic_saving":
        billed = _fmt_rs(vc.get("billed_unit_price"))
        generic = _fmt_rs(vc.get("generic_unit_price"))
        qty = _fmt_qty(vc.get("qty"))
        saving = _fmt_rs(vc.get("possible_saving"))
        reference = _format_source_reference(ev, "Jan Aushadhi (PMBJP) price list")
        try:
            per_unit_diff = (
                Decimal(str(vc["billed_unit_price"])) - Decimal(str(vc["generic_unit_price"]))
            ).quantize(Decimal("0.01"))
            diff_text = f"₹{per_unit_diff}"
        except (KeyError, InvalidOperation, ValueError):
            diff_text = saving or "less"
        summary = (
            f"Jan Aushadhi has a medicine with the same listed ingredient and strength for "
            f"{diff_text} less per unit. Salt and formulation can differ — ask your pharmacist "
            "or doctor before switching."
            if billed and generic
            else (message or "Jan Aushadhi has a lower-priced option with the same listed ingredient.")
        )
        calculation = (
            f"({billed} − {generic}) × {qty} = {saving}"
            if billed and generic and saving
            else "Informational only"
        )
        return {
            "title": title,
            "summary": summary,
            "reference": reference,
            "calculation": calculation,
            "amount_text": saving or "Not counted",
            "stale": stale,
            "values_compared": compared_entries,
        }

    return {
        "title": title,
        "summary": message,
        "reference": _format_source_reference(ev, "Reference check"),
        "calculation": amount_text,
        "amount_text": amount_text,
        "stale": stale,
        "values_compared": compared_entries,
    }


def _default_reference_for_check(check: str, evidence: dict[str, Any]) -> str:
    if check == "ceiling_price":
        return _format_nppa_reference(evidence)
    if check == "generic_saving":
        return _format_source_reference(evidence, "Jan Aushadhi (PMBJP) price list")
    if check == "above_mrp":
        return _format_source_reference(evidence, "MRP reference")
    if check == "arithmetic":
        return "Bill arithmetic"
    return "Reference check"


def _build_couldnt_verify_summary(
    check: str, vc: dict[str, Any], message: str
) -> str:
    if "ocr_confidence" in vc:
        return "Bill text was not clear enough to verify reliably."
    if "match_score" in vc or "matched_name" in vc:
        return "Could not match this medicine reliably to a reference price."
    if check == "arithmetic" and "subtotal" in vc:
        return "Extracted line totals did not match the printed subtotal."
    if check == "arithmetic" and vc.get("has_unparsed_rows"):
        return "Some table rows could not be read, so the bill total was not verified."
    return message or "Could not verify this item."
