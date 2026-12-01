"""Ingest the Indian Medicine Dataset (CSV or JSON) into the drugs table."""

import csv
import json
import re
from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import delete, insert
from sqlalchemy.orm import Session

from app.models import Drug
from data.common import (
    IngestSummary,
    clean_optional_text,
    parse_composition_and_strength,
    parse_money,
    parse_pack_size,
    parse_strength,
)

_BATCH_SIZE = 5000
_FOUR_PLACES = Decimal("0.0001")

_FORM_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\btablets?\b|\btabs?\b", re.IGNORECASE), "tablet"),
    (re.compile(r"\bcapsules?\b|\bcaps?\b", re.IGNORECASE), "capsule"),
    (re.compile(r"\bsyrups?\b", re.IGNORECASE), "syrup"),
    (re.compile(r"\binjections?\b|\binj\b", re.IGNORECASE), "injection"),
    (re.compile(r"\bsuspensions?\b|\bsusp\b", re.IGNORECASE), "suspension"),
    (re.compile(r"\bdrops?\b", re.IGNORECASE), "drops"),
    (re.compile(r"\bcreams?\b", re.IGNORECASE), "cream"),
    (re.compile(r"\bointments?\b", re.IGNORECASE), "ointment"),
    (re.compile(r"\bgels?\b", re.IGNORECASE), "gel"),
    (re.compile(r"\binhalers?\b", re.IGNORECASE), "inhaler"),
    (re.compile(r"\bsolutions?\b|\bsoln\b", re.IGNORECASE), "solution"),
    (re.compile(r"\bpowders?\b", re.IGNORECASE), "powder"),
    (re.compile(r"\bsprays?\b", re.IGNORECASE), "spray"),
    (re.compile(r"\blotions?\b", re.IGNORECASE), "lotion"),
    (re.compile(r"\bsachets?\b", re.IGNORECASE), "sachet"),
    (re.compile(r"\brespules?\b", re.IGNORECASE), "respules"),
    (re.compile(r"\bsuppositor(?:y|ies)\b", re.IGNORECASE), "suppository"),
)


def derive_form(name: str, pack_size: str | None) -> str | None:
    """Derive dosage form (tablet, capsule, syrup, etc.) from name or pack text."""
    for text in (name, pack_size or ""):
        for pattern, form in _FORM_PATTERNS:
            if pattern.search(text):
                return form
    return None


def _combine_raw_composition(row: dict[str, Any]) -> str | None:
    comp1 = clean_optional_text(row.get("short_composition1") or row.get("composition"))
    comp2 = clean_optional_text(row.get("short_composition2"))
    if comp1 and comp2:
        return f"{comp1} + {comp2}"
    if comp1:
        return comp1
    if comp2:
        return comp2
    return clean_optional_text(row.get("salt_composition"))


def _iter_rows(file_path: Path) -> Iterable[dict[str, Any]]:
    if file_path.suffix.lower() == ".json":
        with file_path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        yield from data
        return

    with file_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        yield from reader


def ingest_medicines(
    session: Session,
    file_path: Path,
    version: str,
) -> IngestSummary:
    """Load Indian medicine dataset rows into drugs for source_version."""
    summary = IngestSummary(source="medicines", version=version)
    batch: list[dict[str, Any]] = []

    with session.begin():
        session.execute(delete(Drug).where(Drug.source_version == version))

        for raw in _iter_rows(file_path):
            summary.rows_read += 1
            brand_name = clean_optional_text(raw.get("name") or raw.get("brand_name"))
            if brand_name is None:
                summary.skip("missing_brand_name")
                continue

            raw_comp = _combine_raw_composition(raw)
            composition, strength = parse_composition_and_strength(raw_comp)
            if strength is None:
                strength = parse_strength(raw.get("strength")) or parse_strength(brand_name)

            pack_size = clean_optional_text(
                raw.get("pack_size_label") or raw.get("pack_size")
            )
            units_per_pack, unit_type = parse_pack_size(pack_size)
            form = clean_optional_text(raw.get("form")) or derive_form(brand_name, pack_size)

            mrp = parse_money(raw.get("price") if "price" in raw else raw.get("mrp"))
            if mrp is not None and mrp <= Decimal(0):
                mrp = None

            mrp_per_unit = (
                (mrp / Decimal(units_per_pack)).quantize(_FOUR_PLACES, rounding=ROUND_HALF_UP)
                if mrp is not None and units_per_pack is not None
                else None
            )

            manufacturer = clean_optional_text(
                raw.get("manufacturer_name") or raw.get("manufacturer")
            )

            batch.append(
                {
                    "brand_name": brand_name[:255],
                    "composition": composition,
                    "strength": strength[:128] if strength else None,
                    "form": form[:64] if form else None,
                    "pack_size": pack_size[:64] if pack_size else None,
                    "units_per_pack": units_per_pack,
                    "unit_type": unit_type[:32] if unit_type else None,
                    "mrp": mrp,
                    "mrp_per_unit": mrp_per_unit,
                    "manufacturer": manufacturer[:255] if manufacturer else None,
                    "source_version": version,
                }
            )
            summary.rows_loaded += 1

            if len(batch) >= _BATCH_SIZE:
                session.execute(insert(Drug), batch)
                batch.clear()

        if batch:
            session.execute(insert(Drug), batch)

    return summary
