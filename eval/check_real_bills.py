"""Run every bill in eval/real_private/ locally and print what BillGuard read and flagged.

Nothing is written to disk: the report goes to the terminal only, so real bill text never
lands in a file that could be committed. Read each printout next to the paper bill and fill
in the table in docs/real-bill-validation.md in your own notes.

    python -m eval.check_real_bills [--dir eval/real_private] [--db backend/data/raw/dev.sqlite]
"""

import argparse
from pathlib import Path

from pipeline.cli import check_bill_image
from pipeline.matching.matcher import DrugIndex
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

SUFFIXES = {".jpg", ".jpeg", ".png", ".pdf"}


def main() -> None:
    parser = argparse.ArgumentParser(description="Check real bills locally (terminal output only).")
    parser.add_argument("--dir", type=Path, default=Path("eval/real_private"))
    parser.add_argument("--db", type=Path, default=Path("backend/data/raw/dev.sqlite"))
    args = parser.parse_args()

    files = sorted(p for p in args.dir.glob("*") if p.suffix.lower() in SUFFIXES)
    if not files:
        print(f"No bills found in {args.dir}. Put blurred bill photos or PDFs there first.")
        return

    engine = create_engine(f"sqlite:///{args.db.resolve()}")
    with sessionmaker(bind=engine)() as session:
        index = DrugIndex.from_session(session)
        for number, path in enumerate(files, start=1):
            print("=" * 78)
            print(f"Bill {number}: {path.name}")
            extraction, _, flags, total = check_bill_image(path, session, index=index)
            print(f"Lines read: {len(extraction.items)}   Rows not understood: "
                  f"{len(extraction.unparsed_lines)}   Total possible overcharge: {total}")
            print("-- Lines read (compare each with the paper bill) --")
            for item in extraction.items:
                print(f"  {item.line_no:>2}. {item.name} | qty {item.qty} | rate {item.unit_price} "
                      f"| amount {item.amount} | read confidence {item.ocr_confidence:.2f}")
            if extraction.unparsed_lines:
                print("-- Rows BillGuard could not read (are these real medicine lines?) --")
                for row in extraction.unparsed_lines:
                    print(f"  ? {row.text}")
            print("-- Flags (check each overcharge yourself against the printed MRP) --")
            if not flags:
                print("  none")
            for flag in flags:
                money = f" Rs {flag.amount}" if flag.amount is not None else ""
                print(f"  [{flag.severity}] {flag.check} (line {flag.line_no}){money}: {flag.message}")
    print("=" * 78)
    print("Reminder: do not commit anything from this run or from the bill folder.")


if __name__ == "__main__":
    main()
