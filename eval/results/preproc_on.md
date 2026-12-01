# BillGuard Image Evaluation Results

- **Bills evaluated:** 54
- **Preprocessing:** enabled
- **LLM fallback:** disabled
- **Average time per bill:** 4.90s (total 264.8s)
- **Overall extraction accuracy:** 123/171 (71.9%)
- **Clean-bill false-alarm rate:** 0/9 (0.0%)
- **Overall false-alarm share:** 2/17 (11.8%)

## Extraction Accuracy by Difficulty

| Difficulty | Correct Lines | Total Lines | Accuracy |
|---|---:|---:|---:|
| clean | 50 | 57 | 87.7% |
| phone_photo | 48 | 57 | 84.2% |
| poor_scan | 25 | 57 | 43.9% |

## Per-Check Accuracy by Difficulty

| Difficulty | Check | Planted | Caught | Amt OK | Review | CouldntVerify | Missed | False Alarms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | above_mrp | 3 | 2 | 2 | 1 | 0 | 0 | 0 |
| clean | arithmetic | 6 | 3 | 3 | 0 | 3 | 0 | 0 |
| clean | ceiling_price | 3 | 0 | 0 | 2 | 1 | 0 | 0 |
| clean | duplicate | 3 | 3 | 0 | 0 | 0 | 0 | 0 |
| phone_photo | above_mrp | 3 | 3 | 3 | 0 | 0 | 0 | 0 |
| phone_photo | arithmetic | 6 | 1 | 1 | 0 | 4 | 1 | 0 |
| phone_photo | ceiling_price | 3 | 0 | 0 | 3 | 0 | 0 | 0 |
| phone_photo | duplicate | 3 | 1 | 0 | 0 | 0 | 2 | 1 |
| poor_scan | above_mrp | 3 | 1 | 1 | 1 | 1 | 0 | 0 |
| poor_scan | arithmetic | 6 | 0 | 0 | 0 | 3 | 3 | 0 |
| poor_scan | ceiling_price | 3 | 0 | 0 | 2 | 0 | 1 | 0 |
| poor_scan | duplicate | 3 | 1 | 0 | 0 | 0 | 2 | 1 |

## 3 Worst-Performing Bills

- **bill_015.json** (poor_scan): field mismatch on 2 line(s); missed duplicate (line 1); false alarm duplicate (line 4)
- **bill_033.json** (poor_scan): extracted 0/4 lines (unparsed=12); missed duplicate (line -4)
- **bill_032.json** (phone_photo): field mismatch on 1 line(s); missed duplicate (line 1); false alarm duplicate (line 4)
