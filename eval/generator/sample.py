"""Render the web app's demo bill: python -m eval.generator.sample.

The demo bill is bill_004 with a printed MRP column, so its above-MRP overcharge rests on
an MRP printed on the bill rather than a database price.
"""

from pathlib import Path

from eval.generator.generator import render_bill_from_json

SAMPLE_JSON = Path(__file__).with_name("sample_bill.json")
SAMPLE_PNG = Path(__file__).resolve().parents[2] / "frontend" / "public" / "sample-bill.png"


def main() -> None:
    render_bill_from_json(SAMPLE_JSON, SAMPLE_PNG)
    print(f"Wrote {SAMPLE_PNG}")


if __name__ == "__main__":
    main()
