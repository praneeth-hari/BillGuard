"""Run OCR + extraction + rules evaluation on generated bill images."""

import argparse
import json
import time
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

from rapidfuzz import fuzz
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from pipeline.cli import check_bill_image
from pipeline.extraction.extractor import ExtractedLine
from pipeline.matching.matcher import DrugIndex, normalise_bill_drug_name
from pipeline.ocr.engine import PreprocessMode


def _align_lines(
    gt_items: list[dict],
    ext_items: list[ExtractedLine],
) -> dict[int, ExtractedLine]:
    """Greedy 1-to-1 alignment by (name, qty, amount, line order)."""
    candidates: list[tuple[float, int, int]] = []
    for gt_idx, gt_item in enumerate(gt_items, start=1):
        gt_norm = normalise_bill_drug_name(gt_item["name"])
        gt_qty = Decimal(str(gt_item["qty"]))
        gt_amt = Decimal(str(gt_item["amount"]))
        for ext_idx, ext_item in enumerate(ext_items):
            ext_norm = normalise_bill_drug_name(ext_item.name)
            name_score = fuzz.token_sort_ratio(gt_norm, ext_norm)
            if name_score < 50.0:
                continue
            qty_bonus = 20.0 if ext_item.qty == gt_qty else 0.0
            amt_bonus = 20.0 if ext_item.amount == gt_amt else 0.0
            order_penalty = 0.5 * abs(gt_idx - ext_item.line_no)
            total_score = name_score + qty_bonus + amt_bonus - order_penalty
            candidates.append((total_score, gt_idx, ext_idx))

    candidates.sort(reverse=True)
    aligned: dict[int, ExtractedLine] = {}
    used_ext: set[int] = set()
    for _, gt_idx, ext_idx in candidates:
        if gt_idx in aligned or ext_idx in used_ext:
            continue
        aligned[gt_idx] = ext_items[ext_idx]
        used_ext.add(ext_idx)
    return aligned


def run_evaluation(
    bills_dir: Path,
    db_path: Path,
    out_md: Path,
    use_llm_fallback: bool = False,
    preprocess: bool = True,
    preprocess_mode: PreprocessMode | None = None,
) -> str:
    """Evaluate check-image on all bill_*.png files in bills_dir and write results to out_md."""
    engine = create_engine(f"sqlite:///{db_path.resolve()}")
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    bill_jsons = sorted(bills_dir.glob("bill_*.json"))
    ext_totals: dict[str, Counter[str]] = defaultdict(Counter)
    stats: dict[str, dict[str, Counter[str]]] = defaultdict(lambda: defaultdict(Counter))
    clean_bills = 0
    clean_false_alarm_bills = 0
    total_alarm_flags = 0
    total_false_alarm_flags = 0
    bill_scores: list[tuple[float, str, str, list[str]]] = []
    t_start = time.perf_counter()

    with session_factory() as session:
        index = DrugIndex.from_session(session)

        for json_path in bill_jsons:
            png_path = json_path.with_suffix(".png")
            gt = json.loads(json_path.read_text(encoding="utf-8"))
            diff = gt["difficulty"]
            gt_items = gt["items"]

            extraction, _, flags, _ = check_bill_image(
                png_path,
                session,
                index=index,
                use_llm_fallback=use_llm_fallback,
                preprocess=preprocess,
                preprocess_mode=preprocess_mode,
            )

            aligned = _align_lines(gt_items, extraction.items)
            bill_line_hits = 0
            for gt_idx, gt_item in enumerate(gt_items, start=1):
                ext_totals[diff]["total"] += 1
                ext = aligned.get(gt_idx)
                if ext is not None:
                    gt_norm = normalise_bill_drug_name(gt_item["name"])
                    ext_norm = normalise_bill_drug_name(ext.name)
                    name_ok = ext_norm == gt_norm or gt_norm.startswith(ext_norm)
                    qty_ok = ext.qty == Decimal(str(gt_item["qty"]))
                    rate_ok = ext.unit_price == Decimal(str(gt_item["unit_price"]))
                    amt_ok = ext.amount == Decimal(str(gt_item["amount"]))
                    if name_ok and qty_ok and rate_ok and amt_ok:
                        ext_totals[diff]["correct"] += 1
                        bill_line_hits += 1

            # Map ground-truth line_no -> extracted line_no
            gt_to_ext_ln = {gt_idx: ext.line_no for gt_idx, ext in aligned.items()}

            if gt["scenario"] == "clean":
                clean_bills += 1
                if any(f.severity == "overcharge" for f in flags):
                    clean_false_alarm_bills += 1

            planted_map: dict[tuple[str, int | None], Decimal] = {}
            for err in gt["planted_errors"]:
                chk = err["check"]
                gt_ln = err["line_no"]
                mapped_ln = None if gt_ln is None else gt_to_ext_ln.get(gt_ln, -gt_ln)
                planted_map[(chk, mapped_ln)] = Decimal(err["expected_overcharge"])

            flags_by_key: dict[tuple[str, int | None], list] = defaultdict(list)
            for f in flags:
                flags_by_key[(f.check, f.line_no)].append(f)

            reasons: list[str] = []
            if len(extraction.items) != len(gt_items):
                reasons.append(
                    f"extracted {len(extraction.items)}/{len(gt_items)} lines "
                    f"(unparsed={len(extraction.unparsed_lines)})"
                )
            elif bill_line_hits < len(gt_items):
                reasons.append(f"field mismatch on {len(gt_items) - bill_line_hits} line(s)")

            for (chk, ln), expected_amt in planted_map.items():
                stats[diff][chk]["planted"] += 1
                matched_flags = flags_by_key.get((chk, ln), [])
                line_unverified = any(
                    f.severity == "couldnt_verify" and f.line_no == ln for f in flags
                )

                expected_sev = "review" if chk == "duplicate" else "overcharge"
                caught_flag = next(
                    (f for f in matched_flags if f.severity == expected_sev), None
                )
                review_flag = (
                    next((f for f in matched_flags if f.severity == "review"), None)
                    if chk != "duplicate"
                    else None
                )

                if caught_flag is not None:
                    stats[diff][chk]["caught"] += 1
                    if caught_flag.amount is not None and (
                        abs(caught_flag.amount - expected_amt) <= Decimal("0.01")
                    ):
                        stats[diff][chk]["amount_correct"] += 1
                elif review_flag is not None:
                    stats[diff][chk]["review"] += 1
                elif line_unverified:
                    stats[diff][chk]["couldnt_verify"] += 1
                else:
                    stats[diff][chk]["missed"] += 1
                    reasons.append(f"missed {chk} (line {ln})")

            for f in flags:
                is_alarm = f.severity == "overcharge" or (
                    f.check == "duplicate" and f.severity == "review"
                )
                if is_alarm:
                    total_alarm_flags += 1
                    if (f.check, f.line_no) not in planted_map:
                        total_false_alarm_flags += 1
                        stats[diff][f.check]["false_alarms"] += 1
                        reasons.append(f"false alarm {f.check} (line {f.line_no})")

            line_acc = bill_line_hits / max(1, len(gt_items))
            penalty = sum(1 for r in reasons if "missed" in r or "false alarm" in r)
            bill_scores.append((line_acc - 0.5 * penalty, json_path.name, diff, reasons))

    engine.dispose()

    elapsed = time.perf_counter() - t_start
    avg_sec = elapsed / max(1, len(bill_jsons))
    total_gt_lines = sum(c["total"] for c in ext_totals.values())
    total_ok_lines = sum(c["correct"] for c in ext_totals.values())
    ext_pct = (total_ok_lines / total_gt_lines * 100.0) if total_gt_lines else 0.0
    clean_fa_pct = (clean_false_alarm_bills / clean_bills * 100.0) if clean_bills else 0.0
    overall_fa_pct = (
        (total_false_alarm_flags / total_alarm_flags * 100.0) if total_alarm_flags else 0.0
    )

    mode_label = preprocess_mode or ("adaptive" if preprocess else "off")
    md_lines = [
        "# BillGuard Image Evaluation Results",
        "",
        f"- **Bills evaluated:** {len(bill_jsons)}",
        f"- **Preprocessing:** {mode_label}",
        f"- **LLM fallback:** {'enabled' if use_llm_fallback else 'disabled'}",
        f"- **Average time per bill:** {avg_sec:.2f}s (total {elapsed:.1f}s)",
        f"- **Overall extraction accuracy:** {total_ok_lines}/{total_gt_lines} ({ext_pct:.1f}%)",
        f"- **Clean-bill false-alarm rate:** {clean_false_alarm_bills}/{clean_bills} ({clean_fa_pct:.1f}%)",
        f"- **Overall false-alarm share:** {total_false_alarm_flags}/{total_alarm_flags} ({overall_fa_pct:.1f}%)",
        "",
        "## Extraction Accuracy by Difficulty",
        "",
        "| Difficulty | Correct Lines | Total Lines | Accuracy |",
        "|---|---:|---:|---:|",
    ]
    for diff in ("clean", "phone_photo", "poor_scan"):
        c = ext_totals[diff]
        pct = (c["correct"] / c["total"] * 100.0) if c["total"] else 0.0
        md_lines.append(f"| {diff} | {c['correct']} | {c['total']} | {pct:.1f}% |")

    md_lines.extend(
        [
            "",
            "## Per-Check Accuracy by Difficulty",
            "",
            "| Difficulty | Check | Planted | Caught | Amt OK | Review | CouldntVerify | Missed | False Alarms |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for diff in ("clean", "phone_photo", "poor_scan"):
        for chk in sorted(stats[diff]):
            c = stats[diff][chk]
            md_lines.append(
                f"| {diff} | {chk} | {c['planted']} | {c['caught']} | "
                f"{c['amount_correct']} | {c['review']} | {c['couldnt_verify']} | "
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
    parser.add_argument("--llm-fallback", action="store_true")
    parser.add_argument("--no-preprocess", action="store_true")
    parser.add_argument(
        "--preprocess-mode",
        choices=["off", "upscale", "autocontrast", "adaptive"],
        default=None,
    )
    args = parser.parse_args()
    print(
        run_evaluation(
            args.bills,
            args.db,
            args.out,
            use_llm_fallback=args.llm_fallback,
            preprocess=not args.no_preprocess,
            preprocess_mode=args.preprocess_mode,
        )
    )


if __name__ == "__main__":
    main()
