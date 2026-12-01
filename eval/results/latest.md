# BillGuard Image Evaluation Results

- **Set:** full
- **Bills evaluated:** 108
- **Preprocessing:** autocontrast
- **LLM fallback:** disabled
- **Average time per bill:** 4.21s (total 455.2s)
- **Overall extraction accuracy:** 258/366 (70.5%)
- **Clean-bill false-alarm rate:** 0/9 (0.0%)
- **Overall false-alarm share:** 0/50 (0.0%)

## Extraction Accuracy by Difficulty

| Difficulty | Correct Lines | Total Lines | Accuracy |
|---|---:|---:|---:|
| clean | 106 | 122 | 86.9% |
| phone_photo | 100 | 122 | 82.0% |
| poor_scan | 52 | 122 | 42.6% |

## Per-Check Accuracy by Difficulty

| Difficulty | Check | Planted | Caught | Amt OK | Review | CouldntVerify | Missed | False Alarms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | above_mrp | 6 | 5 | 5 | 1 | 0 | 0 | 0 |
| clean | arithmetic | 12 | 11 | 11 | 0 | 1 | 0 | 0 |
| clean | ceiling_price | 6 | 0 | 0 | 4 | 2 | 0 | 0 |
| clean | duplicate | 6 | 6 | 0 | 0 | 0 | 0 | 0 |
| clean | generic_saving | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| phone_photo | above_mrp | 6 | 3 | 3 | 1 | 1 | 1 | 0 |
| phone_photo | arithmetic | 12 | 8 | 8 | 0 | 2 | 2 | 0 |
| phone_photo | ceiling_price | 6 | 0 | 0 | 6 | 0 | 0 | 0 |
| phone_photo | duplicate | 6 | 5 | 0 | 0 | 0 | 1 | 0 |
| phone_photo | generic_saving | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| poor_scan | above_mrp | 6 | 3 | 3 | 1 | 2 | 0 | 0 |
| poor_scan | arithmetic | 12 | 5 | 5 | 0 | 1 | 6 | 0 |
| poor_scan | ceiling_price | 6 | 0 | 0 | 3 | 2 | 1 | 0 |
| poor_scan | duplicate | 6 | 4 | 0 | 0 | 1 | 1 | 0 |
| poor_scan | generic_saving | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

## Per-Check Precision & Recall (Overcharge Flags)

| Check | Planted | TP | FP | Precision | Recall | Review | CouldntVerify | Missed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| above_mrp | 18 | 11 | 0 | 1.000 | 0.611 | 3 | 3 | 1 |
| arithmetic | 36 | 24 | 0 | 1.000 | 0.667 | 0 | 4 | 8 |
| ceiling_price | 18 | 0 | 0 | 1.000 | 0.000 | 13 | 4 | 1 |
| **overall** | 72 | 35 | 0 | **1.000** | **0.486** | 16 | 11 | 10 |

## Generic Saving Check (Info Only)

| Check | Planted | TP | FP | Precision | Recall | CouldntVerify | Missed |
|---|---:|---:|---:|---:|---:|---:|---:|
| generic_saving | 3 | 3 | 1 | 0.750 | 1.000 | 0 | 0 |

## 3 Worst-Performing Bills

- **bill_033.json** (poor_scan): extracted 0/4 lines (unparsed=12); missed duplicate (line -4)
- **bill_012.json** (poor_scan): field mismatch on 2 line(s); missed arithmetic (line None)
- **bill_018.json** (poor_scan): field mismatch on 2 line(s); missed ceiling_price (line 1)

## Why ceiling_price recall is 0

The loaded NPPA ceiling price list is dated `2020-09-30` (`nppa-dpco-2020-09`). By design (Principle 3: uncertain means couldn't verify / review, never an accusation), any ceiling-price reference older than `MAX_REFERENCE_AGE_DAYS = 400` relative to the bill date (`2026-11-*`) is downgraded to `review` with no rupee amount instead of an `overcharge` flag.
