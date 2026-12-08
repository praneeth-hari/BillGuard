"""Tests for single-container inline task runner, proxy rate limit, and /health versions."""

from __future__ import annotations

import time
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import workers.tasks as tasks_mod
from app.config import settings
from app.db import Base, get_db
from app.main import app
from app.models import Bill, Drug, JobEvent
from app.routers.bills import reset_rate_limiter, reset_reference_cache
from pipeline.ocr.engine import upscale_image

SAMPLES_DIR = Path(__file__).resolve().parents[3] / "eval" / "sample_bills"


def _internal_id(session: Session, public_id: str) -> int:
    """Map a public bill id back to the internal integer id (test helper)."""
    return session.scalars(select(Bill.id).where(Bill.public_id == public_id)).one()


@pytest.fixture()
def inline_env(tmp_path: Path) -> Generator[sessionmaker[Session], None, None]:
    db_path = tmp_path / "bills.sqlite"
    engine = create_engine(
        f"sqlite:///{db_path.resolve()}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fks(dbapi_conn, _connection_record) -> None:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with session_factory() as s:
        s.add(
            Drug(
                brand_name="Avomine Tablet",
                composition="promethazine",
                strength="25 mg",
                form="tablet",
                pack_size="strip of 10 tablets",
                units_per_pack=10,
                unit_type="tablet",
                mrp=Decimal("559.80"),
                manufacturer="Sample Pharma",
                source_version="imd-test",
            )
        )
        s.commit()

    def _override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    reset_rate_limiter()

    with (
        patch.object(settings, "UPLOAD_DIR", str(tmp_path)),
        patch.object(settings, "TASK_RUNNER", "inline"),
        patch.object(tasks_mod, "SessionLocal", session_factory),
        patch.object(tasks_mod, "ReferenceSessionLocal", None),
        patch("app.main.get_reference_session", side_effect=lambda: session_factory()),
        patch("app.routers.bills.get_reference_session", side_effect=lambda: session_factory()),
    ):
        reset_reference_cache()
        yield session_factory

    app.dependency_overrides.clear()
    reset_rate_limiter()
    engine.dispose()


def test_inline_runner_processes_bill_and_records_job_events(
    inline_env: sessionmaker[Session],
) -> None:
    client = TestClient(app)
    img_bytes = (SAMPLES_DIR / "bill_004.png").read_bytes()
    resp = client.post("/bills", files={"file": ("bill_004.png", img_bytes, "image/png")})
    assert resp.status_code == 202
    bill_id = resp.json()["bill_id"]

    status_val = resp.json()["status"]
    for _ in range(80):
        res = client.get(f"/bills/{bill_id}")
        status_val = res.json()["status"]
        if status_val in ("done", "failed"):
            break
        time.sleep(0.25)

    assert status_val == "done"
    with inline_env() as s:
        events = s.scalars(
            select(JobEvent).where(JobEvent.bill_id == _internal_id(s, bill_id)).order_by(JobEvent.id)
        ).all()
        assert [e.stage for e in events] == ["ocr", "extracting", "matching", "checking"]
        assert all(e.status == "completed" for e in events)


def test_inline_audit_retries_and_marks_failed() -> None:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    now = datetime.now(UTC)
    with session_factory() as s:
        bill = Bill(
            status="queued",
            file_key="missing.png",
            file_sha256="c" * 64,
            created_at=now,
            expires_at=now + timedelta(hours=24),
        )
        s.add(bill)
        s.commit()
        bill_id = bill.id

    with (
        patch.object(tasks_mod, "SessionLocal", session_factory),
        patch.object(tasks_mod, "run_ocr", side_effect=RuntimeError("boom")),
    ):
        res = tasks_mod.run_inline_audit(bill_id, max_retries=1, retry_delay_base=0.01)

    assert res["status"] == "failed"
    with session_factory() as s:
        assert s.get(Bill, bill_id).status == "failed"
        events = s.scalars(select(JobEvent).where(JobEvent.bill_id == bill_id)).all()
        assert len(events) == 2
        assert all(e.status == "failed" for e in events)
    engine.dispose()


def test_cleanup_with_fixed_clock(inline_env: sessionmaker[Session]) -> None:
    t0 = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)
    with inline_env() as s:
        s.add(
            Bill(
                status="done",
                file_key="expired.png",
                file_sha256="d" * 64,
                created_at=t0 - timedelta(hours=25),
                expires_at=t0 - timedelta(hours=1),
            )
        )
        s.add(
            Bill(
                status="done",
                file_key="fresh.png",
                file_sha256="e" * 64,
                created_at=t0,
                expires_at=t0 + timedelta(hours=24),
            )
        )
        s.commit()

    removed = tasks_mod.delete_expired_uploads(now_iso=t0.isoformat())
    assert removed == 1
    with inline_env() as s:
        remaining = s.scalars(select(Bill)).all()
        assert [b.file_key for b in remaining] == ["fresh.png"]


def test_trust_proxy_uses_last_forwarded_hop_and_health_reports_versions(
    inline_env: sessionmaker[Session],
) -> None:
    client = TestClient(app)
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["reference_data"]["drugs"] == ["imd-test"]

    img_bytes = (SAMPLES_DIR / "bill_004.png").read_bytes()

    def post(headers: dict[str, str]) -> int:
        return client.post(
            "/bills",
            files={"file": ("bill_004.png", img_bytes, "image/png")},
            headers=headers,
        ).status_code

    with (
        patch.object(settings, "TRUST_PROXY", True),
        patch.object(settings, "RATE_LIMIT_PER_MINUTE", 1),
        patch("app.routers.bills.enqueue_bill_audit"),
    ):
        assert post({"X-Forwarded-For": "203.0.113.10, 198.51.100.7"}) == 202
        # A forged leftmost entry does not reset the limit: the proxy-added hop is the same.
        assert post({"X-Forwarded-For": "1.2.3.4, 198.51.100.7"}) == 429
        # A different real client (different proxy-added hop) is not blocked.
        assert post({"X-Forwarded-For": "203.0.113.10, 198.51.100.8"}) == 202
        # Cloudflare's client header wins when present.
        assert post({"CF-Connecting-IP": "192.0.2.50", "X-Forwarded-For": "x, 198.51.100.7"}) == 202
        assert post({"CF-Connecting-IP": "192.0.2.50", "X-Forwarded-For": "y, 198.51.100.9"}) == 429


def test_upscale_image_caps_longest_side_at_2400px() -> None:
    img = Image.new("RGB", (1400, 900), "white")
    out = upscale_image(img)
    assert max(out.size) == 2400
