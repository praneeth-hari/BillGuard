"""Bills upload and audit status API endpoints."""

import time
from collections import defaultdict, deque
from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.complaints.service import generate_and_save_complaint
from app.config import settings
from app.db import get_db, get_reference_session
from app.display import build_flag_display
from app.models import Bill, CeilingPrice
from app.storage import (
    MAX_UPLOAD_BYTES,
    UnreadableUploadError,
    UnsupportedFileTypeError,
    UploadTooLargeError,
    compute_sha256,
    save_upload,
)
from pipeline.rules.constants import MAX_REFERENCE_AGE_DAYS
from workers.tasks import enqueue_bill_audit

router = APIRouter(prefix="/bills", tags=["bills"])

_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


def reset_rate_limiter() -> None:
    """Clear in-memory rate limit buckets (for tests)."""
    _RATE_BUCKETS.clear()


def _check_rate_limit(client_ip: str) -> None:
    limit = settings.RATE_LIMIT_PER_MINUTE
    if limit <= 0:
        return
    now = time.monotonic()
    bucket = _RATE_BUCKETS[client_ip]
    cutoff = now - 60.0
    while bucket and bucket[0] < cutoff:
        bucket.popleft()
    if len(bucket) >= limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later.",
        )
    bucket.append(now)


def _get_client_ip(request: Request) -> str:
    if settings.TRUST_PROXY:
        # Cloudflare (in front of Render) overwrites this header, so a client cannot forge it.
        cf_ip = request.headers.get("cf-connecting-ip", "").strip()
        if cf_ip:
            return cf_ip
        # Render appends the connecting address to X-Forwarded-For and keeps whatever the
        # client sent, so only the rightmost entry is trustworthy; the leftmost is forgeable.
        xff = request.headers.get("x-forwarded-for")
        if xff:
            last_ip = xff.split(",")[-1].strip()
            if last_ip:
                return last_ip
    return request.client.host if request.client else "unknown"


_READ_CHUNK_BYTES = 1024 * 1024


async def _read_capped(file: UploadFile) -> bytes | None:
    """Read the upload in chunks; return None as soon as it passes MAX_UPLOAD_BYTES."""
    chunks: list[bytes] = []
    total = 0
    while chunk := await file.read(_READ_CHUNK_BYTES):
        total += len(chunk)
        if total > MAX_UPLOAD_BYTES:
            return None
        chunks.append(chunk)
    return b"".join(chunks)


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def upload_bill(
    request: Request,
    file: Annotated[UploadFile, File(...)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    """Upload a bill image or PDF, store it, and enqueue an audit job."""
    client_ip = _get_client_ip(request)
    _check_rate_limit(client_ip)

    data = await _read_capped(file)
    try:
        if data is None:
            raise UploadTooLargeError("Upload exceeds the size limit.")
        file_key = save_upload(data)
    except UploadTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Uploaded file exceeds the 10 MB size limit.",
        ) from exc
    except UnsupportedFileTypeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Only JPEG, PNG, and PDF are accepted.",
        ) from exc
    except UnreadableUploadError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    now = datetime.now(UTC)
    bill = Bill(
        status="uploaded",
        file_key=file_key,
        file_sha256=compute_sha256(data),
        created_at=now,
        expires_at=now + timedelta(hours=24),
    )
    db.add(bill)
    db.commit()
    db.refresh(bill)

    bill.status = "queued"
    db.commit()

    enqueue_bill_audit(bill.id)
    return {"bill_id": bill.public_id, "status": bill.status}


_CEILING_DATE_TTL_SECONDS = 3600.0
_ceiling_date_cache: tuple[float, date | None] | None = None


def reset_reference_cache() -> None:
    """Forget the cached NPPA list date (for tests and after reloading reference data)."""
    global _ceiling_date_cache
    _ceiling_date_cache = None


def _newest_ceiling_date() -> date | None:
    """Newest effective date in the loaded NPPA list; read at most once an hour."""
    global _ceiling_date_cache
    now = time.monotonic()
    if _ceiling_date_cache is not None and now - _ceiling_date_cache[0] < _CEILING_DATE_TTL_SECONDS:
        return _ceiling_date_cache[1]
    try:
        with get_reference_session() as session:
            newest = session.scalar(select(func.max(CeilingPrice.effective_date)))
    except SQLAlchemyError:
        newest = None
    _ceiling_date_cache = (now, newest)
    return newest


def _ceiling_list_info() -> dict[str, Any]:
    """Date of the newest loaded NPPA ceiling list, and whether it is too old to accuse with."""
    newest = _newest_ceiling_date()
    if newest is None:
        return {"ceiling_list_date": None, "ceiling_list_outdated": False}
    age_days = (datetime.now(UTC).date() - newest).days
    return {
        "ceiling_list_date": newest.isoformat(),
        "ceiling_list_outdated": age_days > MAX_REFERENCE_AGE_DAYS,
    }


def _get_bill_or_404(db: Session, public_id: str) -> Bill:
    """Look a bill up by its unguessable public id; integer ids are never accepted."""
    bill = db.scalars(select(Bill).where(Bill.public_id == public_id)).first()
    if bill is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bill not found.")
    return bill


@router.get("/{bill_id}")
def get_bill(
    bill_id: str,
    db: Annotated[Session, Depends(get_db)],
    lang: Literal["en", "hi", "te"] = "en",
) -> dict[str, Any]:
    """Return bill audit status, extracted line items, flags with evidence, and totals."""
    bill = _get_bill_or_404(db, bill_id)

    line_items = [
        {
            "id": item.id,
            "line_no": item.line_no,
            "raw_text": item.raw_text,
            "name": item.name,
            "qty": str(item.qty),
            "unit_price": str(item.unit_price),
            "amount": str(item.amount),
            "mrp": str(item.mrp) if item.mrp is not None else None,
            "batch": item.batch,
            "item_date": item.item_date.isoformat() if item.item_date else None,
            "confidence": item.confidence,
            "drug_id": item.drug_id,
            "match_score": item.match_score,
        }
        for item in sorted(bill.line_items, key=lambda x: x.line_no)
    ]

    flags = [
        {
            "id": flag.id,
            "line_item_id": flag.line_item_id,
            "check": flag.check,
            "severity": flag.severity,
            "amount": str(flag.amount) if flag.amount is not None else None,
            "evidence": flag.evidence,
            "confidence": flag.confidence,
            "message": flag.message,
            "display": build_flag_display(
                check=flag.check,
                severity=flag.severity,
                amount=flag.amount,
                evidence=flag.evidence,
                message=flag.message,
                lang=lang,
            ),
        }
        for flag in bill.flags
    ]

    couldnt_verify_count = sum(1 for f in bill.flags if f.severity == "couldnt_verify")
    completed_events = [
        ev.finished_at
        for ev in bill.job_events
        if ev.status == "completed" and ev.finished_at is not None
    ]
    checked_at = max(completed_events) if completed_events else bill.created_at

    return {
        "bill_id": bill.public_id,
        "status": bill.status,
        "shop_name": bill.shop_name,
        "bill_date": bill.bill_date.isoformat() if bill.bill_date else None,
        "checked_at": checked_at.isoformat(),
        "ocr_confidence": bill.ocr_confidence,
        "total_billed": str(bill.total_billed) if bill.total_billed is not None else None,
        "total_possible_overcharge": (
            str(bill.total_possible_overcharge)
            if bill.total_possible_overcharge is not None
            else None
        ),
        "couldnt_verify_count": couldnt_verify_count,
        **_ceiling_list_info(),
        "line_items": line_items,
        "flags": flags,
        "created_at": bill.created_at.isoformat(),
        "expires_at": bill.expires_at.isoformat(),
    }


class ComplaintRequest(BaseModel):
    """Request payload for generating a complaint draft."""

    language: Literal["en", "hi", "te"]
    polish: bool | None = None
    tone: Literal["polite", "firm"] = "polite"


@router.post("/{bill_id}/complaint")
def create_complaint(
    bill_id: str,
    payload: ComplaintRequest,
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    """Generate and persist a grounded complaint or clarification draft for a finished bill."""
    bill = _get_bill_or_404(db, bill_id)
    if bill.status != "done":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Complaint drafts are only available once the bill audit is done.",
        )

    complaint = generate_and_save_complaint(
        db,
        bill,
        payload.language,
        polish=payload.polish,
        tone=payload.tone,
    )
    return {
        "id": complaint.id,
        "bill_id": bill.public_id,
        "language": complaint.language,
        "body": complaint.body,
        "created_at": complaint.created_at.isoformat(),
    }
