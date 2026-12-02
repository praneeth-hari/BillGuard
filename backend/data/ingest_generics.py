"""Ingest Jan Aushadhi (PMBJP) product list (PDF or CSV) into the generics table."""

import csv
import re
from decimal import ROUND_HALF_UP, Decimal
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
    parse_pack_size,
    parse_strength,
)

_BATCH_SIZE = 2000
_FOUR_PLACES = Decimal("0.0001")

_BASE_FORM_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\btablets?\b|\btabs?\b", re.IGNORECASE), "tablet"),
    (re.compile(r"\bcapsules?\b|\bcaps?\b", re.IGNORECASE), "capsule"),
    (re.compile(r"\binjections?\b|\binj\b", re.IGNORECASE), "injection"),
    (re.compile(r"\bsyrups?\b", re.IGNORECASE), "syrup"),
    (re.compile(r"\bsuspensions?\b", re.IGNORECASE), "suspension"),
    (re.compile(r"\bdrops?\b", re.IGNORECASE), "drops"),
    (re.compile(r"\bgels?\b", re.IGNORECASE), "gel"),
    (re.compile(r"\bcreams?\b", re.IGNORECASE), "cream"),
    (re.compile(r"\bointments?\b", re.IGNORECASE), "ointment"),
    (re.compile(r"\bsolutions?\b", re.IGNORECASE), "solution"),
    (re.compile(r"\bpowders?\b", re.IGNORECASE), "powder"),
    (re.compile(r"\binhalers?\b", re.IGNORECASE), "inhaler"),
    (re.compile(r"\bsprays?\b", re.IGNORECASE), "spray"),
    (re.compile(r"\blotions?\b", re.IGNORECASE), "lotion"),
    (re.compile(r"\bsuppositor(?:y|ies)\b", re.IGNORECASE), "suppository"),
    (re.compile(r"\brespules?\b", re.IGNORECASE), "respule"),
    (re.compile(r"\bsachets?\b", re.IGNORECASE), "sachet"),
    (re.compile(r"\bmouthwash(?:es)?\b", re.IGNORECASE), "mouthwash"),
)

_RELEASE_MODIFIERS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bgastro[- ]?resistant\b", re.IGNORECASE), "gastro-resistant"),
    (re.compile(r"\bprolonged[- ]?release\b", re.IGNORECASE), "prolonged-release"),
    (re.compile(r"\bsustained[- ]?release\b", re.IGNORECASE), "sustained-release"),
    (re.compile(r"\bextended[- ]?release\b", re.IGNORECASE), "extended-release"),
    (re.compile(r"\bmodified[- ]?release\b", re.IGNORECASE), "modified-release"),
    (re.compile(r"\bcontrolled[- ]?release\b", re.IGNORECASE), "controlled-release"),
    (re.compile(r"\benteric[- ]?coated\b", re.IGNORECASE), "enteric-coated"),
    (re.compile(r"\bfilm[- ]?coated\b", re.IGNORECASE), "film-coated"),
    (re.compile(r"\bdispersible\b", re.IGNORECASE), "dispersible"),
    (re.compile(r"\bchewable\b", re.IGNORECASE), "chewable"),
    (re.compile(r"\beffervescent\b", re.IGNORECASE), "effervescent"),
    (re.compile(r"\bsugar[- ]?free\b", re.IGNORECASE), "sugar-free"),
)

_PHARMACOPOEIA_RE = re.compile(r"\b(?:i\.?p\.?|b\.?p\.?|u\.?s\.?p\.?)\b", re.IGNORECASE)
_WW_WV_RE = re.compile(r"\b(?:w/w|w/v|v/v|v/w)\b", re.IGNORECASE)
_PER_UNIT_RE = re.compile(
    r"(\d+(?:\.\d+)?\s*(?:mcg|µg|ug|mg|gms?|g|ml|l|iu|%))\s+per\s+(\d+(?:\.\d+)?\s*)?(ml|l|g|gm)\b",
    re.IGNORECASE,
)
_STRAY_PER_RE = re.compile(r"\bper\s+(?:ml|l|g|gm)\b", re.IGNORECASE)
_COUNT_PACK_RE = re.compile(r"^(\d+)\s*'?\s*s$", re.IGNORECASE)
_MULT_COUNT_RE = re.compile(r"^(\d+)\s*[x*]\s*(\d+)\s*'?\s*s$", re.IGNORECASE)
_FORM_TO_COUNT_UNIT: dict[str, str] = {
    "tablet": "tablet",
    "capsule": "capsule",
    "suppository": "suppository",
    "respule": "respule",
    "sachet": "sachet",
}


def parse_generic_name_and_form(raw_name: str) -> tuple[str, str | None, str | None]:
    """Extract canonical composition, strength, and form from a Jan Aushadhi name."""
    cleaned = " ".join(raw_name.strip().split())

    base_form: str | None = None
    for pat, label in _BASE_FORM_PATTERNS:
        if pat.search(cleaned):
            base_form = label
            cleaned = pat.sub(" ", cleaned)
            break
    # Strip any remaining dosage form words
    for pat, _ in _BASE_FORM_PATTERNS:
        cleaned = pat.sub(" ", cleaned)

    modifiers: list[str] = []
    for pat, mod_label in _RELEASE_MODIFIERS:
        if pat.search(cleaned):
            modifiers.append(mod_label)
            cleaned = pat.sub(" ", cleaned)

    cleaned = _PHARMACOPOEIA_RE.sub(" ", cleaned)
    cleaned = _WW_WV_RE.sub(" ", cleaned)
    cleaned = _PER_UNIT_RE.sub(
        lambda m: f"{m.group(1).strip()}/{(m.group(2) or '').strip()}{m.group(3).lower()}",
        cleaned,
    )
    cleaned = _STRAY_PER_RE.sub(" ", cleaned)

    form: str | None = None
    if base_form is not None:
        form = f"{base_form} ({', '.join(modifiers)})" if modifiers else base_form
    elif modifiers:
        form = ", ".join(modifiers)

    # Normalise ingredient separators (" and ", ",", "&") into "+" for parse_composition_and_strength
    sep_norm = re.sub(r"\s*,\s*|\s+\band\b\s+|\s*&\s*", " + ", cleaned, flags=re.IGNORECASE)
    canonical_name, strength = parse_composition_and_strength(sep_norm, strip_dosage_words=True)
    if strength is None:
        strength = parse_strength(sep_norm)
    final_name = _dedup_ingredient_words(canonical_name or normalise_text(cleaned))
    return final_name, strength, form


def _dedup_ingredient_words(name: str) -> str:
    """Remove repeated ingredient words (e.g. 'diclofenac diclofenac diethylamine 1.16%')."""
    parts = [p.strip() for p in name.split("+") if p.strip()]
    cleaned_parts: list[str] = []
    for part in parts:
        seen_words: set[str] = set()
        kept: list[str] = []
        for tok in part.split():
            if tok.isalpha() and len(tok) >= 3:
                if tok in seen_words:
                    continue
                seen_words.add(tok)
            kept.append(tok)
        cleaned_parts.append(" ".join(kept))
    return " + ".join(cleaned_parts)


def parse_generic_unit_size(
    unit_size: str | None,
    form: str | None,
) -> tuple[int | None, str | None]:
    """Parse unit_size ('10\\'s', '15 g', '3 ml', '1 vial') into (units_per_pack, unit_type)."""
    cleaned = clean_optional_text(unit_size)
    if cleaned is None:
        return None, None

    base_form = form.split(" (", 1)[0].strip() if form else None

    m_mult = _MULT_COUNT_RE.match(cleaned)
    if m_mult:
        qty = int(m_mult.group(1)) * int(m_mult.group(2))
        unit_type = _FORM_TO_COUNT_UNIT.get(base_form or "", "unit")
        return (qty, unit_type) if qty > 0 else (None, None)

    m_count = _COUNT_PACK_RE.match(cleaned)
    if m_count:
        qty = int(m_count.group(1))
        unit_type = _FORM_TO_COUNT_UNIT.get(base_form or "", "unit")
        return (qty, unit_type) if qty > 0 else (None, None)

    qty, unit_type = parse_pack_size(cleaned)
    if qty is None:
        return None, None
    if unit_type is None and base_form:
        unit_type = _FORM_TO_COUNT_UNIT.get(base_form)
    if unit_type is None:
        return None, None
    return qty, unit_type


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


def _extract_csv_rows(file_path: Path) -> list[dict[str, str | None]]:
    records: list[dict[str, str | None]] = []
    with file_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader, None)
        if not header:
            return records
        col_map = _detect_columns(list(header))
        for raw_row in reader:
            if not raw_row or all(not clean_optional_text(c) for c in raw_row):
                continue

            def get_cell(
                key: str,
                row: list[str] = raw_row,
                cmap: dict[str, int] = col_map,
            ) -> str | None:
                idx = cmap.get(key, -1)
                if idx < 0 or idx >= len(row):
                    return None
                return clean_optional_text(row[idx])

            records.append(
                {
                    "drug_code": get_cell("drug_code"),
                    "generic_name": get_cell("generic_name"),
                    "unit_size": get_cell("unit_size"),
                    "mrp": get_cell("mrp"),
                }
            )
    return records


def ingest_generics(
    session: Session,
    file_path: Path,
    version: str,
) -> IngestSummary:
    """Load Jan Aushadhi PDF or CSV rows into generics for source_version."""
    summary = IngestSummary(source="generics", version=version)
    batch: list[dict[str, Any]] = []
    rows = (
        _extract_csv_rows(file_path)
        if file_path.suffix.lower() == ".csv"
        else _extract_pdf_rows(file_path)
    )

    with session.begin():
        session.execute(delete(Generic).where(Generic.source_version == version))

        for raw in rows:
            summary.rows_read += 1
            drug_code = clean_optional_text(raw.get("drug_code"))
            generic_name = clean_optional_text(raw.get("generic_name"))
            if drug_code is None:
                summary.skip("missing_drug_code")
                continue
            if generic_name is None:
                summary.skip("missing_generic_name")
                continue

            mrp = parse_money(raw.get("mrp"))
            if mrp is None or mrp <= 0:
                summary.skip("mrp_zero_or_blank")
                continue

            canonical_name, strength, form = parse_generic_name_and_form(generic_name)
            unit_size = clean_optional_text(raw.get("unit_size"))
            units_per_pack, unit_type = parse_generic_unit_size(unit_size, form)
            mrp_per_unit = (
                (mrp / Decimal(units_per_pack)).quantize(_FOUR_PLACES, rounding=ROUND_HALF_UP)
                if units_per_pack is not None and units_per_pack > 0
                else None
            )

            batch.append(
                {
                    "drug_code": drug_code[:64],
                    "generic_name": canonical_name[:255],
                    "strength": strength[:128] if strength else None,
                    "form": form[:64] if form else None,
                    "unit_size": unit_size[:64] if unit_size else None,
                    "units_per_pack": units_per_pack,
                    "unit_type": unit_type[:32] if unit_type else None,
                    "mrp": mrp,
                    "mrp_per_unit": mrp_per_unit,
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
