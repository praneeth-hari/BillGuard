# BillGuard Image Evaluation Results

- **Bills evaluated:** 54
- **Preprocessing:** disabled
- **LLM fallback:** disabled
- **Average time per bill:** 4.23s (total 228.6s)
- **Overall extraction accuracy:** 103/171 (60.2%)
- **Clean-bill false-alarm rate:** 0/9 (0.0%)
- **Overall false-alarm share:** 0/16 (0.0%)

## Extraction Accuracy by Difficulty

| Difficulty | Correct Lines | Total Lines | Accuracy |
|---|---:|---:|---:|
| clean | 39 | 57 | 68.4% |
| phone_photo | 35 | 57 | 61.4% |
| poor_scan | 29 | 57 | 50.9% |

## Per-Check Accuracy by Difficulty

| Difficulty | Check | Planted | Caught | Amt OK | Review | CouldntVerify | Missed | False Alarms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | above_mrp | 3 | 2 | 2 | 1 | 0 | 0 | 0 |
| clean | arithmetic | 6 | 2 | 2 | 0 | 4 | 0 | 0 |
| clean | ceiling_price | 3 | 0 | 0 | 1 | 2 | 0 | 0 |
| clean | duplicate | 3 | 3 | 0 | 0 | 0 | 0 | 0 |
| phone_photo | above_mrp | 3 | 1 | 1 | 1 | 1 | 0 | 0 |
| phone_photo | arithmetic | 6 | 1 | 1 | 0 | 4 | 1 | 0 |
| phone_photo | ceiling_price | 3 | 0 | 0 | 2 | 1 | 0 | 0 |
| phone_photo | duplicate | 3 | 1 | 0 | 0 | 0 | 2 | 0 |
| poor_scan | above_mrp | 3 | 3 | 3 | 0 | 0 | 0 | 0 |
| poor_scan | arithmetic | 6 | 0 | 0 | 0 | 6 | 0 | 0 |
| poor_scan | ceiling_price | 3 | 0 | 0 | 2 | 0 | 1 | 0 |
| poor_scan | duplicate | 3 | 3 | 0 | 0 | 0 | 0 | 0 |

## 3 Worst-Performing Bills

- **bill_011.json** (phone_photo): field mismatch on 2 line(s); missed arithmetic (line None)
- **bill_014.json** (phone_photo): extracted 3/4 lines (unparsed=1); missed duplicate (line 3)
- **bill_015.json** (poor_scan): field mismatch on 4 line(s)
