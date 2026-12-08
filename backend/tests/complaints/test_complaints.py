"""Tests for complaint draft templates, LLM polish guard, and POST /bills/{id}/complaint."""

from __future__ import annotations

import json
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.complaints.service import polish_english_complaint
from app.complaints.templates import ComplaintContext, OverchargeEntry, render_complaint_template
from app.db import Base, get_db
from app.main import app
from app.models import Bill, Complaint, Flag, LineItem


class FakeLlmClient:
    """Deterministic fake LLM client for testing English complaint polish."""

    def __init__(self, response: str) -> None:
        self._response = response

    def generate_json(self, prompt: str) -> str:
        return self._response


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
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

    def _override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    db = session_factory()
    try:
        yield db
    finally:
        db.close()
        app.dependency_overrides.clear()
        engine.dispose()


def _seed_done_bill(db: Session, *, with_overcharge: bool = True) -> Bill:
    now = datetime.now(UTC)
    bill = Bill(
        status="done",
        file_key="synthetic/bill.png",
        file_sha256="a" * 64,
        total_billed=Decimal("200.00"),
        total_possible_overcharge=Decimal("15.00") if with_overcharge else Decimal("0.00"),
        created_at=now,
        expires_at=now + timedelta(hours=24),
    )
    db.add(bill)
    db.flush()

    item1 = LineItem(
        bill_id=bill.id,
        line_no=1,
        raw_text="Dolo 650mg 1 45.00 45.00",
        name="Dolo 650mg",
        qty=Decimal("1.000"),
        unit_price=Decimal("45.00"),
        amount=Decimal("45.00"),
        mrp=Decimal("30.00"),
        confidence=0.95,
    )
    item2 = LineItem(
        bill_id=bill.id,
        line_no=2,
        raw_text="Azithral 500 1 110.00 110.00",
        name="Azithral 500",
        qty=Decimal("1.000"),
        unit_price=Decimal("110.00"),
        amount=Decimal("110.00"),
        confidence=0.90,
    )
    item3 = LineItem(
        bill_id=bill.id,
        line_no=3,
        raw_text="Amoxycillin 500 1 25.00 25.00",
        name="Amoxycillin 500",
        qty=Decimal("1.000"),
        unit_price=Decimal("25.00"),
        amount=Decimal("25.00"),
        confidence=0.65,
    )
    item4 = LineItem(
        bill_id=bill.id,
        line_no=4,
        raw_text="Paracetamol 500 1 20.00 20.00",
        name="Paracetamol 500",
        qty=Decimal("1.000"),
        unit_price=Decimal("20.00"),
        amount=Decimal("20.00"),
        confidence=0.96,
    )
    db.add_all([item1, item2, item3, item4])
    db.flush()

    flags = [
        Flag(
            bill_id=bill.id,
            line_item_id=item2.id,
            check="above_mrp",
            severity="review",
            amount=None,
            evidence={"match_score": 0.89},
            confidence=0.89,
            message="Fuzzy match below 0.95; please review.",
        ),
        Flag(
            bill_id=bill.id,
            line_item_id=item3.id,
            check="above_mrp",
            severity="couldnt_verify",
            amount=None,
            evidence={"ocr_confidence": 0.65},
            confidence=0.65,
            message="Low OCR confidence; could not verify.",
        ),
        Flag(
            bill_id=bill.id,
            line_item_id=item4.id,
            check="generic_saving",
            severity="info",
            amount=Decimal("12.00"),
            evidence={"generic_mrp": "8.00"},
            confidence=0.96,
            message="Cheaper Jan Aushadhi generic available.",
        ),
    ]
    if with_overcharge:
        flags.append(
            Flag(
                bill_id=bill.id,
                line_item_id=item1.id,
                check="above_mrp",
                severity="overcharge",
                amount=Decimal("15.00"),
                evidence={
                    "bill_line_text": "Dolo 650mg 1 45.00 45.00",
                    "rule": "above_mrp",
                    "values_compared": {
                        "unit_price": "45.00",
                        "mrp": "30.00",
                        "qty": "1",
                    },
                    "formula": "(unit_price - mrp) * qty",
                },
                confidence=0.95,
                message="Billed above MRP.",
            )
        )
    db.add_all(flags)
    db.commit()
    return bill


def test_complaint_en_hi_te_contain_overcharge_and_exclude_review_accusation(
    db_session: Session,
) -> None:
    bill = _seed_done_bill(db_session, with_overcharge=True)
    client = TestClient(app)

    for lang in ("en", "hi", "te"):
        resp = client.post(f"/bills/{bill.public_id}/complaint", json={"language": lang})
        assert resp.status_code == 200
        data = resp.json()
        assert data["bill_id"] == bill.public_id
        assert data["language"] == lang
        body = data["body"]

        # Exact overcharge facts present with consistent ₹ formatting (no "Rs.")
        assert "Dolo 650mg" in body
        if lang == "en":
            assert "Charged above MRP" in body
        else:
            # Evidence text follows the draft language, so the English phrase is not reused.
            assert "Charged above MRP" not in body
        assert "₹45.00" in body
        assert "₹30.00" in body
        assert "₹15.00" in body
        assert "₹200.00" in body
        assert "Rs." not in body
        if lang == "en":
            assert "Reference: MRP printed on bill. Calculation: " in body

        # Raw check codes must never appear in complaint text
        for raw_code in ("above_mrp", "ceiling_price", "arithmetic", "duplicate", "generic_saving"):
            assert raw_code not in body

        # Review and info items are never accused or included as overcharges
        assert "Azithral 500" not in body
        assert "Paracetamol 500" not in body

        # couldnt_verify appears neutrally without any amount
        assert "Amoxycillin 500" in body
        assert "12.00" not in body

        # Required placeholders, closing attachment note, and escalation guidance
        assert "[Your name]" in body
        assert "[Bill number]" in body
        assert "[Date]" in body
        assert "CC:" in body
        assert "NPPA" in body
        assert "Pharma Jan Samadhan" in body
        if lang == "en":
            assert "Attached: copy of the bill" in body
        elif lang == "hi":
            assert "संलग्न: बिल की प्रति" in body
        else:
            assert "జతపరచబడినవి: బిల్లు కాపీ" in body

    saved = db_session.scalars(select(Complaint).where(Complaint.bill_id == bill.id)).all()
    assert [c.language for c in saved] == ["en", "hi", "te"]


def test_complaint_without_overcharges_produces_clarification_draft(
    db_session: Session,
) -> None:
    bill = _seed_done_bill(db_session, with_overcharge=False)
    client = TestClient(app)

    resp = client.post(f"/bills/{bill.public_id}/complaint", json={"language": "en"})
    assert resp.status_code == 200
    body = resp.json()["body"]

    assert "itemised clarification" in body
    assert "No confirmed overcharge was identified" in body
    assert "Amoxycillin 500" in body
    assert "Azithral 500" not in body


def test_complaint_returns_409_when_not_done_and_422_on_bad_language(
    db_session: Session,
) -> None:
    now = datetime.now(UTC)
    pending_bill = Bill(
        status="extracting",
        file_key="synthetic/pending.png",
        file_sha256="b" * 64,
        created_at=now,
        expires_at=now + timedelta(hours=24),
    )
    db_session.add(pending_bill)
    db_session.commit()

    done_bill = _seed_done_bill(db_session, with_overcharge=True)
    client = TestClient(app)

    r_409 = client.post(f"/bills/{pending_bill.public_id}/complaint", json={"language": "en"})
    assert r_409.status_code == 409

    r_422 = client.post(f"/bills/{done_bill.public_id}/complaint", json={"language": "fr"})
    assert r_422.status_code == 422


def test_english_llm_polish_accepts_valid_rephrase_and_rejects_bad_edits() -> None:
    ctx = ComplaintContext(
        bill_id=1,
        total_billed=Decimal("200.00"),
        total_possible_overcharge=Decimal("15.00"),
        overcharge_items=[
            OverchargeEntry(
                item_name="Dolo 650mg",
                check="above_mrp",
                amount=Decimal("15.00"),
                label="Charged above MRP",
                summary="Unit price ₹45.00 is higher than MRP ₹30.00.",
                reference="MRP printed on bill",
                calculation="(₹45.00 − ₹30.00) × 1 = ₹15.00",
            )
        ],
        unverified_items=[],
    )
    template_body = render_complaint_template("en", ctx)

    # 1. Valid rephrase preserving all numbers, medicine name, and placeholders
    valid_polished = (
        "Date: [Date]\n"
        "To: Billing Department\n"
        "CC: [Hospital / Pharmacy Administrator]\n"
        "Bill Number: [Bill number]\n\n"
        "Dear Sir/Madam,\n"
        "Please review Bill [Bill number] (total billed: ₹200.00). "
        "Total possible overcharge is ₹15.00: Dolo 650mg was billed at ₹45.00 vs MRP ₹30.00 "
        "((₹45.00 − ₹30.00) × 1 = ₹15.00).\n"
        "If unresolved, I may contact NPPA or Pharma Jan Samadhan.\n"
        "Sincerely,\n[Your name]\n"
        "Attached: copy of the bill"
    )
    accepted = polish_english_complaint(
        template_body,
        ["Dolo 650mg"],
        FakeLlmClient(json.dumps({"body": valid_polished})),
    )
    assert accepted == valid_polished

    # 2. Rejected when an amount is altered (15.00 -> 25.00)
    altered_amount = valid_polished.replace("15.00", "25.00", 1)
    assert (
        polish_english_complaint(
            template_body,
            ["Dolo 650mg"],
            FakeLlmClient(json.dumps({"body": altered_amount})),
        )
        == template_body
    )

    # 3. Rejected when LLM invents a phone number
    invented_number = valid_polished + "\nHelpline: 1800112233"
    assert (
        polish_english_complaint(
            template_body,
            ["Dolo 650mg"],
            FakeLlmClient(json.dumps({"body": invented_number})),
        )
        == template_body
    )

    # 4. Rejected when medicine name is dropped
    dropped_med = valid_polished.replace("Dolo 650mg", "Medicine A")
    assert (
        polish_english_complaint(
            template_body,
            ["Dolo 650mg"],
            FakeLlmClient(json.dumps({"body": dropped_med})),
        )
        == template_body
    )


def test_complaint_api_accepts_firm_tone_and_rejects_unknown_tone(db_session: Session) -> None:
    bill = _seed_done_bill(db_session, with_overcharge=True)
    client = TestClient(app)

    polite = client.post(f"/bills/{bill.public_id}/complaint", json={"language": "en"}).json()["body"]
    firm_resp = client.post(
        f"/bills/{bill.public_id}/complaint", json={"language": "en", "tone": "firm"}
    )
    assert firm_resp.status_code == 200
    firm = firm_resp.json()["body"]
    assert firm != polite
    assert "District Consumer Commission" in firm
    assert "₹45.00" in firm

    bad = client.post(f"/bills/{bill.public_id}/complaint", json={"language": "en", "tone": "angry"})
    assert bad.status_code == 422
