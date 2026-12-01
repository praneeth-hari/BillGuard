"""Ingest Jan Aushadhi (PMBJP) product list PDF into the generics table."""

from pathlib import Path
from typing import Any

import pdfplumber
from sqlalchemy import delete, insert
from sqlalchemy.orm import Session

from app.models import Generic
from data.common import (
    IngestSummary,
    clean_optional_text,
    normalise_text,
    parse_composition_and_strength,
    parse_money,
    parse_strength,
)

_BATCH_SIZE = 2000


def _is_header_row(cells: list[str | None]) -> bool:
    joined = " ".join(normalise_text(c) for c in cells if c)
    return "drug code" in joined or ("generic" in joined and "name" in joined)


def _detect_columns(header: list[str | None]) -> dict[str, int]:
    mapping: dict[str, int] = {}
    for idx, cell in enumerate(header):
        norm = normalise_text(cell)
        if "drug code" in norm or norm == "code":
            mapping["drug_code"] = idx
        elif "generic" in norm or "medicine" in norm or "product" in norm:
            mapping["generic_name"] = idx
        elif "unit" in norm or "pack" in norm or "size" in norm:
            mapping["unit_size"] = idx
        elif "mrp" in norm or "price" in norm:
            mapping["mrp"] = idx
    return mapping


def _extract_pdf_rows(file_path: Path) -> list[dict[str, str | None]]:
    records: list[dict[str, str | None]] = []
    col_map: dict[str, int] = {}
    pending: dict[str, str | None] | None = None

    def flush_pending() -> None:
        nonlocal pending
        if pending is not None:
            records.append(pending)
            pending = None

    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for raw_row in table:
                    if not raw_row or len(raw_row) < 2:
                        continue
                    if all(not clean_optional_text(c) for c in raw_row):
                        continue

                    if _is_header_row(raw_row):
                        detected = _detect_columns(raw_row)
                        if detected:
                            col_map = detected
                        continue

                    # Default positional layout: [drug_code, generic_name, unit_size, mrp]
                    # or with leading Sr. No.: [sr_no, drug_code, generic_name, unit_size, mrp]
                    if not col_map:
                        offset = 1 if len(raw_row) >= 5 else 0
                        col_map = {
                            "drug_code": offset,
                            "generic_name": offset + 1,
                            "unit_size": offset + 2,
                            "mrp": offset + 3 if len(raw_row) > offset + 3 else -1,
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

                    drug_code = get_cell("drug_code")
                    generic_name = get_cell("generic_name")
                    unit_size = get_cell("unit_size")
                    mrp_text = get_cell("mrp")

                    # Continuation line wrapped onto a second row (no drug_code)
                    if drug_code is None and pending is not None:
                        if generic_name:
                            prev = pending["generic_name"] or ""
                            pending["generic_name"] = f"{prev} {generic_name}".strip()
                        if unit_size and not pending["unit_size"]:
                            pending["unit_size"] = unit_size
                        if mrp_text and not pending["mrp"]:
                            pending["mrp"] = mrp_text
                        continue

                    flush_pending()
                    pending = {
                        "drug_code": drug_code,
                        "generic_name": generic_name,
                        "unit_size": unit_size,
                        "mrp": mrp_text,
                    }

    flush_pending()
    return records


def ingest_generics(
    session: Session,
    file_path: Path,
    version: str,
) -> IngestSummary:
    """Load Jan Aushadhi PDF rows into generics for source_version."""
    summary = IngestSummary(source="generics", version=version)
    batch: list[dict[str, Any]] = []

    with session.begin():
        session.execute(delete(Generic).where(Generic.source_version == version))

        for raw in _extract_pdf_rows(file_path):
            summary.rows_read += 1
            drug_code = clean_optional_text(raw.get("drug_code"))
            generic_name = clean_optional_text(raw.get("generic_name"))
            if drug_code is None:
                summary.skip("missing_drug_code")
                continue
            if generic_name is None:
                summary.skip("missing_generic_name")
                continue

            canonical_name, strength = parse_composition_and_strength(
                generic_name, strip_dosage_words=True
            )
            if strength is None:
                strength = parse_strength(generic_name)
            unit_size = clean_optional_text(raw.get("unit_size"))
            mrp = parse_money(raw.get("mrp"))

            batch.append(
                {
                    "drug_code": drug_code[:64],
                    "generic_name": (canonical_name or normalise_text(generic_name))[:255],
                    "strength": strength[:128] if strength else None,
                    "unit_size": unit_size[:64] if unit_size else None,
                    "mrp": mrp,
                    "source_version": version,
                }
            )
            summary.rows_loaded += 1

            if len(batch) >= _BATCH_SIZE:
                session.execute(insert(Generic), batch)
                batch.clear()

        if batch:
            session.execute(insert(Generic), batch)

    return summary
