"""Score BillGuard on real bills you have labelled yourself, printing counts only.

Put each blurred bill in eval/real_private/ (git-ignored) with a label file beside it:
`bill_a.jpg` and `bill_a.labels.json`. A label file holds only numbers, no names:

    {
      "lines": [{"qty": "2", "unit_price": "50.00", "amount": "100.00"}],
      "real_overcharges": [{"check": "above_mrp", "line_no": 1}]
    }

`lines` is every medicine line on the paper bill, in order. `real_overcharges` is what you
verified yourself against the printed MRP or the official price (empty if the bill is fair).

    python -m eval.score_real_bills --make-labels    # writes a draft from what BillGuard read
    python -m eval.score_real_bills                   # prints the counts, nothing else

The report holds counts only, so it is safe to paste into the README or report.
"""

import argparse
import json
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

SUFFIXES = {".jpg", ".jpeg", ".png", ".pdf"}


@dataclass(frozen=True)
class BillScore:
    """Counts for one bill."""

    lines_on_bill: int
    lines_read_correctly: int
    flags_raised: int
    flags_right: int
    flags_wrong: int
    missed: int


def _money(value: Any) -> Decimal | None:
    try:
        return Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return None


def _key(qty: Any, unit_price: Any, amount: Any) -> tuple[Decimal | None, ...]:
    return (_money(qty), _money(unit_price), _money(amount))


def score_bill(
    read_lines: list[tuple[Any, Any, Any]],
    overcharges: list[tuple[str, int | None]],
    labels: dict[str, Any],
) -> BillScore:
    """Compare what BillGuard read and flagged with the labels.

    `read_lines` is (qty, unit_price, amount) per line read. `overcharges` is (check, line_no)
    for each flag with severity "overcharge". Review and "couldn't verify" are not accusations
    and are not scored here. A line counts as read correctly when its three numbers match a
    labelled line (each labelled line can be matched once).
    """
    wanted = Counter(_key(x["qty"], x["unit_price"], x["amount"]) for x in labels["lines"])
    correct = 0
    for line in read_lines:
        key = _key(*line)
        if wanted[key] > 0:
            wanted[key] -= 1
            correct += 1

    truth = Counter((x["check"], x.get("line_no")) for x in labels.get("real_overcharges", []))
    right = 0
    for flag in overcharges:
        if truth[flag] > 0:
            truth[flag] -= 1
            right += 1
    return BillScore(
        lines_on_bill=len(labels["lines"]),
        lines_read_correctly=correct,
        flags_raised=len(overcharges),
        flags_right=right,
        flags_wrong=len(overcharges) - right,
        missed=sum(truth.values()),
    )


def summarise(scores: list[BillScore]) -> str:
    """One paragraph of counts, in the form the README sentence needs."""
    lines = sum(s.lines_on_bill for s in scores)
    read = sum(s.lines_read_correctly for s in scores)
    raised = sum(s.flags_raised for s in scores)
    wrong = sum(s.flags_wrong for s in scores)
    missed = sum(s.missed for s in scores)
    share = f" ({100 * read / lines:.1f}%)" if lines else ""
    return (
        f"On {len(scores)} real bills BillGuard read {read} of {lines} lines correctly{share} "
        f"and raised {raised} overcharge flags, {wrong} of which were wrong; it missed {missed} "
        "overcharges you had verified."
    )


def _label_path(bill: Path) -> Path:
    return bill.with_suffix(".labels.json")


def main() -> None:
    """Run every labelled bill locally and print counts only."""
    from pipeline.cli import check_bill_image
    from pipeline.matching.matcher import DrugIndex
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    parser = argparse.ArgumentParser(description="Score real bills from your own labels.")
    parser.add_argument("--dir", type=Path, default=Path("eval/real_private"))
    parser.add_argument("--db", type=Path, default=Path("backend/data/raw/dev.sqlite"))
    parser.add_argument(
        "--make-labels",
        action="store_true",
        help="write a draft label file (numbers only) for each bill that has none; fix it by hand",
    )
    args = parser.parse_args()

    bills = sorted(p for p in args.dir.glob("*") if p.suffix.lower() in SUFFIXES)
    if not bills:
        print(f"No bills found in {args.dir}.")
        return

    engine = create_engine(f"sqlite:///{args.db.resolve()}")
    scores: list[BillScore] = []
    with sessionmaker(bind=engine)() as session:
        index = DrugIndex.from_session(session)
        for number, path in enumerate(bills, start=1):
            extraction, _, flags, _ = check_bill_image(path, session, index=index)
            read = [(i.qty, i.unit_price, i.amount) for i in extraction.items]
            label_file = _label_path(path)
            if args.make_labels:
                if label_file.exists():
                    print(f"Bill {number}: label file already exists, left as it is.")
                    continue
                draft = {
                    "lines": [
                        {"qty": str(q), "unit_price": str(p), "amount": str(a)} for q, p, a in read
                    ],
                    "real_overcharges": [],
                }
                label_file.write_text(json.dumps(draft, indent=2), encoding="utf-8")
                print(f"Bill {number}: draft written. Compare it with the paper bill and fix it.")
                continue
            if not label_file.exists():
                print(f"Bill {number}: no label file, skipped (run with --make-labels).")
                continue
            labels = json.loads(label_file.read_text(encoding="utf-8"))
            overcharges = [(f.check, f.line_no) for f in flags if f.severity == "overcharge"]
            score = score_bill(read, overcharges, labels)
            scores.append(score)
            print(
                f"Bill {number}: lines {score.lines_read_correctly}/{score.lines_on_bill}, "
                f"flags {score.flags_raised} (right {score.flags_right}, wrong "
                f"{score.flags_wrong}), missed {score.missed}"
            )
    if scores:
        print()
        print(summarise(scores))
        print("Do not commit anything from eval/real_private/.")


if __name__ == "__main__":
    main()
