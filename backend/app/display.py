"""Shared plain-language check labels and human-readable flag display builder."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from app.display_i18n import (
    CHECK_LABELS_I18N,
    DISPLAY_STRINGS,
    SupportedLang,
    format_unit_phrase,
    normalize_lang,
)

CHECK_LABELS: dict[str, str] = CHECK_LABELS_I18N["en"]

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
    "expiry": "Expiry (month end)",
    "bill_date": "Bill date",
    "days_left": "Days left",
    "near_expiry_days": "Near-expiry window (days)",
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


def get_check_label(check: str, lang: str = "en") -> str:
    """Return the plain-language label for a rule check code."""
    norm = normalize_lang(lang)
    labels = CHECK_LABELS_I18N[norm]
    return labels.get(check, CHECK_LABELS.get(check, check.replace("_", " ").capitalize()))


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


def _format_source_reference(
    evidence: dict[str, Any], default: str, lang: SupportedLang = "en"
) -> str:
    s = DISPLAY_STRINGS[lang]
    source_version = evidence.get("source_version")
    if not source_version:
        return default
    sv = str(source_version)
    if sv.startswith("imd"):
        return s["ref_imd"].format(sv=sv)
    if sv.startswith(("pmbjp", "jan")):
        return s["ref_jan_aushadhi"].format(sv=sv)
    if sv.startswith("nppa"):
        return _format_nppa_reference(evidence, lang=lang)
    return f"{default} ({sv})"


def _format_nppa_reference(evidence: dict[str, Any], lang: SupportedLang = "en") -> str:
    s = DISPLAY_STRINGS[lang]
    order_no = evidence.get("order_no")
    eff_date = _fmt_date(evidence.get("effective_date"))
    source_version = evidence.get("source_version")

    parts = [s["ref_nppa"]]
    if order_no:
        parts.append(s["ref_nppa_order"].format(order_no=order_no))
    if eff_date:
        parts.append(s["ref_nppa_effective"].format(eff_date=eff_date))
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
    lang: str = "en",
) -> dict[str, Any]:
    """Build consistent human-readable display fields for a stored or evaluated flag."""
    norm = normalize_lang(lang)
    s = DISPLAY_STRINGS[norm]
    ev = evidence or {}
    vc: dict[str, Any] = ev.get("values_compared") if isinstance(ev.get("values_compared"), dict) else {}
    title = get_check_label(check, lang=norm)
    stale = is_stale_reference(ev)
    compared_entries = format_compared_entries(vc)

    amount_text = (
        s["not_counted"]
        if severity in ("review", "couldnt_verify") or amount is None
        else (_fmt_rs(amount) or s["not_counted"])
    )

    if severity == "couldnt_verify":
        summary = _build_couldnt_verify_summary(check, vc, message, lang=norm)
        reference = _default_reference_for_check(check, ev, lang=norm)
        calculation = s["not_calculated_unverified"]
        return {
            "title": title,
            "summary": summary,
            "reference": reference,
            "calculation": calculation,
            "amount_text": s["not_counted"],
            "stale": stale,
            "values_compared": compared_entries,
        }

    if check == "above_mrp":
        unit_price = _fmt_rs(vc.get("unit_price"))
        mrp = _fmt_rs(vc.get("mrp"))
        qty = _fmt_qty(vc.get("qty"))
        reference = _format_source_reference(ev, s["ref_mrp_bill"], lang=norm)
        if severity == "review" and ev.get("mrp_source") == "dataset":
            summary = (
                s["above_mrp_dataset_review_summary"].format(unit_price=unit_price, mrp=mrp)
                if unit_price and mrp
                else message
            )
            calculation = s["not_calculated_review"]
        elif severity == "review":
            summary = (
                s["above_mrp_review_summary"].format(unit_price=unit_price, mrp=mrp)
                if unit_price and mrp
                else message
            )
            calculation = s["not_calculated_review"]
        else:
            summary = (
                s["above_mrp_summary"].format(unit_price=unit_price, mrp=mrp)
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
        reference = _format_nppa_reference(ev, lang=norm)
        if stale:
            age_days = vc.get("age_days")
            max_age_days = vc.get("max_age_days")
            summary = s["ceiling_stale_summary"].format(
                age_days=age_days, max_age_days=max_age_days
            )
            calculation = s["not_calculated_stale"]
        else:
            unit_price = _fmt_rs(vc.get("unit_price"))
            allowed = _fmt_rs(vc.get("allowed_unit_price"))
            ceiling = _fmt_rs(vc.get("ceiling_price"))
            qty = _fmt_qty(vc.get("qty"))
            summary = (
                s["ceiling_summary"].format(
                    unit_price=unit_price, allowed=allowed, ceiling=ceiling
                )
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
            summary = s["arith_line_summary"].format(
                billed=billed, qty=qty, unit_price=unit_price, expected=expected
            )
            reference = s["ref_line_arith"]
            calculation = f"{billed} \u2212 ({qty} \u00d7 {unit_price}) = {amount_text}"
        elif "bill_total" in vc and "expected_total" in vc:
            bill_total = _fmt_rs(vc.get("bill_total"))
            lines_sum = _fmt_rs(vc.get("sum_of_line_amounts"))
            tax = _fmt_rs(vc.get("tax_total")) or "₹0.00"
            discount = _fmt_rs(vc.get("discount_total")) or "₹0.00"
            expected_total = _fmt_rs(vc.get("expected_total"))
            diff = _fmt_rs(vc.get("difference"))
            summary = s["arith_bill_summary"].format(
                bill_total=bill_total, expected_total=expected_total
            )
            reference = s["ref_bill_arith"]
            if severity == "review":
                calculation = s["not_counted_tax_missing"]
            else:
                calculation = (
                    f"{bill_total} \u2212 ({lines_sum} + {tax} \u2212 {discount}) = {diff}"
                )
        else:
            summary = message or s["arith_fallback_summary"]
            reference = s["ref_arith"]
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
            s["duplicate_summary"].format(
                first_line=first_line, item_date=item_date, batch=batch
            )
            if first_line and item_date and batch
            else (message or s["duplicate_fallback_summary"])
        )
        return {
            "title": title,
            "summary": summary,
            "reference": s["ref_same_bill"],
            "calculation": s["not_calculated_review"],
            "amount_text": s["not_counted"],
            "stale": stale,
            "values_compared": compared_entries,
        }

    if check == "expiry":
        days_left = vc.get("days_left")
        expiry_text = _fmt_date(vc.get("expiry"))
        bill_date_text = _fmt_date(vc.get("bill_date"))
        if expiry_text and bill_date_text and isinstance(days_left, int):
            summary = (
                s["expiry_expired_summary"].format(expiry=expiry_text, bill_date=bill_date_text)
                if days_left < 0
                else s["expiry_near_summary"].format(expiry=expiry_text, days_left=days_left)
            )
        else:
            summary = message or s["expiry_fallback_summary"]
        return {
            "title": title,
            "summary": summary,
            "reference": s["ref_expiry"],
            "calculation": (s["not_calculated_review"] if severity == "review" else s["not_counted"]),
            "amount_text": s["not_counted"],
            "stale": stale,
            "values_compared": compared_entries,
        }

    if check == "generic_saving":
        billed = _fmt_rs(vc.get("billed_unit_price"))
        generic = _fmt_rs(vc.get("generic_unit_price"))
        qty = _fmt_qty(vc.get("qty"))
        saving = _fmt_rs(vc.get("possible_saving"))
        reference = _format_source_reference(ev, s["ref_jan_aushadhi_default"], lang=norm)
        try:
            per_unit_diff = (
                Decimal(str(vc["billed_unit_price"])) - Decimal(str(vc["generic_unit_price"]))
            ).quantize(Decimal("0.01"))
            diff_text = f"₹{per_unit_diff}"
        except (KeyError, InvalidOperation, ValueError):
            diff_text = saving or s["generic_less_word"]
        unit_type = ev.get("unit_type") or vc.get("unit_type")
        unit_phrase = format_unit_phrase(str(unit_type) if unit_type else None, lang=norm)
        summary = (
            s["generic_saving_summary"].format(diff_text=diff_text, unit_phrase=unit_phrase)
            if billed and generic
            else (message or s["generic_saving_fallback"])
        )
        calculation = (
            f"({billed} − {generic}) × {qty} = {saving}"
            if billed and generic and saving
            else s["informational_only"]
        )
        return {
            "title": title,
            "summary": summary,
            "reference": reference,
            "calculation": calculation,
            "amount_text": saving or s["not_counted"],
            "stale": stale,
            "values_compared": compared_entries,
        }

    return {
        "title": title,
        "summary": message,
        "reference": _format_source_reference(ev, s["ref_check"], lang=norm),
        "calculation": amount_text,
        "amount_text": amount_text,
        "stale": stale,
        "values_compared": compared_entries,
    }


def _default_reference_for_check(
    check: str, evidence: dict[str, Any], lang: SupportedLang = "en"
) -> str:
    s = DISPLAY_STRINGS[lang]
    if check == "ceiling_price":
        return _format_nppa_reference(evidence, lang=lang)
    if check == "generic_saving":
        return _format_source_reference(evidence, s["ref_jan_aushadhi_default"], lang=lang)
    if check == "above_mrp":
        return _format_source_reference(evidence, s["ref_mrp"], lang=lang)
    if check == "arithmetic":
        return s["ref_arith"]
    return s["ref_check"]


def _build_couldnt_verify_summary(
    check: str, vc: dict[str, Any], message: str, lang: SupportedLang = "en"
) -> str:
    s = DISPLAY_STRINGS[lang]
    if "ocr_confidence" in vc:
        return s["unverified_ocr"]
    if "match_score" in vc or "matched_name" in vc:
        return s["unverified_match"]
    if "pack_mrp" in vc:
        return s["unverified_pack"]
    if check == "arithmetic" and "subtotal" in vc:
        return s["unverified_subtotal"]
    if check == "arithmetic" and vc.get("has_unparsed_rows"):
        return s["unverified_unparsed"]
    return message or s["unverified_fallback"]
