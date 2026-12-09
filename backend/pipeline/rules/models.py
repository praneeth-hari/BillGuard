"""Immutable data models for the BillGuard rules engine."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any, Literal

Severity = Literal["overcharge", "review", "info", "couldnt_verify"]

# Evidence `source` for checks that compare the bill only with itself.
BILL_SOURCE = "bill"


@dataclass(frozen=True)
class DrugMatch:
    """Matched reference drug metadata and similarity score."""

    drug_id: str
    composition: str
    strength: str
    form: str
    match_score: float


@dataclass(frozen=True)
class LineItem:
    """Single extracted bill line item."""

    line_no: int
    raw_text: str
    name: str
    qty: Decimal
    unit_price: Decimal
    amount: Decimal
    mrp: Decimal | None
    batch: str | None
    item_date: date | None
    ocr_confidence: float
    match: DrugMatch | None = None
    number_confidence: float | None = None
    expiry: date | None = None
    # Where `mrp` came from: printed on the bill, or looked up in the medicine dataset.
    # Only a printed MRP can support a money overcharge (principle 3).
    mrp_source: Literal["bill", "dataset"] = "bill"
    mrp_source_version: str | None = None


@dataclass(frozen=True)
class CeilingPrice:
    """NPPA ceiling price for a scheduled formulation (per unit, excluding GST)."""

    formulation: str
    strength: str
    form: str
    unit: str
    ceiling_price: Decimal
    order_no: str
    effective_date: date
    source_version: str


@dataclass(frozen=True)
class GenericOption:
    """Jan Aushadhi generic equivalent pricing."""

    drug_code: str
    generic_name: str
    strength: str
    unit_price: Decimal
    source_version: str
    unit_type: str | None = None


@dataclass(frozen=True)
class BillContext:
    """Bill-level context passed into the rules engine."""

    bill_total: Decimal | None
    gst_rate: Decimal
    items: list[LineItem]
    tax_total: Decimal | None = None
    discount_total: Decimal | None = None
    as_of: date | None = None
    has_unparsed_rows: bool = False
    subtotal: Decimal | None = None


@dataclass(frozen=True)
class Flag:
    """Audit finding produced by a rules check."""

    check: str
    severity: Severity
    line_no: int | None
    amount: Decimal | None
    evidence: dict[str, Any]
    message: str

    def __post_init__(self) -> None:
        """Refuse a money amount that does not say where its reference came from."""
        if self.amount is None:
            return
        if self.severity != "overcharge":
            raise ValueError(f"{self.check}: only an overcharge may carry an amount")
        missing = {"source", "source_version", "effective_date"} - self.evidence.keys()
        if missing or not self.evidence.get("source"):
            raise ValueError(f"{self.check}: money flag lacks {sorted(missing) or ['source']}")
        # The bill has no version, and may have no readable date. An outside reference needs both.
        if self.evidence["source"] != BILL_SOURCE and not (
            self.evidence["source_version"] and self.evidence["effective_date"]
        ):
            raise ValueError(f"{self.check}: reference source needs a version and a date")
