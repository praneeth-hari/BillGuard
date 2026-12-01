"""Rule-based line-item and footer extraction from OCR rows (no LLM)."""

import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from data.common import parse_money
from pipeline.ocr.engine import OcrRow

_DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2}|\d{2}[-/]\d{2}[-/]\d{4})\b")
_EXPIRY_RE = re.compile(r"\b(\d{2}/\d{2,4})\b")
_GST_PCT_RE = re.compile(r"gst\s*\(?\s*(\d+(?:\.\d+)?)\s*%", re.IGNORECASE)
_NUM_TOKEN_RE = re.compile(r"^(?:rs\.?|₹)?\s*\d[\d,]*(?:\.\d+)?$", re.IGNORECASE)

_HEADER_KEYWORDS = ("qty", "rate", "price", "amount", "item", "description")
_FOOTER_KEYWORDS = ("subtotal", "sub total", "grand total", "net total", "total", "discount", "gst")


@dataclass(frozen=True)
class ExtractedFooter:
    """Totals and metadata parsed from bill header/footer."""

    subtotal: Decimal | None = None
    tax_total: Decimal | None = None
    discount_total: Decimal | None = None
    bill_total: Decimal | None = None
    gst_rate: Decimal | None = None
    bill_date: date | None = None


@dataclass(frozen=True)
class ExtractedLine:
    """Single parsed line item from OCR."""

    line_no: int
    raw_text: str
    name: str
    batch: str | None
    expiry: str | None
    qty: Decimal
    unit_price: Decimal
    amount: Decimal
    ocr_confidence: float


@dataclass(frozen=True)
class ExtractionResult:
    """Output of rule-based extraction from OCR rows."""

    items: list[ExtractedLine]
    unparsed_lines: list[OcrRow]
    footer: ExtractedFooter


def _parse_bill_date(text: str) -> date | None:
    match = _DATE_RE.search(text)
    if not match:
        return None
    raw = match.group(1)
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def _is_header_row(text: str) -> bool:
    lowered = text.lower()
    hits = sum(1 for kw in _HEADER_KEYWORDS if kw in lowered)
    return hits >= 3


def _is_footer_row(text: str) -> bool:
    lowered = text.lower()
    return any(kw in lowered for kw in _FOOTER_KEYWORDS)


def parse_footer(rows: list[OcrRow]) -> ExtractedFooter:
    """Parse subtotal, GST, discount, grand total, and bill date from OCR rows."""
    subtotal: Decimal | None = None
    tax_total: Decimal | None = None
    discount_total: Decimal | None = None
    bill_total: Decimal | None = None
    gst_rate: Decimal | None = None
    bill_date: date | None = None

    for row in rows:
        text = row.text
        lowered = text.lower()
        if bill_date is None and ("date" in lowered or _DATE_RE.search(text)):
            parsed_d = _parse_bill_date(text)
            if parsed_d is not None:
                bill_date = parsed_d

        if not _is_footer_row(text):
            continue

        # Extract trailing monetary value after label/colon
        money_match = re.search(
            r"(?:rs\.?|₹|inr)?\s*(\d[\d,]*(?:\.\d+)?)\s*$",
            text,
            re.IGNORECASE,
        )
        val = parse_money(money_match.group(1)) if money_match else None

        if "subtotal" in lowered or "sub total" in lowered:
            subtotal = val
        elif "gst" in lowered or "tax" in lowered:
            tax_total = val
            pct_m = _GST_PCT_RE.search(text)
            if pct_m:
                gst_rate = Decimal(pct_m.group(1)) / Decimal(100)
        elif "discount" in lowered:
            discount_total = val
        elif "grand total" in lowered or "net total" in lowered or "total" in lowered:
            bill_total = val

    return ExtractedFooter(
        subtotal=subtotal,
        tax_total=tax_total,
        discount_total=discount_total,
        bill_total=bill_total,
        gst_rate=gst_rate,
        bill_date=bill_date,
    )


def _parse_table_row(row: OcrRow, line_no: int) -> ExtractedLine | None:
    tokens = row.text.split()
    if len(tokens) < 4:
        return None

    # Trailing 3 numeric tokens: qty, unit_price, amount
    num_tokens: list[Decimal] = []
    idx = len(tokens) - 1
    while idx >= 0 and len(num_tokens) < 3:
        tok = tokens[idx]
        if _NUM_TOKEN_RE.match(tok):
            val = parse_money(tok)
            if val is not None:
                num_tokens.append(val)
                idx -= 1
                continue
        break

    if len(num_tokens) < 3:
        return None

    amount, unit_price, qty = num_tokens[0], num_tokens[1], num_tokens[2]
    if qty <= 0:
        return None

    left_tokens = tokens[: idx + 1]
    if not left_tokens:
        return None

    # Strip leading S.No (e.g. "1" or "1.")
    if re.match(r"^\d+\.?$", left_tokens[0]):
        left_tokens = left_tokens[1:]

    if not left_tokens:
        return None

    expiry: str | None = None
    if left_tokens and _EXPIRY_RE.match(left_tokens[-1]):
        expiry = left_tokens[-1]
        left_tokens = left_tokens[:-1]

    batch: str | None = None
    if (
        len(left_tokens) >= 2
        and re.match(r"^[A-Za-z0-9-]{3,14}$", left_tokens[-1])
        and any(ch.isdigit() for ch in left_tokens[-1])
    ):
        batch = left_tokens[-1]
        left_tokens = left_tokens[:-1]

    name = " ".join(left_tokens).strip()
    if not name:
        return None

    conf = min(b.confidence for b in row.boxes) if row.boxes else row.confidence
    return ExtractedLine(
        line_no=line_no,
        raw_text=row.text,
        name=name,
        batch=batch,
        expiry=expiry,
        qty=qty,
        unit_price=unit_price,
        amount=amount,
        ocr_confidence=conf,
    )


def extract_bill_from_ocr(rows: list[OcrRow]) -> ExtractionResult:
    """Extract table line items, unparsed rows, and footer from OCR rows."""
    footer = parse_footer(rows)
    header_idx: int | None = None
    footer_idx: int = len(rows)

    for idx, row in enumerate(rows):
        if header_idx is None and _is_header_row(row.text):
            header_idx = idx
        elif header_idx is not None and _is_footer_row(row.text):
            footer_idx = idx
            break

    if header_idx is None:
        return ExtractionResult(items=[], unparsed_lines=list(rows), footer=footer)

    items: list[ExtractedLine] = []
    unparsed: list[OcrRow] = []
    line_no = 1

    for row in rows[header_idx + 1 : footer_idx]:
        if not row.text.strip():
            continue
        parsed = _parse_table_row(row, line_no=line_no)
        if parsed is not None:
            items.append(parsed)
            line_no += 1
        else:
            unparsed.append(row)

    return ExtractionResult(items=items, unparsed_lines=unparsed, footer=footer)
