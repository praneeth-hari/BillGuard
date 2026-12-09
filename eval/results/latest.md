# BillGuard Image Evaluation Results

- **Set:** full
- **Bills evaluated:** 108
- **Preprocessing:** autocontrast
- **LLM fallback:** disabled
- **Average time per bill:** 4.78s (total 516.4s)
- **Overall extraction accuracy:** 346/366 (94.5%)
- **Clean-bill false-alarm rate:** 0/9 (0.0%)
- **Overall false-alarm share:** 0/64 (0.0%)

## Extraction Accuracy by Difficulty

| Difficulty | Correct Lines | Total Lines | Accuracy |
|---|---:|---:|---:|
| clean | 121 | 122 | 99.2% |
| phone_photo | 115 | 122 | 94.3% |
| poor_scan | 110 | 122 | 90.2% |

## Per-Check Accuracy by Difficulty

| Difficulty | Check | Planted | Caught | Amt OK | Review | CouldntVerify | Missed | False Alarms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | above_mrp | 6 | 0 | 0 | 4 | 2 | 0 | 0 |
| clean | arithmetic | 12 | 12 | 12 | 0 | 0 | 0 | 0 |
| clean | ceiling_price | 6 | 6 | 6 | 0 | 0 | 0 | 0 |
| clean | duplicate | 6 | 6 | 0 | 0 | 0 | 0 | 0 |
| clean | generic_saving | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| phone_photo | above_mrp | 6 | 0 | 0 | 4 | 2 | 0 | 0 |
| phone_photo | arithmetic | 12 | 11 | 11 | 0 | 1 | 0 | 0 |
| phone_photo | ceiling_price | 6 | 5 | 5 | 0 | 1 | 0 | 0 |
| phone_photo | duplicate | 6 | 4 | 0 | 0 | 0 | 2 | 0 |
| phone_photo | generic_saving | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| poor_scan | above_mrp | 6 | 0 | 0 | 5 | 1 | 0 | 0 |
| poor_scan | arithmetic | 12 | 10 | 10 | 0 | 2 | 0 | 0 |
| poor_scan | ceiling_price | 6 | 4 | 4 | 0 | 2 | 0 | 0 |
| poor_scan | duplicate | 6 | 6 | 0 | 0 | 0 | 0 | 0 |
| poor_scan | generic_saving | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

## Per-Check Precision & Recall (Overcharge Flags)

| Check | Planted | TP | FP | Precision | Recall | Review | CouldntVerify | Missed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| above_mrp | 18 | 0 | 0 | 1.000 | 0.000 | 13 | 5 | 0 |
| arithmetic | 36 | 33 | 0 | 1.000 | 0.917 | 0 | 3 | 0 |
| ceiling_price | 18 | 15 | 0 | 1.000 | 0.833 | 0 | 3 | 0 |
| **overall** | 72 | 48 | 0 | **1.000** | **0.667** | 13 | 11 | 0 |

## Generic Saving Check (Info Only)

| Check | Planted | TP | FP | Precision | Recall | CouldntVerify | Missed |
|---|---:|---:|---:|---:|---:|---:|---:|
| generic_saving | 3 | 1 | 4 | 0.200 | 0.333 | 2 | 0 |

## 3 Worst-Performing Bills

- **bill_014.json** (phone_photo): field mismatch on 2 line(s); missed duplicate (line 3)
- **bill_086.json** (phone_photo): missed duplicate (line 4)
- **bill_006.json** (poor_scan): field mismatch on 1 line(s)

## Notes on these numbers

- **above_mrp review:** these synthetic bills print no MRP. An MRP looked up in the medicine dataset may be out of date, so it produces `review` with no rupee amount; only an MRP printed on the bill can produce an `overcharge`.
