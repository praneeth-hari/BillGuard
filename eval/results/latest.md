# BillGuard Image Evaluation Results

- **Bills evaluated:** 30
- **Extraction accuracy:** 34/95 (35.8%)

## Per-Check Accuracy by Difficulty

| Difficulty | Check | Planted | Caught | Missed | False Alarms |
|---|---|---:|---:|---:|---:|
| clean | above_mrp | 0 | 0 | 0 | 1 |
| clean | arithmetic | 5 | 2 | 3 | 0 |
| phone_photo | above_mrp | 5 | 4 | 1 | 0 |
| phone_photo | arithmetic | 0 | 0 | 0 | 2 |
| phone_photo | duplicate | 5 | 2 | 3 | 1 |
| poor_scan | arithmetic | 5 | 5 | 0 | 0 |
| poor_scan | ceiling_price | 5 | 2 | 3 | 0 |

## 3 Worst-Performing Bills

- **bill_005.json** (phone_photo): extracted 3/4 lines (unparsed=1); missed duplicate (line 4); false alarm arithmetic (line None)
- **bill_023.json** (phone_photo): extracted 2/4 lines (unparsed=2); missed duplicate (line 4); false alarm arithmetic (line None)
- **bill_024.json** (poor_scan): field mismatch on 3 line(s); missed ceiling_price (line 1)
