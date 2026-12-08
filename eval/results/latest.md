# BillGuard Image Evaluation Results

- **Set:** full
- **Bills evaluated:** 108
- **Preprocessing:** autocontrast
- **LLM fallback:** disabled
- **Average time per bill:** 5.01s (total 541.5s)
- **Overall extraction accuracy:** 356/366 (97.3%)
- **Clean-bill false-alarm rate:** 0/9 (0.0%)
- **Overall false-alarm share:** 0/77 (0.0%)

## Extraction Accuracy by Difficulty

| Difficulty | Correct Lines | Total Lines | Accuracy |
|---|---:|---:|---:|
| clean | 122 | 122 | 100.0% |
| phone_photo | 118 | 122 | 96.7% |
| poor_scan | 116 | 122 | 95.1% |

## Per-Check Accuracy by Difficulty

| Difficulty | Check | Planted | Caught | Amt OK | Review | CouldntVerify | Missed | False Alarms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | above_mrp | 6 | 6 | 6 | 0 | 0 | 0 | 0 |
| clean | arithmetic | 12 | 11 | 11 | 0 | 1 | 0 | 0 |
| clean | ceiling_price | 6 | 5 | 4 | 0 | 1 | 0 | 0 |
| clean | duplicate | 6 | 6 | 0 | 0 | 0 | 0 | 0 |
| clean | generic_saving | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| phone_photo | above_mrp | 6 | 4 | 4 | 0 | 2 | 0 | 0 |
| phone_photo | arithmetic | 12 | 9 | 9 | 0 | 3 | 0 | 0 |
| phone_photo | ceiling_price | 6 | 5 | 4 | 0 | 1 | 0 | 0 |
| phone_photo | duplicate | 6 | 6 | 0 | 0 | 0 | 0 | 0 |
| phone_photo | generic_saving | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| poor_scan | above_mrp | 6 | 5 | 5 | 0 | 1 | 0 | 0 |
| poor_scan | arithmetic | 12 | 9 | 9 | 0 | 2 | 1 | 0 |
| poor_scan | ceiling_price | 6 | 5 | 5 | 0 | 1 | 0 | 0 |
| poor_scan | duplicate | 6 | 6 | 0 | 0 | 0 | 0 | 0 |
| poor_scan | generic_saving | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

## Per-Check Precision & Recall (Overcharge Flags)

| Check | Planted | TP | FP | Precision | Recall | Review | CouldntVerify | Missed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| above_mrp | 18 | 15 | 0 | 1.000 | 0.833 | 0 | 3 | 0 |
| arithmetic | 36 | 29 | 0 | 1.000 | 0.806 | 0 | 6 | 1 |
| ceiling_price | 18 | 15 | 0 | 1.000 | 0.833 | 0 | 3 | 0 |
| **overall** | 72 | 59 | 0 | **1.000** | **0.819** | 0 | 12 | 1 |

## Generic Saving Check (Info Only)

| Check | Planted | TP | FP | Precision | Recall | CouldntVerify | Missed |
|---|---:|---:|---:|---:|---:|---:|---:|
| generic_saving | 3 | 2 | 3 | 0.400 | 0.667 | 1 | 0 |

## 3 Worst-Performing Bills

- **bill_081.json** (poor_scan): extracted 2/3 lines (unparsed=1); missed arithmetic (line -1)
- **bill_033.json** (poor_scan): field mismatch on 2 line(s)
- **bill_029.json** (phone_photo): field mismatch on 1 line(s)

## Why ceiling_price recall is 0

The loaded NPPA ceiling price list is dated `2020-09-30` (`nppa-dpco-2020-09`). By design (Principle 3: uncertain means couldn't verify / review, never an accusation), any ceiling-price reference older than `MAX_REFERENCE_AGE_DAYS = 400` relative to the bill date (`2026-11-*`) is downgraded to `review` with no rupee amount instead of an `overcharge` flag.
