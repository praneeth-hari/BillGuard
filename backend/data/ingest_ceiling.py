"""Ingest NPPA ceiling prices (PDF orders or manual CSV) into ceiling_prices."""

import csv
from collections.abc import Iterable
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pdfplumber
from sqlalchemy import delete, insert
from sqlalchemy.orm import Session

from app.models import CeilingPrice
from data.common import (
    IngestSummary,
    clean_optional_text,
    normalise_text,
    parse_money,
    parse_strength,
)

_BATCH_SIZE = 2000
_DATE_FORMATS = ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d.%m.%Y")


def _parse_date(value: str | None) -> date | None:
    cleaned = clean_optional_text(value)
    if cleaned is None:
        return None
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    return None


def _is_header_row(cells: list[str | None]) -> bool:
    joined = " ".join(normalise_text(c) for c in cells if c)
    return "formulation" in joined or ("ceiling" in joined and "price" in joined)


def _detect_columns(header: list[str | None]) -> dict[str, int]:
    mapping: dict[str, int] = {}
    for idx, cell in enumerate(header):
        norm = normalise_text(cell)
        if "formulation" in norm or "medicine" in norm:
            mapping["formulation"] = idx
        elif "strength" in norm:
            mapping["strength"] = idx
        elif "dosage" in norm or norm == "form":
            mapping["form"] = idx
        elif "unit" in norm:
            mapping["unit"] = idx
        elif "ceiling" in norm or "price" in norm:
            mapping["ceiling_price"] = idx
        elif "order" in norm:
            mapping["order_no"] = idx
        elif "date" in norm:
            mapping["effective_date"] = idx
    return mapping


def _iter_csv_rows(file_path: Path) -> Iterable[dict[str, Any]]:
    with file_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        yield from reader


def _iter_pdf_rows(file_path: Path) -> Iterable[dict[str, Any]]:
    col_map: dict[str, int] = {}
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for raw_row in table:
                    if not raw_row or all(not clean_optional_text(c) for c in raw_row):
                        continue
                    if _is_header_row(raw_row):
                        detected = _detect_columns(raw_row)
                        if detected:
                            col_map = detected
                        continue

                    if not col_map:
                        col_map = {
                            "formulation": 0,
                            "strength": 1,
                            "form": 2,
                            "unit": 3,
                            "ceiling_price": 4,
                            "order_no": 5,
                            "effective_date": 6,
                        }

                    def get_cell(
                        key: str,
                        row: list[str | None] = raw_row,
                        cmap: dict[str, int] = col_map,
                    ) -> str | None:
                        idx = cmap.get(key, -1)
                        if idx < 0 or idx >= len(row):
                            return None
                        return clean_optional_text(row[idx])

                    yield {
                        "formulation": get_cell("formulation"),
                        "strength": get_cell("strength"),
                        "form": get_cell("form"),
                        "unit": get_cell("unit"),
                        "ceiling_price": get_cell("ceiling_price"),
                        "order_no": get_cell("order_no"),
                        "effective_date": get_cell("effective_date"),
                    }


def ingest_ceiling(
    session: Session,
    file_path: Path,
    version: str,
) -> IngestSummary:
    """Load NPPA ceiling price rows from CSV or PDF into ceiling_prices."""
    summary = IngestSummary(source="ceiling", version=version)
    rows_iter = (
        _iter_csv_rows(file_path)
        if file_path.suffix.lower() == ".csv"
        else _iter_pdf_rows(file_path)
    )
    batch: list[dict[str, Any]] = []

    with session.begin():
        session.execute(delete(CeilingPrice).where(CeilingPrice.source_version == version))

        for raw in rows_iter:
            summary.rows_read += 1
            formulation = clean_optional_text(raw.get("formulation"))
            if formulation is None:
                summary.skip("missing_formulation")
                continue

            ceiling_price = parse_money(raw.get("ceiling_price"))
            if ceiling_price is None:
                summary.skip("missing_or_invalid_ceiling_price")
                continue

            order_no = clean_optional_text(raw.get("order_no"))
            if order_no is None:
                summary.skip("missing_order_no")
                continue

            effective_date = _parse_date(raw.get("effective_date"))
            if effective_date is None:
                summary.skip("missing_or_invalid_effective_date")
                continue

            raw_strength = clean_optional_text(raw.get("strength"))
            strength = parse_strength(raw_strength) or raw_strength or ""
            form = clean_optional_text(raw.get("form")) or ""
            unit = clean_optional_text(raw.get("unit")) or ""

            batch.append(
                {
                    "formulation": formulation[:255],
                    "strength": strength[:128],
                    "form": form[:64],
                    "unit": unit[:64],
                    "ceiling_price": ceiling_price,
                    "order_no": order_no[:128],
                    "effective_date": effective_date,
                    "source_version": version,
                }
            )
            summary.rows_loaded += 1

            if len(batch) >= _BATCH_SIZE:
                session.execute(insert(CeilingPrice), batch)
                batch.clear()

        if batch:
            session.execute(insert(CeilingPrice), batch)

    return summary
