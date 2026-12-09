"""Turn an NPPA annual WPI-revision gazette PDF into a reviewable ceiling-price CSV.

Usage:
    python -m data.extract_nppa_wpi --file data/raw/<notification>.pdf \
        --order "S.O. 1575(E) dated 25.03.2026" --effective 2026-04-01 \
        --out data/reference/nppa_ceiling_2026-04.csv

The CSV keeps the printed serial number and cell text so a person can check rows against the PDF.
"""

import argparse
import csv
import re
from pathlib import Path

import pdfplumber

COLUMNS = (
    "sl_no", "page", "formulation", "strength", "form", "unit", "ceiling_price",
    "order_no", "effective_date", "previous_order", "excluded_reason",
)
_SERIAL_RE = re.compile(r"\d+\.?")
_PRICE_RE = re.compile(r"\d+(\.\d+)?")
# Heading of the English table. The Hindi table printed before it repeats every row.
_ENGLISH_TABLE_HEADING = "Price Revision as per Annual Wholesale Price Index"

# Medicines whose ceiling price NPPA changed after this notification (review orders listed on
# nppa.gov.in, June to November 2026). Their figure here is out of date, so they are left without
# a ceiling price until each later order is applied.
CHANGED_SINCE: tuple[tuple[str, str], ...] = (
    (r"\bbcg\b", "revised 12-Jun-2026"),
    (r"measles", "revised 12-Jun-2026"),
    (r"tetanus.*immunoglobulin|immunoglobulin.*tetanus", "revised 12-Jun-2026"),
    (r"carboplatin|cisplatin", "revised 12-Jun-2026"),
    (r"rabies.*immunoglobulin|immunoglobulin.*rabies", "revised 10-Jul-2026"),
    (r"oxaliplatin", "revised 03-Nov-2026"),
)


def changed_since(formulation: str) -> str:
    """Why a row's price is no longer current, or an empty string."""
    for pattern, reason in CHANGED_SINCE:
        if re.search(pattern, formulation, re.IGNORECASE):
            return reason
    return ""


def parse_row(cells: list[str | None], page: int, order_no: str, effective: str) -> dict | None:
    """One table row: serial, medicine, dosage and strength, unit, price, earlier S.O., date."""
    text = [" ".join((c or "").split()) for c in cells]
    if len(text) != 7 or not _SERIAL_RE.fullmatch(text[0]) or not _PRICE_RE.fullmatch(text[4]):
        return None
    serial, medicine, dosage, unit, price, old_order, old_date = text
    if not (medicine and dosage and unit):
        return None
    return {
        "sl_no": int(serial.rstrip(".")),
        "page": page,
        "formulation": medicine,
        # The loader reads both the strength and the dosage form from this one printed cell.
        "strength": dosage,
        "form": dosage,
        "unit": unit,
        "ceiling_price": price,
        "order_no": order_no,
        "effective_date": effective,
        "previous_order": f"{old_order} {old_date}".strip(),
        "excluded_reason": changed_since(medicine),
    }


def hindi_mismatches(rows: list[dict], hindi_prices: dict[int, str]) -> list[int]:
    """Serial numbers whose price in the Hindi table differs from the English one or is absent."""
    return [row["sl_no"] for row in rows if hindi_prices.get(row["sl_no"]) != row["ceiling_price"]]


def extract(pdf_path: Path, order_no: str, effective: str) -> tuple[list[dict], list[int]]:
    """Read the English price rows and the serials the Hindi table does not confirm.

    Fails if the printed serial numbers are not complete.
    """
    rows: list[dict] = []
    hindi_prices: dict[int, str] = {}
    in_english = False
    with pdfplumber.open(pdf_path) as pdf:
        for number, page in enumerate(pdf.pages, start=1):
            in_english = in_english or _ENGLISH_TABLE_HEADING in (page.extract_text() or "")
            for table in page.extract_tables():
                for cells in table:
                    if in_english:
                        row = parse_row(cells, number, order_no, effective)
                        if row is not None:
                            rows.append(row)
                        continue
                    text = ["".join((c or "").split()) for c in cells]
                    if len(text) == 7 and _SERIAL_RE.fullmatch(text[0]) and _PRICE_RE.fullmatch(text[4]):
                        hindi_prices[int(text[0].rstrip("."))] = text[4]
    serials = [row["sl_no"] for row in rows]
    if not rows or serials != list(range(1, len(rows) + 1)):
        raise ValueError("Serial numbers are not a complete 1..N run; check the PDF layout")
    return rows, hindi_mismatches(rows, hindi_prices)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--order", required=True)
    parser.add_argument("--effective", required=True, help="YYYY-MM-DD")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    rows, unconfirmed = extract(args.file, args.order, args.effective)
    with args.out.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    held_back = sum(1 for row in rows if row["excluded_reason"])
    print(f"Wrote {len(rows)} rows to {args.out} ({held_back} held back as changed since)")
    print(f"Prices confirmed by the Hindi table: {len(rows) - len(unconfirmed)} of {len(rows)}")
    if unconfirmed:
        print(f"Check these serial numbers by hand: {unconfirmed}")


if __name__ == "__main__":
    main()
