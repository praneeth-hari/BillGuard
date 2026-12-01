"""Run OCR + extraction + rules evaluation on generated bill images."""

import argparse
import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from pipeline.cli import check_bill_image
from pipeline.matching.matcher import DrugIndex, normalise_bill_drug_name


def run_evaluation(
    bills_dir: Path,
    db_path: Path,
    out_md: Path,
) -> str:
    """Evaluate check-image on all bill_*.png files in bills_dir and write results to out_md."""
    engine = create_engine(f"sqlite:///{db_path.resolve()}")
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    bill_jsons = sorted(bills_dir.glob("bill_*.json"))
    total_gt_lines = 0
    correct_extracted_lines = 0

    # diff -> check -> Counter(planted, caught, missed, false_alarms)
    stats: dict[str, dict[str, Counter[str]]] = defaultdict(lambda: defaultdict(Counter))
    bill_scores: list[tuple[float, str, str, list[str]]] = []

    with session_factory() as session:
        index = DrugIndex.from_session(session)

        for json_path in bill_jsons:
            png_path = json_path.with_suffix(".png")
            gt = json.loads(json_path.read_text(encoding="utf-8"))
            diff = gt["difficulty"]
            gt_items = gt["items"]

            extraction, _, flags, _ = check_bill_image(png_path, session, index=index)

            # Line extraction accuracy: match by position
            bill_line_hits = 0
            for idx, gt_item in enumerate(gt_items):
                total_gt_lines += 1
                if idx < len(extraction.items):
                    ext = extraction.items[idx]
                    name_ok = normalise_bill_drug_name(ext.name) == normalise_bill_drug_name(
                        gt_item["name"][:32]
                    ) or normalise_bill_drug_name(gt_item["name"]).startswith(
                        normalise_bill_drug_name(ext.name)
                    )
                    qty_ok = ext.qty == Decimal(str(gt_item["qty"]))
                    rate_ok = ext.unit_price == Decimal(str(gt_item["unit_price"]))
                    amt_ok = ext.amount == Decimal(str(gt_item["amount"]))
                    if name_ok and qty_ok and rate_ok and amt_ok:
                        correct_extracted_lines += 1
                        bill_line_hits += 1

            planted = {(e["check"], e["line_no"]) for e in gt["planted_errors"]}
            found = {(f.check, f.line_no) for f in flags if f.severity in ("overcharge", "review")}

            reasons: list[str] = []
            if len(extraction.items) != len(gt_items):
                reasons.append(
                    f"extracted {len(extraction.items)}/{len(gt_items)} lines "
                    f"(unparsed={len(extraction.unparsed_lines)})"
                )
            elif bill_line_hits < len(gt_items):
                reasons.append(f"field mismatch on {len(gt_items) - bill_line_hits} line(s)")

            for chk, ln in planted:
                stats[diff][chk]["planted"] += 1
                if (chk, ln) in found:
                    stats[diff][chk]["caught"] += 1
                else:
                    stats[diff][chk]["missed"] += 1
                    reasons.append(f"missed {chk} (line {ln})")

            for chk, ln in found:
                if (chk, ln) not in planted:
                    stats[diff][chk]["false_alarms"] += 1
                    reasons.append(f"false alarm {chk} (line {ln})")

            line_acc = bill_line_hits / max(1, len(gt_items))
            penalty = sum(1 for r in reasons if "missed" in r or "false alarm" in r)
            bill_scores.append((line_acc - 0.5 * penalty, json_path.name, diff, reasons))

    engine.dispose()

    ext_pct = (correct_extracted_lines / total_gt_lines * 100.0) if total_gt_lines else 0.0
    md_lines = [
        "# BillGuard Image Evaluation Results",
        "",
        f"- **Bills evaluated:** {len(bill_jsons)}",
        f"- **Extraction accuracy:** {correct_extracted_lines}/{total_gt_lines} ({ext_pct:.1f}%)",
        "",
        "## Per-Check Accuracy by Difficulty",
        "",
        "| Difficulty | Check | Planted | Caught | Missed | False Alarms |",
        "|---|---|---:|---:|---:|---:|",
    ]

    for diff in ("clean", "phone_photo", "poor_scan"):
        for chk in sorted(stats[diff]):
            c = stats[diff][chk]
            md_lines.append(
                f"| {diff} | {chk} | {c['planted']} | {c['caught']} | "
                f"{c['missed']} | {c['false_alarms']} |"
            )

    bill_scores.sort(key=lambda x: x[0])
    md_lines.extend(["", "## 3 Worst-Performing Bills", ""])
    for _, fname, diff, reasons in bill_scores[:3]:
        reason_str = "; ".join(reasons) if reasons else "all lines and checks passed"
        md_lines.append(f"- **{fname}** ({diff}): {reason_str}")

    report = "\n".join(md_lines) + "\n"
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(report, encoding="utf-8")
    return report


def main() -> None:
    """CLI entry point for running the evaluation."""
    parser = argparse.ArgumentParser(description="Evaluate BillGuard image pipeline.")
    parser.add_argument("--bills", type=Path, default=Path("eval/sample_bills"))
    parser.add_argument("--db", type=Path, default=Path("backend/data/raw/dev.sqlite"))
    parser.add_argument("--out", type=Path, default=Path("eval/results/latest.md"))
    args = parser.parse_args()
    print(run_evaluation(args.bills, args.db, args.out))


if __name__ == "__main__":
    main()
