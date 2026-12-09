"""Rule-based line-item and footer extraction from OCR rows (no LLM)."""

import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from rapidfuzz import fuzz

from data.common import parse_money
from pipeline.ocr.engine import OcrRow

_DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2}|\d{2}[-/]\d{2}[-/]\d{4})\b")
_EXPIRY_RE = re.compile(r"^(\d{2}/\d{2,4})$")
_GLUED_EXPIRY_QTY_RE = re.compile(r"^(\d{2}/\d{4})(\d+)$")
_GLUED_BATCH_EXPIRY_RE = re.compile(r"^([A-Za-z]\d{4,8})[.,]?(\d{2}/\d{4})$")
# A name that swallowed its batch and expiry: "SugarFreB4206112/2027" (batch letter may be
# misread as a digit, e.g. "84208112/2027").
_GLUED_NAME_BATCH_EXPIRY_RE = re.compile(r"^(.*?[A-Za-z)])([A-Za-z]\d{4,7})[.,]?(\d{2}/\d{4})$")
_GLUED_DIGIT_BATCH_EXPIRY_RE = re.compile(r"^(\d{5,7})[.,]?(\d{2}/\d{4})$")
# Two decimals fused by OCR: "268.80.537.60" -> "268.80" and "537.60".
_FUSED_DECIMALS_RE = re.compile(r"^(\d+\.\d{2})[.,](\d+\.\d{2})$")
# Rate and amount printed with no gap: "1500.001500.00" (only used when a qty token precedes).
_RUN_TOGETHER_DECIMALS_RE = re.compile(r"^(\d+\.\d{2})(\d+\.\d{2})$")
# An expiry with one stray leading digit, e.g. "312/2027"; only fixed when "31" is not a month.
_STRAY_DIGIT_EXPIRY_RE = re.compile(r"^\d(\d{2}/\d{4})$")
_GLUED_NAME_BATCH_RE = re.compile(r"^(.+?)([A-Z]\d{4,8})$")
_GST_PCT_RE = re.compile(r"g[s5][ty]\s*\(?\s*(\d+(?:\.\d+)?)\s*%", re.IGNORECASE)
_NUM_CLEAN_TRANS = str.maketrans({"O": "0", "o": "0", "l": "1", "I": "1", "S": "5", "s": "5"})
_NUM_TOKEN_RE = re.compile(r"^(?:rs\.?|₹)?\s*[\d,OolISs]+(?:\.[\dOolISs]+)?$", re.IGNORECASE)

_HEADER_KEYWORDS = ("qty", "rate", "price", "amount", "item", "description", "batch")
_HEADER_FUZZY_MIN = 66.0
_FOOTER_RE = re.compile(
    r"(?:\bsub\s*total\b|\bgrand\s*total\b|\bnet\s*total\b|\bdiscount\b|\bg[s5][ty]\b|^total\b)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ExtractedFooter:
    """Totals and metadata parsed from bill header/footer."""

    subtotal: Decimal | None = None
    tax_total: Decimal | None = None
    discount_total: Decimal | None = None
    bill_total: Decimal | None = None
    gst_rate: Decimal | None = None
    bill_date: date | None = None
    shop_name: str | None = None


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
    number_confidence: float | None = None
    recovered_field: str | None = None
    source: str = "rules"
    # MRP printed on the bill for this line (same unit as unit_price), when the bill has
    # both a Rate and an MRP column and the MRP was read confidently.
    mrp: Decimal | None = None
    # Units in one pack, when the bill has a Pack column.
    pack_units: int | None = None


@dataclass(frozen=True)
class ExtractionResult:
    """Output of rule-based extraction from OCR rows."""

    items: list[ExtractedLine]
    unparsed_lines: list[OcrRow]
    footer: ExtractedFooter


def parse_ocr_number(token: str) -> Decimal | None:
    """Parse a numeric-column OCR token after fixing common O/0, l/1, S/5 confusions."""
    stripped = token.strip()
    if not _NUM_TOKEN_RE.match(stripped):
        return None
    fixed = stripped.translate(_NUM_CLEAN_TRANS)
    return parse_money(fixed)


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
    """A header row names at least three columns; one-letter OCR slips ("tem", "aty") count."""
    lowered = text.lower()
    words = [w for w in re.split(r"[^a-z]+", lowered) if len(w) >= 3]
    hits = 0
    for kw in _HEADER_KEYWORDS:
        if kw in lowered or any(fuzz.ratio(kw, w) >= _HEADER_FUZZY_MIN for w in words):
            hits += 1
    return hits >= 3


def _is_footer_row(text: str) -> bool:
    return bool(_FOOTER_RE.search(text.strip()))


def _normalize_shop_name(raw: str) -> str:
    spaced = re.sub(r"\s*-\s*", " - ", raw)
    return re.sub(r"\s+", " ", spaced).strip()


def parse_footer(rows: list[OcrRow]) -> ExtractedFooter:
    """Parse subtotal, GST, discount, grand total, bill date, and shop name from OCR rows."""
    subtotal: Decimal | None = None
    tax_total: Decimal | None = None
    discount_total: Decimal | None = None
    bill_total: Decimal | None = None
    gst_rate: Decimal | None = None
    bill_date: date | None = None
    shop_name: str | None = None
    seen_header = False

    for row in rows:
        text = row.text.strip()
        lowered = text.lower()
        if _is_header_row(text):
            seen_header = True
        if (
            shop_name is None
            and not seen_header
            and len(text) >= 4
            and not _is_footer_row(text)
            and "bill no" not in lowered
            and "invoice" not in lowered
            and _DATE_RE.search(text) is None
            and any(ch.isalpha() for ch in text)
        ):
            shop_name = _normalize_shop_name(text)[:255]
        if bill_date is None and ("date" in lowered or _DATE_RE.search(text)):
            parsed_d = _parse_bill_date(text)
            if parsed_d is not None:
                bill_date = parsed_d

        if not _is_footer_row(text):
            continue

        money_match = re.search(
            r"(?:rs\.?|₹|inr)?\s*([\d,OolISs]+(?:\.[\dOolISs]+)?)\s*$",
            text,
            re.IGNORECASE,
        )
        val = parse_ocr_number(money_match.group(1)) if money_match else None

        if "subtotal" in lowered or "sub total" in lowered:
            subtotal = val
        elif "gst" in lowered or "tax" in lowered or re.search(r"\bg[s5][ty]\b", lowered):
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
        shop_name=shop_name,
    )


def _join_broken_decimals(tokens: list[str]) -> list[str]:
    """Join "215." + "46" (a space inside a decimal) back into "215.46"."""
    out: list[str] = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if re.fullmatch(r"\d+\.", tok) and i + 1 < len(tokens) and re.fullmatch(r"\d{2}", tokens[i + 1]):
            out.append(tok + tokens[i + 1])
            i += 2
            continue
        out.append(tok)
        i += 1
    return out


def _split_glued_tokens(tokens: list[str]) -> list[str]:
    out: list[str] = []
    for tok in _join_broken_decimals(tokens):
        m_stray = _STRAY_DIGIT_EXPIRY_RE.match(tok)
        if m_stray and int(tok[:2]) > 12:
            out.append(m_stray.group(1))
            continue
        m_fused = _FUSED_DECIMALS_RE.match(tok)
        if m_fused:
            out.append(m_fused.group(1))
            out.append(m_fused.group(2))
            continue
        m_name = _GLUED_NAME_BATCH_EXPIRY_RE.match(tok)
        if m_name:
            out.extend(m_name.groups())
            continue
        m_digits = _GLUED_DIGIT_BATCH_EXPIRY_RE.match(tok)
        if m_digits:
            out.extend(m_digits.groups())
            continue
        m_exp = _GLUED_EXPIRY_QTY_RE.match(tok)
        if m_exp:
            out.append(m_exp.group(1))
            out.append(m_exp.group(2))
            continue
        m_bat = _GLUED_BATCH_EXPIRY_RE.match(tok)
        if m_bat:
            out.append(m_bat.group(1))
            out.append(m_bat.group(2))
            continue
        out.append(tok)
    return out


def _recover_three_numbers(
    qty: Decimal | None,
    unit_price: Decimal | None,
    amount: Decimal | None,
) -> tuple[Decimal, Decimal, Decimal, str | None] | None:
    if qty is not None and unit_price is not None and amount is not None:
        if qty <= 0 or unit_price <= 0:
            return None
        return qty, unit_price, amount, None

    if qty is not None and unit_price is not None and amount is None:
        if qty <= 0 or unit_price <= 0:
            return None
        return qty, unit_price, (qty * unit_price).quantize(Decimal("0.01")), "amount"

    if qty is not None and amount is not None and unit_price is None:
        if qty <= 0 or amount <= 0:
            return None
        return qty, (amount / qty).quantize(Decimal("0.01")), amount, "unit_price"

    if unit_price is not None and amount is not None and qty is None:
        if unit_price <= 0 or amount <= 0:
            return None
        est_qty = (amount / unit_price).quantize(Decimal(1))
        if est_qty >= 1 and abs(est_qty * unit_price - amount) <= Decimal(1):
            return est_qty, unit_price, amount, "qty"

    return None


def _tokens_with_confidence(row: OcrRow) -> list[tuple[str, float]]:
    """Split row text into sub-tokens while preserving each token's source OcrBox confidence."""
    if not row.boxes:
        return [(tok, row.confidence) for tok in _split_glued_tokens(row.text.split())]
    pairs: list[tuple[str, float]] = []
    for box in row.boxes:
        for sub in _split_glued_tokens(box.text.split()):
            pairs.append((sub, float(box.confidence)))
    return _split_run_together_decimals(_join_broken_decimal_pairs(pairs))


def _join_broken_decimal_pairs(pairs: list[tuple[str, float]]) -> list[tuple[str, float]]:
    """Join "215." and "46" that OCR put in separate boxes (keeps the lower confidence)."""
    out: list[tuple[str, float]] = []
    i = 0
    while i < len(pairs):
        tok, conf = pairs[i]
        if (
            re.fullmatch(r"\d+\.", tok)
            and i + 1 < len(pairs)
            and re.fullmatch(r"\d{2}", pairs[i + 1][0])
        ):
            out.append((tok + pairs[i + 1][0], min(conf, pairs[i + 1][1])))
            i += 2
            continue
        out.append((tok, conf))
        i += 1
    return out


def _split_run_together_decimals(pairs: list[tuple[str, float]]) -> list[tuple[str, float]]:
    """Split "1500.001500.00" into rate and amount when a qty token sits right before it."""
    out: list[tuple[str, float]] = []
    for tok, conf in pairs:
        m_run = _RUN_TOGETHER_DECIMALS_RE.match(tok)
        if m_run and out and re.fullmatch(r"\d{1,3}", out[-1][0]):
            out.append((m_run.group(1), conf))
            out.append((m_run.group(2), conf))
        else:
            out.append((tok, conf))
    return out


def _split_glued_qty_rate(token: str, amount: Decimal | None) -> tuple[Decimal, Decimal] | None:
    """Split a token like "3116.10" into qty 3 and rate 116.10 if that reproduces the amount."""
    if amount is None or not re.fullmatch(r"\d{4,8}\.\d{2}", token):
        return None
    for cut in (1, 2):
        qty = Decimal(token[:cut])
        rate = Decimal(token[cut:])
        if qty > 0 and rate > 0 and qty * rate == amount:
            return qty, rate
    return None


def _parse_table_row(row: OcrRow, line_no: int) -> ExtractedLine | None:
    token_pairs = _tokens_with_confidence(row)
    tokens = [tok for tok, _ in token_pairs]
    if len(tokens) < 4:
        return None

    t_qty = parse_ocr_number(tokens[-3])
    t_rate = parse_ocr_number(tokens[-2])
    t_amt = parse_ocr_number(tokens[-1])
    glued = _split_glued_qty_rate(tokens[-2], t_amt)
    if t_qty is None and glued is not None:
        # "3116.10 348.30" is really qty 3, rate 116.10 (only when 3 x 116.10 == 348.30).
        tokens = [*tokens[:-2], str(glued[0]), str(glued[1]), tokens[-1]]
        t_qty, t_rate = glued
    num_conf = min(token_pairs[-3][1], token_pairs[-2][1], token_pairs[-1][1])

    recovered = _recover_three_numbers(t_qty, t_rate, t_amt)
    if recovered is None:
        return None

    qty, unit_price, amount, recovered_field = recovered
    left_tokens = tokens[:-3]
    if not left_tokens:
        return None

    if re.match(r"^\d+\.?$", left_tokens[0]):
        left_tokens = left_tokens[1:]
    if not left_tokens:
        return None

    expiry: str | None = None
    if left_tokens and _EXPIRY_RE.match(left_tokens[-1]):
        expiry = left_tokens[-1]
        left_tokens = left_tokens[:-1]

    # If an expiry token still sits inside left_tokens, a numeric column was split by OCR.
    split_numeric_after_expiry = any(_EXPIRY_RE.match(tok) for tok in left_tokens)

    batch: str | None = None
    if (
        len(left_tokens) >= 2
        and re.match(r"^[A-Za-z0-9-]{3,14}$", left_tokens[-1])
        and any(ch.isdigit() for ch in left_tokens[-1])
    ):
        batch = left_tokens[-1]
        left_tokens = left_tokens[:-1]
    elif left_tokens:
        m_nb = _GLUED_NAME_BATCH_RE.match(left_tokens[-1])
        if m_nb:
            left_tokens[-1] = m_nb.group(1)
            batch = m_nb.group(2)

    if split_numeric_after_expiry:
        # The name ran into the batch/expiry columns ("Syrup B42122 12/2027 3"): keep only the
        # words before the first expiry and drop a batch code left hanging at the end.
        cut = next(i for i, tok in enumerate(left_tokens) if _EXPIRY_RE.match(tok))
        left_tokens = left_tokens[:cut]
        if len(left_tokens) >= 2 and re.match(r"^[A-Za-z0-9-]{3,14}$", left_tokens[-1]) and any(
            ch.isdigit() for ch in left_tokens[-1]
        ):
            batch = batch or left_tokens[-1]
            left_tokens = left_tokens[:-1]

    name = " ".join(left_tokens).strip()
    if not name:
        return None

    conf = min(b.confidence for b in row.boxes) if row.boxes else row.confidence
    effective_num_conf = (
        0.0 if (recovered_field is not None or split_numeric_after_expiry) else num_conf
    )
    if recovered_field is not None:
        conf = max(0.0, round(conf - 0.10, 4))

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
        number_confidence=effective_num_conf,
        recovered_field=recovered_field,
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

    # Bills whose columns are not "... Qty Rate Amount" are read by header position instead.
    from pipeline.extraction.columns import detect_layout, parse_rows_with_layout

    layout = detect_layout(rows, header_idx)
    if layout is not None and not layout.is_standard:
        body = rows[header_idx + 1 + layout.header_rows : footer_idx]
        col_items, col_unparsed = parse_rows_with_layout(body, layout)
        return ExtractionResult(items=col_items, unparsed_lines=col_unparsed, footer=footer)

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
