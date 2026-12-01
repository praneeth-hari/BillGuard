"""Integration tests for medicines, generics, and NPPA ceiling ingestion."""

from collections.abc import Generator
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import PageBreak, SimpleDocTemplate, Table, TableStyle
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.db import Base
from app.models import CeilingPrice, Drug, Generic
from data.ingest_ceiling import ingest_ceiling
from data.ingest_generics import ingest_generics
from data.ingest_medicines import ingest_medicines

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Create an in-memory SQLite database for ingestion tests."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _build_pdf_with_tables(pdf_path: Path, pages_of_rows: list[list[list[str]]]) -> None:
    doc = SimpleDocTemplate(str(pdf_path), pagesize=A4)
    elements: list[object] = []
    for idx, rows in enumerate(pages_of_rows):
        if idx > 0:
            elements.append(PageBreak())
        table = Table(rows)
        table.setStyle(
            TableStyle(
                [
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                ]
            )
        )
        elements.append(table)
    doc.build(elements)


def test_ingest_medicines_loads_and_is_idempotent(db_session: Session) -> None:
    """Medicines CSV loads valid rows, skips blank brand_name, and is idempotent."""
    csv_path = FIXTURES_DIR / "medicines_sample.csv"

    summary1 = ingest_medicines(db_session, csv_path, version="imd-test-v1")
    assert summary1.rows_read == 4
    assert summary1.rows_loaded == 3
    assert summary1.rows_skipped == 1
    assert summary1.skip_reasons["missing_brand_name"] == 1

    # Re-running same version replaces rather than duplicates
    summary2 = ingest_medicines(db_session, csv_path, version="imd-test-v1")
    assert summary2.rows_loaded == 3

    drugs = db_session.scalars(select(Drug).order_by(Drug.id)).all()
    assert len(drugs) == 3

    augmentin = drugs[0]
    assert augmentin.brand_name == "Augmentin 625 Duo Tablet"
    assert augmentin.composition == "amoxycillin 500 mg + clavulanic acid 125 mg"
    assert augmentin.strength == "500 mg + 125 mg"
    assert augmentin.form == "tablet"
    assert augmentin.units_per_pack == 10
    assert augmentin.unit_type == "tablet"
    assert augmentin.mrp == Decimal("223.42")
    assert augmentin.mrp_per_unit == Decimal("22.3420")
    assert augmentin.source_version == "imd-test-v1"

    dolo = drugs[1]
    assert dolo.mrp == Decimal("33.76")
    assert dolo.strength == "650 mg"

    minimal = drugs[2]
    assert minimal.brand_name == "Minimal Brand Only"
    assert minimal.composition is None
    assert minimal.mrp is None


def test_ingest_generics_pdf_handles_multipage_and_wrapped_rows(
    db_session: Session, tmp_path: Path
) -> None:
    """Generics PDF parser handles page breaks, repeated headers, and 2-line wrapped rows."""
    pdf_path = tmp_path / "pmbjp_sample.pdf"
    page1 = [
        ["Drug Code", "Generic Name", "Unit Size", "MRP"],
        ["PMBJP-001", "Paracetamol Tablets IP 500mg", "10's", "Rs. 11.00"],
        ["PMBJP-002", "Amoxycillin and Potassium", "10's", ""],
        ["", "Clavulanate Tablets 625mg", "", "45.50"],
    ]
    page2 = [
        ["Drug Code", "Generic Name", "Unit Size", "MRP"],
        ["PMBJP-003", "Atorvastatin Tablets IP 10 mg", "10's", "N/A"],
    ]
    _build_pdf_with_tables(pdf_path, [page1, page2])

    summary = ingest_generics(db_session, pdf_path, version="pmbjp-test-v1")
    assert summary.rows_read == 3
    assert summary.rows_loaded == 3
    assert summary.rows_skipped == 0

    rows = db_session.scalars(select(Generic).order_by(Generic.drug_code)).all()
    assert len(rows) == 3
    assert rows[0].drug_code == "PMBJP-001"
    assert rows[0].strength == "500 mg"
    assert rows[0].mrp == Decimal("11.0000")

    assert rows[1].drug_code == "PMBJP-002"
    assert rows[1].generic_name == "amoxycillin and potassium clavulanate 625 mg"
    assert rows[1].strength == "625 mg"
    assert rows[1].mrp == Decimal("45.5000")

    assert rows[2].drug_code == "PMBJP-003"
    assert rows[2].strength == "10 mg"
    assert rows[2].mrp is None


def test_ingest_ceiling_pdf_and_manual_csv_and_idempotency(
    db_session: Session, tmp_path: Path
) -> None:
    """Ceiling ingestor loads both NPPA PDFs and manual CSVs idempotently."""
    pdf_path = tmp_path / "nppa_sample.pdf"
    rows = [
        ["Formulation", "Strength", "Dosage Form", "Unit", "Ceiling Price", "Order No", "Date"],
        ["Metformin", "500mg", "Tablet", "1 Tablet", "1.5200", "S.O. 999(E)", "2026-04-01"],
    ]
    _build_pdf_with_tables(pdf_path, [rows])

    pdf_summary = ingest_ceiling(db_session, pdf_path, version="nppa-pdf-v1")
    assert pdf_summary.rows_loaded == 1

    csv_summary = ingest_ceiling(
        db_session,
        FIXTURES_DIR / "nppa_manual_sample.csv",
        version="nppa-csv-v1",
    )
    assert csv_summary.rows_read == 3
    assert csv_summary.rows_loaded == 2
    assert csv_summary.rows_skipped == 1
    assert csv_summary.skip_reasons["missing_formulation"] == 1

    # Re-ingest CSV version to verify idempotency
    ingest_ceiling(db_session, FIXTURES_DIR / "nppa_manual_sample.csv", version="nppa-csv-v1")

    all_rows = db_session.scalars(select(CeilingPrice).order_by(CeilingPrice.id)).all()
    assert len(all_rows) == 3
    assert all_rows[0].formulation == "metformin 500 mg"
    assert all_rows[0].ceiling_price == Decimal("1.5200")
    assert all_rows[0].effective_date == date(2026, 4, 1)
    assert all_rows[2].strength == "500 mg"
