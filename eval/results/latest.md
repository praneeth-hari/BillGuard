# BillGuard Image Evaluation Results

- **Bills evaluated:** 54
- **LLM fallback:** disabled
- **Overall extraction accuracy:** 84/171 (49.1%)
- **Clean-bill false-alarm rate:** 1/9 (11.1%)

## Extraction Accuracy by Difficulty

| Difficulty | Correct Lines | Total Lines | Accuracy |
|---|---:|---:|---:|
| clean | 34 | 57 | 59.6% |
| phone_photo | 31 | 57 | 54.4% |
| poor_scan | 19 | 57 | 33.3% |

## Per-Check Accuracy by Difficulty

| Difficulty | Check | Planted | Caught | Amt OK | Review | CouldntVerify | Missed | False Alarms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | above_mrp | 3 | 3 | 3 | 0 | 0 | 0 | 1 |
| clean | arithmetic | 6 | 4 | 4 | 0 | 0 | 2 | 1 |
| clean | ceiling_price | 3 | 0 | 0 | 0 | 3 | 0 | 0 |
| clean | duplicate | 3 | 1 | 0 | 0 | 0 | 2 | 0 |
| phone_photo | above_mrp | 3 | 2 | 2 | 0 | 1 | 0 | 0 |
| phone_photo | arithmetic | 6 | 4 | 4 | 0 | 1 | 1 | 0 |
| phone_photo | ceiling_price | 3 | 0 | 0 | 2 | 1 | 0 | 0 |
| phone_photo | duplicate | 3 | 0 | 0 | 0 | 0 | 3 | 0 |
| poor_scan | above_mrp | 3 | 3 | 3 | 0 | 0 | 0 | 2 |
| poor_scan | arithmetic | 6 | 3 | 3 | 0 | 3 | 0 | 3 |
| poor_scan | ceiling_price | 3 | 0 | 0 | 2 | 0 | 1 | 0 |
| poor_scan | duplicate | 3 | 1 | 0 | 0 | 1 | 1 | 0 |

## 3 Worst-Performing Bills

- **bill_007.json** (clean): extracted 0/3 lines (unparsed=0); missed arithmetic (line -1)
- **bill_015.json** (poor_scan): field mismatch on 4 line(s); false alarm arithmetic (line None)
- **bill_021.json** (poor_scan): extracted 1/3 lines (unparsed=0); false alarm arithmetic (line None)
