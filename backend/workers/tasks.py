"""Celery tasks for asynchronous bill auditing and expired upload cleanup."""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select

from app.db import SessionLocal
from app.models import Bill, Flag, JobEvent, LineItem
from app.storage import delete_upload, get_upload_path
from pipeline.cli import extraction_to_bill_dict, match_bill_data, run_rules_on_matched
from pipeline.extraction.extractor import extract_bill_from_ocr
from pipeline.ocr.engine import run_ocr
from workers.celery_app import celery_app


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _safe_error(exc: Exception) -> str:
    return f"{type(exc).__name__}: {str(exc)[:200]}"


@celery_app.task(bind=True, max_retries=3, default_retry_delay=2)
def audit_bill(self: Any, bill_id: int) -> dict[str, Any]:
    """Run OCR -> extracting -> matching -> checking -> done for a bill."""
    with SessionLocal() as session:
        bill = session.get(Bill, bill_id)
        if bill is None:
            return {"bill_id": bill_id, "status": "not_found"}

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

            extraction = extract_bill_from_ocr(ocr_rows)
            bill_data = extraction_to_bill_dict(extraction)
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

            (
                context,
                ceiling_lookup,
                generic_lookup,
                unit_interpretations,
                ceiling_conversions,
                recovered_fields,
                extra_unverified,
            ) = match_bill_data(bill_data, session)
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
                    drug_id=int(ri.match.drug_id) if ri.match and ri.match.drug_id.isdigit() else None,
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
            bill.status = "done"
            current_event.status = "completed"
            current_event.finished_at = _utc_now()
            session.commit()

            return {"bill_id": bill.id, "status": "done"}
        except Exception as exc:
            session.rollback()
            err_msg = _safe_error(exc)
            if current_event is not None and current_event.id is not None:
                ev = session.get(JobEvent, current_event.id)
                if ev is not None:
                    ev.status = "failed"
                    ev.error = err_msg
                    ev.finished_at = _utc_now()
            retries = getattr(self.request, "retries", 0)
            if retries < self.max_retries:
                session.commit()
                raise self.retry(exc=exc, countdown=2**retries) from exc

            failed_bill = session.get(Bill, bill_id)
            if failed_bill is not None:
                failed_bill.status = "failed"
            session.commit()
            return {"bill_id": bill_id, "status": "failed", "error": err_msg}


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
