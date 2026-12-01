# BillGuard Image Evaluation Results

- **Set:** full
- **Bills evaluated:** 108
- **Preprocessing:** autocontrast
- **LLM fallback:** disabled
- **Average time per bill:** 4.56s (total 492.3s)
- **Overall extraction accuracy:** 257/366 (70.2%)
- **Clean-bill false-alarm rate:** 0/12 (0.0%)
- **Overall false-alarm share:** 0/50 (0.0%)

## Extraction Accuracy by Difficulty

| Difficulty | Correct Lines | Total Lines | Accuracy |
|---|---:|---:|---:|
| clean | 105 | 122 | 86.1% |
| phone_photo | 100 | 122 | 82.0% |
| poor_scan | 52 | 122 | 42.6% |

## Per-Check Accuracy by Difficulty

| Difficulty | Check | Planted | Caught | Amt OK | Review | CouldntVerify | Missed | False Alarms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | above_mrp | 6 | 5 | 5 | 1 | 0 | 0 | 0 |
| clean | arithmetic | 12 | 10 | 10 | 0 | 2 | 0 | 0 |
| clean | ceiling_price | 6 | 0 | 0 | 5 | 1 | 0 | 0 |
| clean | duplicate | 6 | 6 | 0 | 0 | 0 | 0 | 0 |
| phone_photo | above_mrp | 6 | 4 | 4 | 1 | 1 | 0 | 0 |
| phone_photo | arithmetic | 12 | 8 | 8 | 0 | 2 | 2 | 0 |
| phone_photo | ceiling_price | 6 | 0 | 0 | 6 | 0 | 0 | 0 |
| phone_photo | duplicate | 6 | 5 | 0 | 0 | 0 | 1 | 0 |
| poor_scan | above_mrp | 6 | 2 | 2 | 1 | 3 | 0 | 0 |
| poor_scan | arithmetic | 12 | 5 | 5 | 0 | 1 | 6 | 0 |
| poor_scan | ceiling_price | 6 | 0 | 0 | 3 | 2 | 1 | 0 |
| poor_scan | duplicate | 6 | 5 | 0 | 0 | 0 | 1 | 0 |

## Per-Check Precision & Recall (Overcharge Flags)

| Check | Planted | TP | FP | Precision | Recall | Review | CouldntVerify | Missed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| above_mrp | 18 | 11 | 0 | 1.000 | 0.611 | 3 | 4 | 0 |
| arithmetic | 36 | 23 | 0 | 1.000 | 0.639 | 0 | 5 | 8 |
| ceiling_price | 18 | 0 | 0 | 1.000 | 0.000 | 14 | 3 | 1 |
| **overall** | 72 | 34 | 0 | **1.000** | **0.472** | 17 | 12 | 9 |

## 3 Worst-Performing Bills

- **bill_033.json** (poor_scan): extracted 0/4 lines (unparsed=12); missed duplicate (line -4)
- **bill_012.json** (poor_scan): field mismatch on 2 line(s); missed arithmetic (line None)
- **bill_018.json** (poor_scan): field mismatch on 2 line(s); missed ceiling_price (line 1)

## Why ceiling_price recall is 0

The loaded NPPA ceiling price list is dated `2020-09-30` (`nppa-dpco-2020-09`). By design (Principle 3: uncertain means couldn't verify / review, never an accusation), any ceiling-price reference older than `MAX_REFERENCE_AGE_DAYS = 400` relative to the bill date (`2026-11-*`) is downgraded to `review` with no rupee amount instead of an `overcharge` flag.
