# BillGuard Image Evaluation Results

- **Set:** full
- **Bills evaluated:** 108
- **Preprocessing:** autocontrast
- **LLM fallback:** disabled
- **Average time per bill:** 69.16s (total 7469.7s)
- **Overall extraction accuracy:** 319/366 (87.2%)
- **Clean-bill false-alarm rate:** 0/9 (0.0%)
- **Overall false-alarm share:** 0/54 (0.0%)

## Extraction Accuracy by Difficulty

| Difficulty | Correct Lines | Total Lines | Accuracy |
|---|---:|---:|---:|
| clean | 118 | 122 | 96.7% |
| phone_photo | 113 | 122 | 92.6% |
| poor_scan | 88 | 122 | 72.1% |

## Per-Check Accuracy by Difficulty

| Difficulty | Check | Planted | Caught | Amt OK | Review | CouldntVerify | Missed | False Alarms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | above_mrp | 6 | 6 | 6 | 0 | 0 | 0 | 0 |
| clean | arithmetic | 12 | 11 | 11 | 0 | 1 | 0 | 0 |
| clean | ceiling_price | 6 | 0 | 0 | 6 | 0 | 0 | 0 |
| clean | duplicate | 6 | 6 | 0 | 0 | 0 | 0 | 0 |
| clean | generic_saving | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| phone_photo | above_mrp | 6 | 4 | 4 | 0 | 2 | 0 | 0 |
| phone_photo | arithmetic | 12 | 8 | 8 | 0 | 2 | 2 | 0 |
| phone_photo | ceiling_price | 6 | 0 | 0 | 5 | 1 | 0 | 0 |
| phone_photo | duplicate | 6 | 5 | 0 | 0 | 0 | 1 | 0 |
| phone_photo | generic_saving | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| poor_scan | above_mrp | 6 | 4 | 4 | 1 | 1 | 0 | 0 |
| poor_scan | arithmetic | 12 | 5 | 5 | 0 | 1 | 6 | 0 |
| poor_scan | ceiling_price | 6 | 0 | 0 | 5 | 1 | 0 | 0 |
| poor_scan | duplicate | 6 | 5 | 0 | 0 | 1 | 0 | 0 |
| poor_scan | generic_saving | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

## Per-Check Precision & Recall (Overcharge Flags)

| Check | Planted | TP | FP | Precision | Recall | Review | CouldntVerify | Missed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| above_mrp | 18 | 14 | 0 | 1.000 | 0.778 | 1 | 3 | 0 |
| arithmetic | 36 | 24 | 0 | 1.000 | 0.667 | 0 | 4 | 8 |
| ceiling_price | 18 | 0 | 0 | 1.000 | 0.000 | 16 | 2 | 0 |
| **overall** | 72 | 38 | 0 | **1.000** | **0.528** | 17 | 9 | 8 |

## Generic Saving Check (Info Only)

| Check | Planted | TP | FP | Precision | Recall | CouldntVerify | Missed |
|---|---:|---:|---:|---:|---:|---:|---:|
| generic_saving | 3 | 2 | 2 | 0.500 | 0.667 | 1 | 0 |

## 3 Worst-Performing Bills

- **bill_012.json** (poor_scan): field mismatch on 2 line(s); missed arithmetic (line None)
- **bill_099.json** (poor_scan): extracted 2/3 lines (unparsed=2); missed arithmetic (line -1)
- **bill_009.json** (poor_scan): extracted 2/3 lines (unparsed=1); missed arithmetic (line -1)

## Why ceiling_price recall is 0

The loaded NPPA ceiling price list is dated `2020-09-30` (`nppa-dpco-2020-09`). By design (Principle 3: uncertain means couldn't verify / review, never an accusation), any ceiling-price reference older than `MAX_REFERENCE_AGE_DAYS = 400` relative to the bill date (`2026-11-*`) is downgraded to `review` with no rupee amount instead of an `overcharge` flag.
