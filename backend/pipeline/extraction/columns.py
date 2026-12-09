"""Header-driven column reading for bills whose table is not "Item Batch Exp Qty Rate Amount".

Real bills order and name their columns in many ways: a pack size and HSN code before the
quantity, discount and tax columns before the amount, an expiry after the quantity, "MRP" or
"Price" instead of "Rate", product names wrapped over several lines. The fixed rule parser
assumes the last three numbers are qty, rate and amount, so it reads none of those.

This module reads the header row once, learns where each column sits on the page, and then
puts every OCR box into the column it sits under. It never guesses a price: a line is only
trusted when quantity x rate (or quantity x rate / pack size) reproduces the printed amount,
and any line that does not add up gets number confidence 0, which every price check treats as
"couldn't verify".
"""

import itertools
import re
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from rapidfuzz import fuzz

from pipeline.extraction.extractor import ExtractedLine, parse_ocr_number
from pipeline.matching.matcher import parse_pack_cell
from pipeline.ocr.engine import OcrBox, OcrRow

_ROLE_WORDS: dict[str, tuple[str, ...]] = {
    "name": ("item", "items", "product", "particulars", "description", "medicine", "drug"),
    "batch": ("batch", "lot"),
    "expiry": ("exp", "expiry"),
    "qty": ("qty", "quantity"),
    "rate": ("rate", "price"),
    "mrp": ("mrp",),
    "amount": ("amount", "amt", "total", "value"),
    "pack": ("pack",),
    "other": (
        "hsn", "dis", "disc", "discount", "tax", "gst", "cgst", "sgst", "igst", "cess", "vat",
        "sr", "sno", "s.no", "sl", "mfg", "mfr", "mfd", "manufacturer", "unit", "uom", "code",
        "size", "no", "#",
    ),
}
_WORD_TO_ROLE = {w: role for role, words in _ROLE_WORDS.items() for w in words}
# Words that continue a header phrase ("Rate Per Unit", "Batch No.") without starting a column.
_FILLER_WORDS = {"per", "no", "no.", "of", "rs", "rs.", "(rs.)", "(rs)", "%", "(%)", "size", "code"}
_SHORT_FUZZY = {"qty", "exp", "mrp"}

_MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
}
_TWO_PLACES = Decimal("0.01")
_MRP_MIN_CONFIDENCE = 0.80
_MANUFACTURER_RE = re.compile(r"^(mnf|mfg|mfr|manufacturer)\b", re.IGNORECASE)


@dataclass
class Column:
    """One table column learned from the header."""

    role: str | None
    x_min: float
    x_max: float
    words: list[str] = field(default_factory=list)

    @property
    def centre(self) -> float:
        return (self.x_min + self.x_max) / 2.0


@dataclass(frozen=True)
class TableLayout:
    """Columns left to right, how many header rows they came from, and whether the layout is
    the plain `... Qty Rate Amount` one the fixed parser already handles."""

    columns: list[Column]
    header_rows: int
    is_standard: bool


def _role_of(word: str) -> str | None:
    cleaned = word.lower().strip(":;,")
    if cleaned in _WORD_TO_ROLE:
        return _WORD_TO_ROLE[cleaned]
    stripped = cleaned.strip(".()")
    if stripped in _WORD_TO_ROLE:
        return _WORD_TO_ROLE[stripped]
    letters = re.sub(r"[^a-z]", "", stripped)
    if len(letters) >= 4:
        best_role, best_score = None, 0.0
        for known, role in _WORD_TO_ROLE.items():
            if len(known) >= 4:
                score = fuzz.ratio(letters, known)
                if score > best_score:
                    best_role, best_score = role, score
        if best_score >= 80.0:
            return best_role
    if len(letters) == 3:
        for known in _SHORT_FUZZY:
            if fuzz.ratio(letters, known) >= 66.0:
                return _WORD_TO_ROLE[known]
    return None


def _split_box(box: OcrBox) -> list[tuple[str, float]]:
    """Words of a box with an estimated x-centre each (characters spread evenly over the box)."""
    text = box.text
    width = max(1.0, box.x_max - box.x_min)
    length = max(1, len(text))
    out: list[tuple[str, float]] = []
    for match in re.finditer(r"\S+", text):
        centre = box.x_min + width * ((match.start() + match.end()) / 2.0) / length
        out.append((match.group(0), centre))
    return out


def _is_header_continuation(row: OcrRow) -> bool:
    """A second header line ("Size", "Code", "(Rs.)") has words but no digits."""
    text = row.text.strip()
    if not text or any(ch.isdigit() for ch in text):
        return False
    words = re.findall(r"[A-Za-z.()#%]+", text)
    return 0 < len(words) <= 8


def detect_layout(rows: list[OcrRow], header_idx: int) -> TableLayout | None:
    """Learn the columns from the header row (and up to two header continuation lines)."""
    header = rows[header_idx]
    if not header.boxes:
        return None

    columns: list[Column] = []
    for box in sorted(header.boxes, key=lambda b: b.x_min):
        words = _split_box(box)
        if not words:
            continue
        starts = [i for i, (w, _) in enumerate(words) if _role_of(w) is not None and w.lower().strip(":") not in _FILLER_WORDS]
        if not starts:
            starts = [0]
        if starts[0] != 0:
            starts.insert(0, 0)
        bounds = starts + [len(words)]
        total = max(1, len(box.text))
        for a, b in itertools.pairwise(bounds):
            group = words[a:b]
            role = _role_of(group[0][0])
            first_char = box.text.find(group[0][0])
            last_word = group[-1][0]
            last_char = box.text.rfind(last_word) + len(last_word)
            width = box.x_max - box.x_min
            x0 = box.x_min + width * first_char / total
            x1 = box.x_min + width * last_char / total
            columns.append(Column(role=role, x_min=x0, x_max=x1, words=[w for w, _ in group]))

    consumed = 0
    for follow in rows[header_idx + 1 : header_idx + 3]:
        if not _is_header_continuation(follow):
            break
        consumed += 1
        for box in follow.boxes:
            centre = (box.x_min + box.x_max) / 2.0
            nearest = min(columns, key=lambda c: abs(c.centre - centre))
            tolerance = max(60.0, 0.6 * max(nearest.x_max - nearest.x_min, box.x_max - box.x_min))
            if abs(nearest.centre - centre) <= tolerance:
                nearest.words.append(box.text)
                nearest.x_min = min(nearest.x_min, box.x_min)
                nearest.x_max = max(nearest.x_max, box.x_max)

    columns.sort(key=lambda c: c.centre)
    roles = [c.role for c in columns]
    if "qty" not in roles or "amount" not in roles:
        return None
    # If "amount" appears twice ("Dis. Amount" ... "Amount"), only the right-most is the amount.
    last_amount = max(i for i, r in enumerate(roles) if r == "amount")
    for i, column in enumerate(columns):
        if column.role == "amount" and i != last_amount:
            column.role = "other"
    roles = [c.role for c in columns]
    is_standard = roles[-3:] == ["qty", "rate", "amount"]
    return TableLayout(columns=columns, header_rows=consumed, is_standard=is_standard)


def normalise_expiry(text: str) -> str | None:
    """"Jun-2019", "4/25", "06/2027" -> "MM/YYYY"; anything else -> None."""
    cleaned = text.strip().strip(".,:;")
    match = re.fullmatch(r"(\d{1,2})\s*[/-]\s*(\d{2}|\d{4})", cleaned)
    if match:
        month, year = int(match.group(1)), match.group(2)
    else:
        match = re.fullmatch(r"([A-Za-z]{3,4})[\s./-]*(\d{2}|\d{4})", cleaned)
        if not match or match.group(1).lower() not in _MONTHS:
            return None
        month, year = _MONTHS[match.group(1).lower()], match.group(2)
    if not 1 <= month <= 12:
        return None
    full_year = int(year) + (2000 if len(year) == 2 else 0)
    return f"{month:02d}/{full_year}"


def _boundaries(columns: list[Column]) -> list[float]:
    return [(a.centre + b.centre) / 2.0 for a, b in itertools.pairwise(columns)]


def _column_index(x: float, bounds: list[float]) -> int:
    for i, bound in enumerate(bounds):
        if x < bound:
            return i
    return len(bounds)


def _cells(row: OcrRow, layout: TableLayout) -> dict[int, list[tuple[str, float]]]:
    """Put each OCR box (or, for a box spanning several columns, each word) under a column."""
    columns = layout.columns
    bounds = _boundaries(columns)
    cells: dict[int, list[tuple[str, float]]] = {}
    for box in sorted(row.boxes, key=lambda b: b.x_min):
        spanned = [i for i, c in enumerate(columns) if box.x_min <= c.centre <= box.x_max]
        words = _split_box(box)
        if len(spanned) >= 2 and len(words) >= 2:
            for word, centre in words:
                cells.setdefault(_column_index(centre, bounds), []).append((word, box.confidence))
        else:
            index = _column_index((box.x_min + box.x_max) / 2.0, bounds)
            cells.setdefault(index, []).append((box.text.strip(), box.confidence))
    return cells


def _first_number(items: list[tuple[str, float]]) -> tuple[Decimal, float] | None:
    for text, conf in items:
        for token in text.split():
            value = parse_ocr_number(token)
            if value is not None:
                return value, conf
    return None


def _pack_size(items: list[tuple[str, float]]) -> tuple[Decimal, float] | None:
    """Units in one pack from the Pack column ("10", "10's", "1x15")."""
    if not items:
        return None
    units = parse_pack_cell(" ".join(text for text, _ in items))
    return (Decimal(units), min(conf for _, conf in items)) if units else None


def _cell_text(items: list[tuple[str, float]] | None) -> str:
    return " ".join(text for text, _ in items or []).strip()


def parse_rows_with_layout(
    body_rows: list[OcrRow],
    layout: TableLayout,
) -> tuple[list[ExtractedLine], list[OcrRow]]:
    """Read table rows column by column. Returns (lines, rows that could not be read)."""
    by_role: dict[str, list[int]] = {}
    for i, column in enumerate(layout.columns):
        if column.role:
            by_role.setdefault(column.role, []).append(i)

    def role_cell(cells: dict[int, list[tuple[str, float]]], role: str) -> list[tuple[str, float]]:
        out: list[tuple[str, float]] = []
        for index in by_role.get(role, []):
            out.extend(cells.get(index, []))
        return out

    items: list[ExtractedLine] = []
    unparsed: list[OcrRow] = []
    last: dict[str, object] | None = None

    def flush() -> None:
        nonlocal last
        if last is not None:
            items.append(_finish(last, len(items) + 1))
            last = None

    for row in body_rows:
        if not row.text.strip():
            continue
        cells = _cells(row, layout)
        qty = _first_number(role_cell(cells, "qty"))
        amount = _first_number(role_cell(cells, "amount"))
        name_text = _cell_text(role_cell(cells, "name"))
        name_text = re.sub(r"^\d+\.?\s+", "", name_text)

        if qty is not None and amount is not None and name_text:
            flush()
            rate_pair = _first_number(role_cell(cells, "rate"))
            mrp_pair = _first_number(role_cell(cells, "mrp"))
            # With both columns, Rate is what was charged and MRP is the printed limit.
            # With only an MRP column, the MRP is what was charged.
            rate = rate_pair or mrp_pair
            printed_mrp = mrp_pair if rate_pair is not None else None
            pack = _pack_size(role_cell(cells, "pack"))
            expiry = None
            for text, _ in role_cell(cells, "expiry"):
                expiry = normalise_expiry(text)
            used = [c for r in ("name", "batch", "expiry", "qty", "rate", "mrp", "pack", "amount")
                    for c in role_cell(cells, r)]
            last = {
                "raw": [row.text],
                "name": [name_text],
                "batch": [_cell_text(role_cell(cells, "batch"))],
                "expiry": expiry,
                "qty": qty,
                "rate": rate,
                "mrp": printed_mrp,
                "pack": pack,
                "amount": amount,
                "ocr_conf": min((c for _, c in used), default=row.confidence),
            }
            continue

        has_numbers = qty is not None or amount is not None or _first_number(
            role_cell(cells, "rate") + role_cell(cells, "mrp")
        ) is not None
        if last is not None and not has_numbers and (name_text or role_cell(cells, "batch")):
            # A wrapped line: more of the product name, and more of a split batch code.
            if name_text and not _MANUFACTURER_RE.match(name_text):
                last["name"].append(name_text)  # type: ignore[union-attr]
            extra_batch = _cell_text(role_cell(cells, "batch"))
            if extra_batch:
                last["batch"].append(extra_batch)  # type: ignore[union-attr]
            last["raw"].append(row.text)  # type: ignore[union-attr]
            continue
        flush()
        unparsed.append(row)
    flush()
    return items, unparsed


def _money(value: Decimal) -> Decimal:
    return value.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)


def _finish(entry: dict[str, object], line_no: int) -> ExtractedLine:
    qty, qty_conf = entry["qty"]  # type: ignore[misc]
    amount, amount_conf = entry["amount"]  # type: ignore[misc]
    rate_pair = entry["rate"]
    pack_pair = entry["pack"]
    tolerance = Decimal(1)

    number_conf = min(qty_conf, amount_conf)
    recovered: str | None = None
    per_unit_of_pack = False
    if rate_pair is None:
        unit_price = _money(amount / qty) if qty > 0 else Decimal(0)
        recovered = "unit_price"
        number_conf = 0.0
    else:
        rate, rate_conf = rate_pair  # type: ignore[misc]
        number_conf = min(number_conf, rate_conf)
        pack = pack_pair[0] if pack_pair is not None else None  # type: ignore[index]
        if abs(qty * rate - amount) <= tolerance:
            unit_price = rate
        elif pack is not None and pack > 0 and abs(qty * rate / pack - amount) <= tolerance:
            unit_price = _money(rate / pack)
            per_unit_of_pack = True
        else:
            # Neither reading reproduces the printed amount: keep the numbers, trust none.
            unit_price = rate
            number_conf = 0.0

    # A printed MRP is kept only when it was read confidently and the line's numbers add up;
    # otherwise the price checks fall back to "review" or "couldn't verify".
    printed_mrp: Decimal | None = None
    mrp_pair = entry.get("mrp")
    if mrp_pair is not None and number_conf >= _MRP_MIN_CONFIDENCE:
        mrp_value, mrp_conf = mrp_pair  # type: ignore[misc]
        if mrp_conf >= _MRP_MIN_CONFIDENCE and mrp_value > 0:
            pack = pack_pair[0] if pack_pair is not None else None  # type: ignore[index]
            printed_mrp = _money(mrp_value / pack) if per_unit_of_pack and pack else mrp_value

    name = " ".join(part for part in entry["name"] if part).strip()  # type: ignore[union-attr]
    batch_parts = [b for b in entry["batch"] if b]  # type: ignore[union-attr]
    batch = "".join(batch_parts).replace(" ", "") or None
    ocr_conf = float(entry["ocr_conf"])  # type: ignore[arg-type]
    if recovered is not None:
        ocr_conf = max(0.0, round(ocr_conf - 0.10, 4))
    return ExtractedLine(
        line_no=line_no,
        raw_text=" / ".join(entry["raw"]),  # type: ignore[arg-type]
        name=name,
        batch=batch,
        expiry=entry["expiry"],  # type: ignore[arg-type]
        qty=qty,
        unit_price=unit_price,
        amount=amount,
        ocr_confidence=ocr_conf,
        number_confidence=number_conf,
        recovered_field=recovered,
        source="columns",
        mrp=printed_mrp,
        pack_units=(
            int(pack_pair[0])  # type: ignore[index]
            if pack_pair is not None and pack_pair[1] >= _MRP_MIN_CONFIDENCE  # type: ignore[index]
            else None
        ),
    )
