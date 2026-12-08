"""SQLAlchemy 2.x ORM models for BillGuard."""

import secrets
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

JOB_STATES = (
    "uploaded",
    "queued",
    "ocr",
    "extracting",
    "matching",
    "checking",
    "done",
    "failed",
)


def _utc_now() -> datetime:
    return datetime.now(UTC)


def new_public_id() -> str:
    """Return an unguessable bill link token (128 bits, URL-safe)."""
    return secrets.token_urlsafe(16)


class User(Base):
    """Optional registered user account for bill history."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )

    bills: Mapped[list["Bill"]] = relationship(back_populates="user")


class Bill(Base):
    """Uploaded hospital or pharmacy bill and its audit totals."""

    __tablename__ = "bills"
    __table_args__ = (
        CheckConstraint(
            "status IN ('uploaded', 'queued', 'ocr', 'extracting', "
            "'matching', 'checking', 'done', 'failed')",
            name="ck_bills_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # The only handle given to clients; the integer id stays internal.
    public_id: Mapped[str] = mapped_column(
        String(32), unique=True, index=True, default=new_public_id, nullable=False
    )
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(32), default="uploaded", index=True, nullable=False)
    file_key: Mapped[str] = mapped_column(String(512), nullable=False)
    file_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    ocr_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_billed: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    total_possible_overcharge: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    shop_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    bill_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), index=True, nullable=False
    )

    user: Mapped[User | None] = relationship(back_populates="bills")
    line_items: Mapped[list["LineItem"]] = relationship(
        back_populates="bill", cascade="all, delete-orphan", passive_deletes=True
    )
    flags: Mapped[list["Flag"]] = relationship(
        back_populates="bill", cascade="all, delete-orphan", passive_deletes=True
    )
    complaints: Mapped[list["Complaint"]] = relationship(
        back_populates="bill", cascade="all, delete-orphan", passive_deletes=True
    )
    job_events: Mapped[list["JobEvent"]] = relationship(
        back_populates="bill", cascade="all, delete-orphan", passive_deletes=True
    )


class Drug(Base):
    """Reference brand medicine from the Indian medicine dataset."""

    __tablename__ = "drugs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    brand_name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    composition: Mapped[str | None] = mapped_column(Text, nullable=True)
    strength: Mapped[str | None] = mapped_column(String(128), nullable=True)
    form: Mapped[str | None] = mapped_column(String(64), nullable=True)
    pack_size: Mapped[str | None] = mapped_column(String(64), nullable=True)
    units_per_pack: Mapped[int | None] = mapped_column(Integer, nullable=True)
    unit_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    mrp: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    mrp_per_unit: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    manufacturer: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_version: Mapped[str] = mapped_column(String(64), nullable=False)


class LineItem(Base):
    """Extracted line item from a bill."""

    __tablename__ = "line_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bill_id: Mapped[int] = mapped_column(
        ForeignKey("bills.id", ondelete="CASCADE"), nullable=False
    )
    line_no: Mapped[int] = mapped_column(Integer, nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    qty: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    mrp: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    batch: Mapped[str | None] = mapped_column(String(64), nullable=True)
    item_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    drug_id: Mapped[int | None] = mapped_column(
        ForeignKey("drugs.id", ondelete="SET NULL"), nullable=True
    )
    match_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    bill: Mapped[Bill] = relationship(back_populates="line_items")
    drug: Mapped[Drug | None] = relationship()
    flags: Mapped[list["Flag"]] = relationship(
        back_populates="line_item", cascade="all, delete-orphan", passive_deletes=True
    )


class Flag(Base):
    """Audit flag raised on a bill or specific line item."""

    __tablename__ = "flags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bill_id: Mapped[int] = mapped_column(
        ForeignKey("bills.id", ondelete="CASCADE"), nullable=False
    )
    line_item_id: Mapped[int | None] = mapped_column(
        ForeignKey("line_items.id", ondelete="CASCADE"), nullable=True
    )
    check: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    evidence: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)

    bill: Mapped[Bill] = relationship(back_populates="flags")
    line_item: Mapped[LineItem | None] = relationship(back_populates="flags")


class CeilingPrice(Base):
    """NPPA scheduled formulation ceiling price."""

    __tablename__ = "ceiling_prices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    formulation: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    strength: Mapped[str] = mapped_column(String(128), nullable=False)
    form: Mapped[str] = mapped_column(String(64), nullable=False)
    unit: Mapped[str] = mapped_column(String(64), nullable=False)
    ceiling_price: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    order_no: Mapped[str] = mapped_column(String(128), nullable=False)
    effective_date: Mapped[date] = mapped_column(Date, nullable=False)
    source_version: Mapped[str] = mapped_column(String(64), nullable=False)


class Generic(Base):
    """Jan Aushadhi (PMBJP) generic medicine reference."""

    __tablename__ = "generics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    drug_code: Mapped[str] = mapped_column(String(64), nullable=False)
    generic_name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    strength: Mapped[str | None] = mapped_column(String(128), nullable=True)
    form: Mapped[str | None] = mapped_column(String(64), nullable=True)
    unit_size: Mapped[str | None] = mapped_column(String(64), nullable=True)
    units_per_pack: Mapped[int | None] = mapped_column(Integer, nullable=True)
    unit_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    mrp: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    mrp_per_unit: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    source_version: Mapped[str] = mapped_column(String(64), nullable=False)


class Complaint(Base):
    """Generated complaint draft for a bill."""

    __tablename__ = "complaints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bill_id: Mapped[int] = mapped_column(
        ForeignKey("bills.id", ondelete="CASCADE"), nullable=False
    )
    language: Mapped[str] = mapped_column(String(8), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )

    bill: Mapped[Bill] = relationship(back_populates="complaints")


class JobEvent(Base):
    """Audit pipeline stage execution event."""

    __tablename__ = "job_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bill_id: Mapped[int] = mapped_column(
        ForeignKey("bills.id", ondelete="CASCADE"), nullable=False
    )
    stage: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    bill: Mapped[Bill] = relationship(back_populates="job_events")
