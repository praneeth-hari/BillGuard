# BillGuard Image Evaluation Results

- **Set:** full
- **Bills evaluated:** 108
- **Preprocessing:** autocontrast
- **LLM fallback:** disabled
- **Average time per bill:** 4.54s (total 490.8s)
- **Overall extraction accuracy:** 356/366 (97.3%)
- **Clean-bill false-alarm rate:** 0/9 (0.0%)
- **Overall false-alarm share:** 0/48 (0.0%)

## Extraction Accuracy by Difficulty

| Difficulty | Correct Lines | Total Lines | Accuracy |
|---|---:|---:|---:|
| clean | 122 | 122 | 100.0% |
| phone_photo | 118 | 122 | 96.7% |
| poor_scan | 116 | 122 | 95.1% |

## Per-Check Accuracy by Difficulty

| Difficulty | Check | Planted | Caught | Amt OK | Review | CouldntVerify | Missed | False Alarms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | above_mrp | 6 | 0 | 0 | 6 | 0 | 0 | 0 |
| clean | arithmetic | 12 | 12 | 12 | 0 | 0 | 0 | 0 |
| clean | ceiling_price | 6 | 0 | 0 | 5 | 1 | 0 | 0 |
| clean | duplicate | 6 | 6 | 0 | 0 | 0 | 0 | 0 |
| clean | generic_saving | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| phone_photo | above_mrp | 6 | 0 | 0 | 4 | 2 | 0 | 0 |
| phone_photo | arithmetic | 12 | 9 | 9 | 0 | 3 | 0 | 0 |
| phone_photo | ceiling_price | 6 | 0 | 0 | 5 | 1 | 0 | 0 |
| phone_photo | duplicate | 6 | 6 | 0 | 0 | 0 | 0 | 0 |
| phone_photo | generic_saving | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| poor_scan | above_mrp | 6 | 0 | 0 | 5 | 1 | 0 | 0 |
| poor_scan | arithmetic | 12 | 9 | 9 | 0 | 2 | 1 | 0 |
| poor_scan | ceiling_price | 6 | 0 | 0 | 5 | 1 | 0 | 0 |
| poor_scan | duplicate | 6 | 6 | 0 | 0 | 0 | 0 | 0 |
| poor_scan | generic_saving | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

## Per-Check Precision & Recall (Overcharge Flags)

| Check | Planted | TP | FP | Precision | Recall | Review | CouldntVerify | Missed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| above_mrp | 18 | 0 | 0 | 1.000 | 0.000 | 15 | 3 | 0 |
| arithmetic | 36 | 30 | 0 | 1.000 | 0.833 | 0 | 5 | 1 |
| ceiling_price | 18 | 0 | 0 | 1.000 | 0.000 | 15 | 3 | 0 |
| **overall** | 72 | 30 | 0 | **1.000** | **0.417** | 30 | 11 | 1 |

## Generic Saving Check (Info Only)

| Check | Planted | TP | FP | Precision | Recall | CouldntVerify | Missed |
|---|---:|---:|---:|---:|---:|---:|---:|
| generic_saving | 3 | 2 | 3 | 0.400 | 0.667 | 1 | 0 |

## 3 Worst-Performing Bills

- **bill_081.json** (poor_scan): extracted 2/3 lines (unparsed=1); missed arithmetic (line -1)
- **bill_033.json** (poor_scan): field mismatch on 2 line(s)
- **bill_029.json** (phone_photo): field mismatch on 1 line(s)

## Notes on these numbers

- **ceiling_price recall is 0:** the NPPA list in this reference data is older than `MAX_REFERENCE_AGE_DAYS` relative to the bill dates, so ceiling breaches are shown as `review` with no rupee amount (principle 3), not counted as caught.
- **above_mrp review:** these synthetic bills print no MRP. An MRP looked up in the medicine dataset may be out of date, so it produces `review` with no rupee amount; only an MRP printed on the bill can produce an `overcharge`.
