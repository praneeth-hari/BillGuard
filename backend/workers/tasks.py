"""Celery and inline single-worker tasks for bill auditing and expired upload cleanup."""

import gc
import time
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select

from app.config import settings
from app.db import ReferenceSessionLocal, SessionLocal
from app.models import Bill, Flag, JobEvent, LineItem
from app.storage import delete_upload, get_upload_path
from pipeline.cli import extraction_to_bill_dict, match_bill_data, run_rules_on_matched
from pipeline.extraction.ensemble import add_second_reading
from pipeline.extraction.extractor import extract_bill_from_ocr
from pipeline.ocr.engine import run_ocr
from workers.celery_app import celery_app

_INLINE_EXECUTOR = ThreadPoolExecutor(max_workers=1, thread_name_prefix="billguard-inline")


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _safe_error(exc: Exception) -> str:
    return f"{type(exc).__name__}: {str(exc)[:200]}"


def _run_audit_attempt(bill_id: int) -> tuple[str, int | None, Exception | None]:
    """Execute one full audit attempt; returns ('done'|'not_found'|'error', event_id, exc)."""
    with SessionLocal() as session:
        bill = session.get(Bill, bill_id)
        if bill is None:
            return "not_found", None, None

        current_event: JobEvent | None = None
        try:
            # Stage 1: ocr
            bill.status = "ocr"
            current_event = JobEvent(
                bill_id=bill.id, stage="ocr", status="started", started_at=_utc_now()
            )
            session.add(current_event)
            session.commit()

            file_path = get_upload_path(bill.file_key)
            ocr_rows = run_ocr(file_path)
            current_event.status = "completed"
            current_event.finished_at = _utc_now()
            session.commit()

            # Stage 2: extracting
            bill.status = "extracting"
            current_event = JobEvent(
                bill_id=bill.id, stage="extracting", status="started", started_at=_utc_now()
            )
            session.add(current_event)
            session.commit()

            extraction = add_second_reading(file_path, extract_bill_from_ocr(ocr_rows))
            bill_data = extraction_to_bill_dict(extraction)
            del ocr_rows
            gc.collect()
            current_event.status = "completed"
            current_event.finished_at = _utc_now()
            session.commit()

            # Stage 3: matching
            bill.status = "matching"
            current_event = JobEvent(
                bill_id=bill.id, stage="matching", status="started", started_at=_utc_now()
            )
            session.add(current_event)
            session.commit()

            if ReferenceSessionLocal is not None:
                with ReferenceSessionLocal() as ref_session:
                    matched_tuple = match_bill_data(bill_data, ref_session)
            else:
                matched_tuple = match_bill_data(bill_data, session)
            (
                context,
                ceiling_lookup,
                generic_lookup,
                unit_interpretations,
                ceiling_conversions,
                recovered_fields,
                extra_unverified,
            ) = matched_tuple
            gc.collect()
            current_event.status = "completed"
            current_event.finished_at = _utc_now()
            session.commit()

            # Stage 4: checking
            bill.status = "checking"
            current_event = JobEvent(
                bill_id=bill.id, stage="checking", status="started", started_at=_utc_now()
            )
            session.add(current_event)
            session.commit()

            rule_items, rule_flags, total_overcharge = run_rules_on_matched(
                context,
                ceiling_lookup,
                generic_lookup,
                unit_interpretations,
                ceiling_conversions,
                recovered_fields,
                extra_unverified,
            )

            # Clear any partial rows from a prior retry before persisting
            bill.line_items.clear()
            bill.flags.clear()
            session.flush()

            line_item_by_no: dict[int, LineItem] = {}
            for ri in rule_items:
                db_item = LineItem(
                    bill_id=bill.id,
                    line_no=ri.line_no,
                    raw_text=ri.raw_text,
                    name=ri.name,
                    qty=ri.qty,
                    unit_price=ri.unit_price,
                    amount=ri.amount,
                    mrp=ri.mrp,
                    batch=ri.batch,
                    item_date=ri.item_date,
                    confidence=ri.ocr_confidence,
                    drug_id=int(ri.match.drug_id)
                    if ri.match and ri.match.drug_id.isdigit()
                    else None,
                    match_score=ri.match.match_score if ri.match else None,
                )
                bill.line_items.append(db_item)
                line_item_by_no[ri.line_no] = db_item

            session.flush()

            for rf in rule_flags:
                linked_item = line_item_by_no.get(rf.line_no) if rf.line_no is not None else None
                db_flag = Flag(
                    bill_id=bill.id,
                    line_item=linked_item,
                    check=rf.check,
                    severity=rf.severity,
                    amount=rf.amount,
                    evidence=rf.evidence,
                    confidence=linked_item.confidence if linked_item else 1.0,
                    message=rf.message,
                )
                bill.flags.append(db_flag)

            bill.ocr_confidence = (
                min(ri.ocr_confidence for ri in rule_items) if rule_items else None
            )
            bill.total_billed = (
                extraction.footer.bill_total
                if extraction.footer.bill_total is not None
                else sum((ri.amount for ri in rule_items), start=Decimal(0))
            )
            bill.total_possible_overcharge = total_overcharge
            bill.shop_name = extraction.footer.shop_name
            bill.bill_date = extraction.footer.bill_date
            bill.status = "done"
            current_event.status = "completed"
            current_event.finished_at = _utc_now()
            session.commit()
            del context, ceiling_lookup, generic_lookup, rule_items, rule_flags
            gc.collect()
            return "done", None, None
        except Exception as exc:  # noqa: BLE001
            session.rollback()
            err_msg = _safe_error(exc)
            ev_id = current_event.id if current_event is not None else None
            if ev_id is not None:
                ev = session.get(JobEvent, ev_id)
                if ev is not None:
                    ev.status = "failed"
                    ev.error = err_msg
                    ev.finished_at = _utc_now()
                    session.commit()
            return "error", ev_id, exc


def _mark_bill_failed(bill_id: int) -> None:
    with SessionLocal() as session:
        failed_bill = session.get(Bill, bill_id)
        if failed_bill is not None:
            failed_bill.status = "failed"
            session.commit()


def run_inline_audit(
    bill_id: int,
    *,
    max_retries: int = 3,
    retry_delay_base: float = 2.0,
) -> dict[str, Any]:
    """Run the audit pipeline inline with the same retries, job_events, and error handling."""
    last_err = ""
    for attempt in range(max_retries + 1):
        outcome, _, exc = _run_audit_attempt(bill_id)
        if outcome == "not_found":
            return {"bill_id": bill_id, "status": "not_found"}
        if outcome == "done":
            return {"bill_id": bill_id, "status": "done"}
        assert exc is not None
        last_err = _safe_error(exc)
        if attempt < max_retries:
            time.sleep(retry_delay_base**attempt)

    _mark_bill_failed(bill_id)
    return {"bill_id": bill_id, "status": "failed", "error": last_err}


def submit_inline_audit(bill_id: int) -> Future[dict[str, Any]]:
    """Submit a bill audit to the single-worker inline executor (1 bill at a time)."""
    return _INLINE_EXECUTOR.submit(run_inline_audit, bill_id)


def enqueue_bill_audit(bill_id: int) -> None:
    """Dispatch bill audit via Celery or single-worker inline executor based on TASK_RUNNER."""
    if settings.TASK_RUNNER == "inline":
        submit_inline_audit(bill_id)
    else:
        audit_bill.delay(bill_id)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=2)
def audit_bill(self: Any, bill_id: int) -> dict[str, Any]:
    """Run OCR -> extracting -> matching -> checking -> done for a bill."""
    outcome, _, exc = _run_audit_attempt(bill_id)
    if outcome == "not_found":
        return {"bill_id": bill_id, "status": "not_found"}
    if outcome == "done":
        return {"bill_id": bill_id, "status": "done"}

    assert exc is not None
    retries = getattr(self.request, "retries", 0)
    if retries < self.max_retries:
        raise self.retry(exc=exc, countdown=2**retries) from exc

    _mark_bill_failed(bill_id)
    return {"bill_id": bill_id, "status": "failed", "error": _safe_error(exc)}


@celery_app.task
def delete_expired_uploads(now_iso: str | None = None) -> int:
    """Delete expired upload files and bill rows (cascading to child rows)."""
    cutoff = datetime.fromisoformat(now_iso) if now_iso else _utc_now()
    deleted = 0
    with SessionLocal() as session:
        expired = session.scalars(select(Bill).where(Bill.expires_at < cutoff)).all()
        for bill in expired:
            delete_upload(bill.file_key)
            session.delete(bill)
            deleted += 1
        session.commit()
    return deleted
