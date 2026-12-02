"""Complaint generation service with strict grounding and optional English-only LLM polish."""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from app.complaints.templates import (
    ComplaintContext,
    OverchargeEntry,
    render_complaint_template,
)
from app.config import settings
from app.display import build_flag_display
from app.models import Bill, Complaint
from pipeline.llm_guard.guard import LlmClient, OllamaClient

_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")


def build_complaint_context(
    bill: Bill, language: str = "en", tone: str = "polite"
) -> ComplaintContext:
    """Extract only overcharge and couldnt_verify facts from stored bill rows."""
    items_by_id = {item.id: item for item in bill.line_items}

    overcharge_items: list[OverchargeEntry] = []
    unverified_items: list[str] = []
    seen_unverified: set[str] = set()

    for flag in bill.flags:
        if flag.severity == "overcharge":
            line_item = items_by_id.get(flag.line_item_id) if flag.line_item_id else None
            item_name = line_item.name if line_item is not None else "Bill Total"
            display = build_flag_display(
                check=flag.check,
                severity=flag.severity,
                amount=flag.amount,
                evidence=flag.evidence,
                message=flag.message,
                lang=language,
            )
            overcharge_items.append(
                OverchargeEntry(
                    item_name=item_name,
                    check=flag.check,
                    amount=Decimal(str(flag.amount)) if flag.amount is not None else None,
                    label=display["title"],
                    summary=display["summary"],
                    reference=display["reference"],
                    calculation=display["calculation"],
                )
            )
        elif flag.severity == "couldnt_verify":
            line_item = items_by_id.get(flag.line_item_id) if flag.line_item_id else None
            item_name = line_item.name if line_item is not None else "Bill Total"
            if item_name not in seen_unverified:
                seen_unverified.add(item_name)
                unverified_items.append(item_name)

    return ComplaintContext(
        bill_id=bill.id,
        total_billed=Decimal(str(bill.total_billed)) if bill.total_billed is not None else None,
        total_possible_overcharge=(
            Decimal(str(bill.total_possible_overcharge))
            if bill.total_possible_overcharge is not None
            else None
        ),
        overcharge_items=overcharge_items,
        unverified_items=unverified_items,
        tone=tone,
    )


def _is_valid_polish(
    template_body: str,
    polished_body: str,
    medicine_names: list[str],
) -> bool:
    """Verify polished text preserves all numbers, medicine names, and placeholders."""
    cleaned = polished_body.strip()
    if not cleaned:
        return False

    # Every number in template must remain identical and no new number may appear.
    if Counter(_NUMBER_RE.findall(cleaned)) != Counter(_NUMBER_RE.findall(template_body)):
        return False

    lowered = cleaned.lower()
    for name in medicine_names:
        if name.lower() not in lowered:
            return False

    for required in ("[Your name]", "[Bill number]", "[Date]", "CC:"):
        if required not in cleaned:
            return False

    return True


def polish_english_complaint(
    template_body: str,
    medicine_names: list[str],
    client: LlmClient,
) -> str:
    """Rephrase an English complaint via LLM; fall back to template on any mismatch."""
    prompt = (
        "Rephrase the following medical billing letter to be clear, polite, and concise. "
        "You MUST keep every rupee amount, every number, every medicine name, and the "
        "placeholders [Your name], [Bill number], [Date], and CC: exactly as written. "
        "Do NOT add any new numbers, phone numbers, emails, or claims. "
        'Return ONLY JSON in the form {"body": "<rephrased letter>"}.\n\n'
        f"{template_body}"
    )
    try:
        raw = client.generate_json(prompt)
        parsed = json.loads(raw)
        candidate = parsed.get("body") if isinstance(parsed, dict) else None
    except (json.JSONDecodeError, OSError, TimeoutError, ValueError, RuntimeError):
        return template_body

    if not isinstance(candidate, str):
        return template_body

    if not _is_valid_polish(template_body, candidate, medicine_names):
        return template_body

    return candidate.strip()


def generate_and_save_complaint(
    db: Session,
    bill: Bill,
    language: str,
    *,
    polish: bool | None = None,
    tone: str = "polite",
    llm_client: LlmClient | None = None,
) -> Complaint:
    """Build, optionally polish (EN only), and persist a complaint draft."""
    ctx = build_complaint_context(bill, language, tone)
    body = render_complaint_template(language, ctx)

    use_polish = settings.ENABLE_COMPLAINT_LLM_POLISH if polish is None else polish
    if language == "en" and use_polish:
        med_names = [entry.item_name for entry in ctx.overcharge_items if entry.item_name != "Bill Total"]
        client = llm_client if llm_client is not None else OllamaClient()
        body = polish_english_complaint(body, med_names, client)

    complaint = Complaint(
        bill_id=bill.id,
        language=language,
        body=body,
        created_at=datetime.now(UTC),
    )
    db.add(complaint)
    db.commit()
    db.refresh(complaint)
    return complaint
