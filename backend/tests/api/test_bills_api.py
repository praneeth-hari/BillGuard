"""Tests for upload storage, bills API, Celery audit task, and expired upload cleanup."""

from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings
from app.db import Base, get_db
from app.main import app
from app.models import Bill, Drug, Flag, JobEvent, LineItem
from app.routers.bills import reset_rate_limiter, reset_reference_cache
from app.storage import MAX_UPLOAD_BYTES, get_upload_path, save_upload
from workers.celery_app import celery_app
from workers.tasks import audit_bill, delete_expired_uploads

SAMPLES_DIR = Path(__file__).resolve().parents[3] / "eval" / "sample_bills"



def _png_bytes(size: tuple[int, int] = (8, 8)) -> bytes:
    """A real, tiny PNG (uploads are now opened to check their size)."""
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", size, "white").save(buf, format="PNG")
    return buf.getvalue()


def _internal_id(session: Session, public_id: str) -> int:
    """Map a public bill id back to the internal integer id (test helper)."""
    return session.scalars(select(Bill.id).where(Bill.public_id == public_id)).one()

@pytest.fixture()
def test_env(tmp_path: Path) -> Generator[sessionmaker[Session], None, None]:
    """Configure in-memory SQLite, eager Celery, and tmp UPLOAD_DIR."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fks(dbapi_conn, _connection_record) -> None:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    # Seed one sample drug so matching can work in tests
    with session_factory() as s:
        s.add(
            Drug(
                brand_name="Aquasol A Capsule",
                composition="vitamin a 25000 iu",
                strength="25000 iu",
                form="capsule",
                pack_size="strip of 30 capsules",
                units_per_pack=30,
                unit_type="capsule",
                mrp=Decimal("29.73"),
                mrp_per_unit=Decimal("0.9910"),
                manufacturer="USV",
                source_version="test-v1",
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

    orig_upload_dir = settings.UPLOAD_DIR
    orig_rate = settings.RATE_LIMIT_PER_MINUTE
    orig_eager = celery_app.conf.task_always_eager

    settings.UPLOAD_DIR = str(tmp_path / "uploads")
    settings.RATE_LIMIT_PER_MINUTE = 10
    celery_app.conf.task_always_eager = True

    reset_reference_cache()
    with (
        patch("workers.tasks.SessionLocal", session_factory),
        patch("app.routers.bills.get_reference_session", side_effect=lambda: session_factory()),
    ):
        try:
            yield session_factory
        finally:
            app.dependency_overrides.clear()
            settings.UPLOAD_DIR = orig_upload_dir
            settings.RATE_LIMIT_PER_MINUTE = orig_rate
            celery_app.conf.task_always_eager = orig_eager
            engine.dispose()


def test_upload_synthetic_bill_and_get_results(test_env: sessionmaker[Session]) -> None:
    """Uploading a synthetic bill PNG runs eager audit_bill and returns done + items + flags."""
    client = TestClient(app)
    img_bytes = (SAMPLES_DIR / "bill_002.png").read_bytes()

    resp = client.post("/bills", files={"file": ("my_secret_name.png", img_bytes, "image/png")})
    assert resp.status_code == 202
    body = resp.json()
    bill_id = body["bill_id"]

    get_resp = client.get(f"/bills/{bill_id}")
    assert get_resp.status_code == 200
    data = get_resp.json()
    assert data["status"] == "done"
    assert len(data["line_items"]) >= 1
    assert isinstance(data["flags"], list)
    assert "couldnt_verify_count" in data

    with test_env() as s:
        events = s.scalars(select(JobEvent).where(JobEvent.bill_id == _internal_id(s, bill_id))).all()
        completed_stages = [e.stage for e in events if e.status == "completed"]
        assert completed_stages == ["ocr", "extracting", "matching", "checking"]


def test_upload_validation_and_rate_limit(test_env: sessionmaker[Session]) -> None:
    """Wrong file type -> 400, >10 MB -> 413, rate limit -> 429, unknown GET -> 404."""
    client = TestClient(app)

    bad_type = client.post("/bills", files={"file": ("evil.txt", b"not an image", "text/plain")})
    assert bad_type.status_code == 400

    too_big = client.post(
        "/bills",
        files={"file": ("big.png", b"\x89PNG\r\n\x1a\n" + b"0" * MAX_UPLOAD_BYTES, "image/png")},
    )
    assert too_big.status_code == 413

    assert client.get("/bills/99999").status_code == 404

    settings.RATE_LIMIT_PER_MINUTE = 2
    reset_rate_limiter()
    valid_png = _png_bytes()
    with patch("app.routers.bills.enqueue_bill_audit"):
        assert client.post("/bills", files={"file": ("a.png", valid_png, "image/png")}).status_code == 202
        assert client.post("/bills", files={"file": ("b.png", valid_png, "image/png")}).status_code == 202
        limited = client.post("/bills", files={"file": ("c.png", valid_png, "image/png")})
        assert limited.status_code == 429


def test_audit_bill_retries_and_marks_failed_with_job_event(
    test_env: sessionmaker[Session],
) -> None:
    """A stage raising an error retries and marks bill failed with a safe JobEvent error."""
    valid_png = _png_bytes()
    file_key = save_upload(valid_png)

    with test_env() as s:
        bill = Bill(
            status="queued",
            file_key=file_key,
            file_sha256="a" * 64,
            expires_at=datetime.now(UTC) + timedelta(hours=24),
        )
        s.add(bill)
        s.commit()
        bill_id = bill.id

    with patch("workers.tasks.run_ocr", side_effect=RuntimeError("ocr engine crashed")):
        audit_bill.delay(bill_id)

    with test_env() as s:
        updated = s.get(Bill, bill_id)
        assert updated is not None
        assert updated.status == "failed"
        events = s.scalars(select(JobEvent).where(JobEvent.bill_id == bill_id)).all()
        failed_events = [e for e in events if e.status == "failed"]
        assert len(failed_events) >= 1
        assert "RuntimeError: ocr engine crashed" in (failed_events[-1].error or "")
        assert "Traceback" not in (failed_events[-1].error or "")


def test_delete_expired_uploads_removes_expired_and_keeps_fresh(
    test_env: sessionmaker[Session],
) -> None:
    """delete_expired_uploads deletes expired bills + files and keeps unexpired ones."""
    fixed_now = datetime(2026, 12, 1, 12, 0, 0, tzinfo=UTC)
    png_bytes = _png_bytes()
    expired_key = save_upload(png_bytes)
    fresh_key = save_upload(png_bytes)

    with test_env() as s:
        expired_bill = Bill(
            status="done",
            file_key=expired_key,
            file_sha256="b" * 64,
            expires_at=fixed_now - timedelta(minutes=5),
        )
        expired_bill.line_items.append(
            LineItem(
                line_no=1,
                raw_text="row",
                name="row",
                qty=Decimal(1),
                unit_price=Decimal("10.00"),
                amount=Decimal("10.00"),
                confidence=0.95,
            )
        )
        expired_bill.flags.append(
            Flag(
                check="duplicate",
                severity="review",
                amount=None,
                evidence={"rule": "duplicate"},
                confidence=0.95,
                message="dup",
            )
        )
        fresh_bill = Bill(
            status="done",
            file_key=fresh_key,
            file_sha256="c" * 64,
            expires_at=fixed_now + timedelta(hours=12),
        )
        s.add_all([expired_bill, fresh_bill])
        s.commit()
        expired_id, fresh_id = expired_bill.id, fresh_bill.id

    deleted_count = delete_expired_uploads(now_iso=fixed_now.isoformat())
    assert deleted_count == 1
    assert not get_upload_path(expired_key).exists()
    assert get_upload_path(fresh_key).exists()

    with test_env() as s:
        assert s.get(Bill, expired_id) is None
        assert s.get(Bill, fresh_id) is not None
        assert s.scalars(select(LineItem)).all() == []
        assert s.scalars(select(Flag)).all() == []


def test_get_bill_localized_display(test_env: sessionmaker[Session]) -> None:
    """GET /bills/{id}?lang=en|hi|te returns flag.display in the requested language."""
    with test_env() as s:
        bill = Bill(
            status="done",
            file_key="dummy.png",
            file_sha256="d" * 64,
            expires_at=datetime.now(UTC) + timedelta(hours=24),
        )
        bill.flags.append(
            Flag(
                check="above_mrp",
                severity="overcharge",
                amount=Decimal("30.00"),
                evidence={"values_compared": {"unit_price": "70.98", "mrp": "55.98", "qty": "2"}},
                confidence=0.98,
                message="above mrp",
            )
        )
        s.add(bill)
        s.commit()
        bill_id = bill.public_id

    client = TestClient(app)
    res_en = client.get(f"/bills/{bill_id}?lang=en")
    res_hi = client.get(f"/bills/{bill_id}?lang=hi")
    res_te = client.get(f"/bills/{bill_id}?lang=te")
    assert res_en.status_code == 200
    assert res_hi.status_code == 200
    assert res_te.status_code == 200
    assert res_en.json()["flags"][0]["display"]["title"] == "Charged above MRP"
    assert res_hi.json()["flags"][0]["display"]["title"] == "MRP से अधिक शुल्क"
    assert res_te.json()["flags"][0]["display"]["title"] == "MRP కంటే ఎక్కువ వసూలు"
    assert "₹30.00" in res_hi.json()["flags"][0]["display"]["calculation"]
    assert "₹30.00" in res_te.json()["flags"][0]["display"]["calculation"]


def test_bill_links_are_unguessable(test_env: sessionmaker[Session]) -> None:
    """Uploads return random public ids; integer ids never open a bill or its complaint."""
    client = TestClient(app)
    reset_rate_limiter()
    valid_png = _png_bytes()
    with patch("app.routers.bills.enqueue_bill_audit"):
        first = client.post("/bills", files={"file": ("a.png", valid_png, "image/png")}).json()
        second = client.post("/bills", files={"file": ("b.png", valid_png, "image/png")}).json()

    ids = [first["bill_id"], second["bill_id"]]
    assert all(isinstance(i, str) and len(i) >= 22 for i in ids)
    assert ids[0] != ids[1]
    assert not any(i.isdigit() for i in ids)

    with test_env() as s:
        internal = [_internal_id(s, i) for i in ids]

    for public_id in ids:
        assert client.get(f"/bills/{public_id}").status_code == 200
    for int_id in internal:
        assert client.get(f"/bills/{int_id}").status_code == 404
        resp = client.post(f"/bills/{int_id}/complaint", json={"language": "en"})
        assert resp.status_code == 404


def test_bill_reports_outdated_ceiling_list(test_env: sessionmaker[Session]) -> None:
    """The bill response says when the loaded NPPA list is too old to accuse with."""
    from datetime import date

    from app.models import CeilingPrice

    with test_env() as s:
        s.add(
            CeilingPrice(
                formulation="paracetamol 650 mg",
                strength="650 mg",
                form="tablet",
                unit="1 Tablet",
                ceiling_price=Decimal("1.80"),
                order_no="DPCO 2013 (Updated 30.09.2020)",
                effective_date=date(2020, 9, 30),
                source_version="nppa-dpco-2020-09",
            )
        )
        bill = Bill(
            status="done",
            file_key="k",
            file_sha256="0" * 64,
            created_at=datetime.now(UTC),
            expires_at=datetime.now(UTC) + timedelta(hours=24),
        )
        s.add(bill)
        s.commit()
        public_id = bill.public_id

    reset_reference_cache()
    data = TestClient(app).get(f"/bills/{public_id}").json()

    assert data["ceiling_list_date"] == "2020-09-30"
    assert data["ceiling_list_outdated"] is True


def _pdf_bytes(pages: int, size_points: tuple[float, float] = (595, 842)) -> bytes:
    import io

    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument.new()
    for _ in range(pages):
        pdf.new_page(*size_points)
    buf = io.BytesIO()
    pdf.save(buf)
    pdf.close()
    return buf.getvalue()


def test_upload_rejects_files_that_would_exhaust_memory(test_env: sessionmaker[Session]) -> None:
    """Too many PDF pages, giant PDF pages, giant images and broken files get a 400."""
    client = TestClient(app)
    reset_rate_limiter()
    cases = {
        "six_pages.pdf": (_pdf_bytes(6), "application/pdf", "at most 5"),
        "huge_page.pdf": (_pdf_bytes(1, (14400, 14400)), "application/pdf", "too large"),
        "broken.pdf": (b"%PDF-1.7 not really a pdf", "application/pdf", "could not be opened"),
        "huge.png": (_png_bytes((7000, 7000)), "image/png", "too large"),
        "broken.png": (b"\x89PNG\r\n\x1a\n" + b"0" * 16, "image/png", "could not be opened"),
    }
    with patch("app.routers.bills.enqueue_bill_audit"):
        for name, (data, mime, phrase) in cases.items():
            resp = client.post("/bills", files={"file": (name, data, mime)})
            assert resp.status_code == 400, name
            assert phrase in resp.json()["detail"], name
            reset_rate_limiter()

        ok = client.post("/bills", files={"file": ("a4.pdf", _pdf_bytes(2), "application/pdf")})
        assert ok.status_code == 202
