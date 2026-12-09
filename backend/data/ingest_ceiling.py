"""Ingest NPPA ceiling prices (PDF orders or manual CSV) into ceiling_prices."""

import csv
import re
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
    parse_composition_and_strength,
    parse_money,
    parse_strength,
)

_BATCH_SIZE = 2000
_DATE_FORMATS = ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d.%m.%Y")
_MARKER_RE = re.compile(r"\([A-Z]\)", re.IGNORECASE)
_UPDATED_DATE_RE = re.compile(r"Updated\s*:\s*(\d{2}\.\d{2}\.\d{4})", re.IGNORECASE)
_COL_NUM_ROW_RE = re.compile(r"^\(\d+\)$")
# Layout noise in gazette dosage cells. Release type and salt names are kept: they change price.
_GLUED_FORM_RE = re.compile(r"\b(tablet|capsule|injection)(?=\d)", re.IGNORECASE)
_POWDER_FOR_RE = re.compile(r"\bpowder\s+for\s+(?=injection)", re.IGNORECASE)
_PACK_NOTE_RE = re.compile(r"\(\s*(?:pack\s+of\s+)?\d+\s*ml\s*\)|\(\s*as\s+licensed\s*\)", re.IGNORECASE)


def _clean_dosage(text: str | None) -> str | None:
    """"Tablet100mg" -> "Tablet 100mg"; drop "powder for" and pack-size notes."""
    if text is None:
        return None
    text = _PACK_NOTE_RE.sub(" ", _POWDER_FOR_RE.sub("", _GLUED_FORM_RE.sub(r"\1 ", text)))
    return clean_optional_text(text)

_FORM_KEYWORDS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\btablets?\b", re.IGNORECASE), "tablet"),
    (re.compile(r"\bcapsules?\b", re.IGNORECASE), "capsule"),
    (re.compile(r"\boral\s+liquid\b|\bsyrups?\b", re.IGNORECASE), "syrup"),
    (re.compile(r"\bsuspensions?\b", re.IGNORECASE), "suspension"),
    (re.compile(r"\binjections?\b", re.IGNORECASE), "injection"),
    (re.compile(r"\bsuppositor(?:y|ies)\b", re.IGNORECASE), "suppository"),
    (re.compile(r"\bdrops?\b", re.IGNORECASE), "drops"),
    (re.compile(r"\bcreams?\b", re.IGNORECASE), "cream"),
    (re.compile(r"\bointments?\b", re.IGNORECASE), "ointment"),
    (re.compile(r"\bgels?\b", re.IGNORECASE), "gel"),
    (re.compile(r"\binhal(?:er|ation)\b", re.IGNORECASE), "inhaler"),
    (re.compile(r"\bsolutions?\b", re.IGNORECASE), "solution"),
    (re.compile(r"\bpowders?\b", re.IGNORECASE), "powder"),
)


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


def _extract_form(text: str | None) -> str:
    if not text:
        return ""
    for pattern, form in _FORM_KEYWORDS:
        if pattern.search(text):
            return form
    return clean_optional_text(text) or ""


def _is_header_row(cells: list[str | None]) -> bool:
    joined = " ".join(normalise_text(c) for c in cells if c)
    return (
        "formulation" in joined
        or ("medicines" in joined and "ceiling" in joined)
        or ("ceiling" in joined and "price" in joined)
    )


def _is_column_number_row(cells: list[str | None]) -> bool:
    non_empty = [clean_optional_text(c) for c in cells if clean_optional_text(c)]
    return bool(non_empty) and all(_COL_NUM_ROW_RE.match(c) for c in non_empty if c)


def _detect_columns(header: list[str | None]) -> dict[str, int]:
    mapping: dict[str, int] = {}
    for idx, cell in enumerate(header):
        norm = normalise_text(cell)
        if "formulation" in norm or "medicines" in norm or "medicine" in norm:
            mapping["formulation"] = idx
        elif "dosage" in norm and "strength" in norm:
            mapping["dosage_and_strength"] = idx
        elif "strength" in norm:
            mapping["strength"] = idx
        elif "dosage" in norm or norm == "form":
            mapping["form"] = idx
        elif "unit" in norm:
            mapping["unit"] = idx
        elif "ceiling" in norm or "price" in norm:
            mapping["ceiling_price"] = idx
        elif "order" in norm or "s.o." in norm:
            mapping["order_no"] = idx
        elif "date" in norm:
            mapping["effective_date"] = idx
    return mapping


def _canonicalise_formulation_and_strength(
    raw_formulation: str,
    raw_strength: str | None,
) -> tuple[str, str]:
    clean_formulation = _MARKER_RE.sub("", raw_formulation)
    clean_strength = _MARKER_RE.sub("", raw_strength or "")

    ing_parts = [p.strip() for p in clean_formulation.split("+") if p.strip()]
    str_parts = [p.strip() for p in clean_strength.split("+") if p.strip()]

    if len(ing_parts) > 1 and len(ing_parts) == len(str_parts):
        combined = " + ".join(f"{ing} ({s})" for ing, s in zip(ing_parts, str_parts, strict=True))
    elif len(ing_parts) == 1 and str_parts:
        combined = f"{ing_parts[0]} ({str_parts[0]})"
    else:
        combined = clean_formulation

    canon_comp, canon_str = parse_composition_and_strength(
        combined, strip_dosage_words=True
    )
    if canon_comp is None:
        canon_comp = normalise_text(clean_formulation)
    if canon_str is None:
        canon_str = parse_strength(clean_strength) or normalise_text(clean_strength)
    return canon_comp, canon_str


def _iter_csv_rows(file_path: Path) -> Iterable[dict[str, Any]]:
    with file_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        yield from reader


def _iter_pdf_rows(file_path: Path) -> Iterable[dict[str, Any]]:
    col_map: dict[str, int] = {}
    default_order = "NPPA DPCO 2013"
    default_date: str | None = None

    with pdfplumber.open(file_path) as pdf:
        if pdf.pages:
            first_text = pdf.pages[0].extract_text() or ""
            m = _UPDATED_DATE_RE.search(first_text)
            if m:
                default_date = m.group(1)
                default_order = f"DPCO 2013 (Updated {default_date})"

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
                    if _is_column_number_row(raw_row):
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

                    dosage_and_str = get_cell("dosage_and_strength")
                    strength_val = get_cell("strength") or dosage_and_str
                    form_val = get_cell("form") or _extract_form(dosage_and_str)

                    yield {
                        "formulation": get_cell("formulation"),
                        "strength": strength_val,
                        "form": form_val,
                        "unit": get_cell("unit"),
                        "ceiling_price": get_cell("ceiling_price"),
                        "order_no": get_cell("order_no") or default_order,
                        "effective_date": get_cell("effective_date") or default_date,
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
            raw_formulation = clean_optional_text(raw.get("formulation"))
            if raw_formulation is None:
                summary.skip("missing_formulation")
                continue

            if clean_optional_text(raw.get("excluded_reason")):
                summary.skip("changed_by_a_later_order")
                continue

            ceiling_price = parse_money(raw.get("ceiling_price"))
            if ceiling_price is None or ceiling_price <= 0:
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

            raw_strength = _clean_dosage(clean_optional_text(raw.get("strength")))
            formulation, strength = _canonicalise_formulation_and_strength(
                raw_formulation, raw_strength
            )
            form = _extract_form(_clean_dosage(clean_optional_text(raw.get("form"))))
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
