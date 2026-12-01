"""Database ORM model tests using an in-memory SQLite database."""

from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.db import Base
from app.models import Bill, Drug, Flag, LineItem


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Create an in-memory SQLite database with foreign keys enabled."""
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fks(dbapi_conn, _connection_record) -> None:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def test_insert_and_read_bill_with_line_item_and_flag(db_session: Session) -> None:
    """Inserting a bill with a line item and flag round-trips JSON and Decimals."""
    expires = datetime.now(UTC) + timedelta(hours=24)
    bill = Bill(
        status="done",
        file_key="bills/synthetic-001.pdf",
        file_sha256="a" * 64,
        ocr_confidence=0.96,
        total_billed=Decimal("150.00"),
        total_possible_overcharge=Decimal("30.00"),
        expires_at=expires,
    )
    item = LineItem(
        bill=bill,
        line_no=1,
        raw_text="Tab Paracetamol x10 @ 15.00 MRP 12.00",
        name="Tab Paracetamol",
        qty=Decimal("10.00"),
        unit_price=Decimal("15.00"),
        amount=Decimal("150.00"),
        mrp=Decimal("12.00"),
        confidence=0.97,
    )
    evidence_payload = {
        "bill_line_text": item.raw_text,
        "rule": "above_mrp",
        "values_compared": {"unit_price": "15.00", "mrp": "12.00", "qty": "10.00"},
        "formula": "(unit_price - mrp) * qty",
    }
    Flag(
        bill=bill,
        line_item=item,
        check="above_mrp",
        severity="overcharge",
        amount=Decimal("30.00"),
        evidence=evidence_payload,
        confidence=0.97,
        message="Unit price 15.00 exceeds MRP 12.00.",
    )

    db_session.add(bill)
    db_session.commit()
    db_session.expire_all()

    loaded_bill = db_session.scalar(select(Bill).where(Bill.id == bill.id))
    assert loaded_bill is not None
    assert isinstance(loaded_bill.total_billed, Decimal)
    assert loaded_bill.total_billed == Decimal("150.00")
    assert isinstance(loaded_bill.total_possible_overcharge, Decimal)
    assert loaded_bill.total_possible_overcharge == Decimal("30.00")
    assert loaded_bill.created_at is not None

    assert len(loaded_bill.line_items) == 1
    loaded_item = loaded_bill.line_items[0]
    assert isinstance(loaded_item.unit_price, Decimal)
    assert isinstance(loaded_item.amount, Decimal)
    assert isinstance(loaded_item.mrp, Decimal)
    assert loaded_item.unit_price == Decimal("15.00")
    assert loaded_item.mrp == Decimal("12.00")

    assert len(loaded_bill.flags) == 1
    loaded_flag = loaded_bill.flags[0]
    assert isinstance(loaded_flag.amount, Decimal)
    assert loaded_flag.amount == Decimal("30.00")
    assert isinstance(loaded_flag.evidence, dict)
    assert loaded_flag.evidence == evidence_payload


def test_deleting_bill_cascades_to_line_items_and_flags(db_session: Session) -> None:
    """Deleting a bill removes its line items and flags via ON DELETE CASCADE."""
    bill = Bill(
        status="uploaded",
        file_key="bills/synthetic-002.png",
        file_sha256="b" * 64,
        expires_at=datetime.now(UTC) + timedelta(hours=24),
    )
    item = LineItem(
        bill=bill,
        line_no=1,
        raw_text="Syrup XYZ",
        name="Syrup XYZ",
        qty=Decimal(1),
        unit_price=Decimal("80.00"),
        amount=Decimal("80.00"),
        confidence=0.90,
    )
    Flag(
        bill=bill,
        line_item=item,
        check="arithmetic",
        severity="review",
        amount=None,
        evidence={"rule": "arithmetic"},
        confidence=0.90,
        message="Review total",
    )
    db_session.add(bill)
    db_session.commit()

    db_session.delete(bill)
    db_session.commit()

    assert db_session.scalars(select(Bill)).all() == []
    assert db_session.scalars(select(LineItem)).all() == []
    assert db_session.scalars(select(Flag)).all() == []


def test_bill_status_rejects_invalid_state(db_session: Session) -> None:
    """bills.status check constraint rejects states outside docs/design.md section 7."""
    bill = Bill(
        status="invalid_state",
        file_key="bills/synthetic-003.png",
        file_sha256="c" * 64,
        expires_at=datetime.now(UTC) + timedelta(hours=24),
    )
    db_session.add(bill)

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_insert_drug_with_only_required_fields(db_session: Session) -> None:
    """A Drug can be inserted with only brand_name and source_version."""
    drug = Drug(brand_name="Dolo 650", source_version="imd-2026-01")
    db_session.add(drug)
    db_session.commit()
    db_session.expire_all()

    loaded = db_session.scalar(select(Drug).where(Drug.id == drug.id))
    assert loaded is not None
    assert loaded.brand_name == "Dolo 650"
    assert loaded.source_version == "imd-2026-01"
    assert loaded.composition is None
    assert loaded.strength is None
    assert loaded.form is None
    assert loaded.pack_size is None
    assert loaded.mrp is None
    assert loaded.manufacturer is None
