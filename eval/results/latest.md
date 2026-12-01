# BillGuard Image Evaluation Results (Latest)

Comparison of the 3 preprocessing variants across all 54 synthetic bills (`LLM fallback: disabled`, `_align_lines` matching by `(name, qty, amount, line order)`):

| Variant | Overall Extraction | Clean | Phone Photo | Poor Scan | Clean False Alarms | Overall False Alarms | Avg Time/Bill |
|---|---:|---:|---:|---:|---:|---:|---:|
| **autocontrast (default)** | **123/171 (71.9%)** | **50/57 (87.7%)** | **48/57 (84.2%)** | 25/57 (43.9%) | **0/9 (0.0%)** | **0/17 (0.0%)** | 4.74s |
| upscale | 121/171 (70.8%) | 47/57 (82.5%) | 48/57 (84.2%) | 26/57 (45.6%) | 0/9 (0.0%) | 0/20 (0.0%) | 4.25s |
| adaptive | 121/171 (70.8%) | 47/57 (82.5%) | 48/57 (84.2%) | 26/57 (45.6%) | 0/9 (0.0%) | 0/20 (0.0%) | 4.93s |

Note: After fixing `_align_lines` to align duplicate-name pairs by `(name, qty, amount, line order)`, the 2 previous duplicate false alarms (`bill_015`, `bill_032`) disappeared across all variants (`0` overall false alarms). `autocontrast` was kept as the default preprocessing mode (`123/171 = 71.9%` overall, `0/9` clean false alarms).

---

## Variant 1: `autocontrast` (Default)

- **Bills evaluated:** 54
- **Preprocessing:** autocontrast
- **LLM fallback:** disabled
- **Average time per bill:** 4.74s (total 256.1s)
- **Overall extraction accuracy:** 123/171 (71.9%)
- **Clean-bill false-alarm rate:** 0/9 (0.0%)
- **Overall false-alarm share:** 0/17 (0.0%)

### Extraction Accuracy by Difficulty

| Difficulty | Correct Lines | Total Lines | Accuracy |
|---|---:|---:|---:|
| clean | 50 | 57 | 87.7% |
| phone_photo | 48 | 57 | 84.2% |
| poor_scan | 25 | 57 | 43.9% |

### Per-Check Accuracy by Difficulty

| Difficulty | Check | Planted | Caught | Amt OK | Review | CouldntVerify | Missed | False Alarms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | above_mrp | 3 | 2 | 2 | 1 | 0 | 0 | 0 |
| clean | arithmetic | 6 | 3 | 3 | 0 | 3 | 0 | 0 |
| clean | ceiling_price | 3 | 0 | 0 | 2 | 1 | 0 | 0 |
| clean | duplicate | 3 | 3 | 0 | 0 | 0 | 0 | 0 |
| phone_photo | above_mrp | 3 | 3 | 3 | 0 | 0 | 0 | 0 |
| phone_photo | arithmetic | 6 | 1 | 1 | 0 | 4 | 1 | 0 |
| phone_photo | ceiling_price | 3 | 0 | 0 | 3 | 0 | 0 | 0 |
| phone_photo | duplicate | 3 | 2 | 0 | 0 | 0 | 1 | 0 |
| poor_scan | above_mrp | 3 | 1 | 1 | 1 | 1 | 0 | 0 |
| poor_scan | arithmetic | 6 | 0 | 0 | 0 | 3 | 3 | 0 |
| poor_scan | ceiling_price | 3 | 0 | 0 | 2 | 0 | 1 | 0 |
| poor_scan | duplicate | 3 | 2 | 0 | 0 | 0 | 1 | 0 |

### 3 Worst-Performing Bills

- **bill_033.json** (poor_scan): extracted 0/4 lines (unparsed=12); missed duplicate (line -4)
- **bill_012.json** (poor_scan): field mismatch on 2 line(s); missed arithmetic (line None)
- **bill_018.json** (poor_scan): field mismatch on 2 line(s); missed ceiling_price (line 1)

---

## Variant 2: `upscale`

- **Bills evaluated:** 54
- **Preprocessing:** upscale
- **LLM fallback:** disabled
- **Average time per bill:** 4.25s (total 229.4s)
- **Overall extraction accuracy:** 121/171 (70.8%)
- **Clean-bill false-alarm rate:** 0/9 (0.0%)
- **Overall false-alarm share:** 0/20 (0.0%)

### Extraction Accuracy by Difficulty

| Difficulty | Correct Lines | Total Lines | Accuracy |
|---|---:|---:|---:|
| clean | 47 | 57 | 82.5% |
| phone_photo | 48 | 57 | 84.2% |
| poor_scan | 26 | 57 | 45.6% |

### Per-Check Accuracy by Difficulty

| Difficulty | Check | Planted | Caught | Amt OK | Review | CouldntVerify | Missed | False Alarms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | above_mrp | 3 | 2 | 2 | 1 | 0 | 0 | 0 |
| clean | arithmetic | 6 | 3 | 3 | 0 | 3 | 0 | 0 |
| clean | ceiling_price | 3 | 0 | 0 | 2 | 1 | 0 | 0 |
| clean | duplicate | 3 | 3 | 0 | 0 | 0 | 0 | 0 |
| phone_photo | above_mrp | 3 | 3 | 3 | 0 | 0 | 0 | 0 |
| phone_photo | arithmetic | 6 | 1 | 1 | 0 | 3 | 2 | 0 |
| phone_photo | ceiling_price | 3 | 0 | 0 | 2 | 1 | 0 | 0 |
| phone_photo | duplicate | 3 | 2 | 0 | 0 | 0 | 1 | 0 |
| poor_scan | above_mrp | 3 | 3 | 3 | 0 | 0 | 0 | 0 |
| poor_scan | arithmetic | 6 | 1 | 1 | 0 | 4 | 1 | 0 |
| poor_scan | ceiling_price | 3 | 0 | 0 | 1 | 2 | 0 | 0 |
| poor_scan | duplicate | 3 | 2 | 0 | 0 | 0 | 1 | 0 |

### 3 Worst-Performing Bills

- **bill_033.json** (poor_scan): extracted 0/4 lines (unparsed=12); missed duplicate (line -4)
- **bill_012.json** (poor_scan): field mismatch on 2 line(s); missed arithmetic (line None)
- **bill_054.json** (poor_scan): extracted 2/3 lines (unparsed=1)

---

## Variant 3: `adaptive`

- **Bills evaluated:** 54
- **Preprocessing:** adaptive
- **LLM fallback:** disabled
- **Average time per bill:** 4.93s (total 266.4s)
- **Overall extraction accuracy:** 121/171 (70.8%)
- **Clean-bill false-alarm rate:** 0/9 (0.0%)
- **Overall false-alarm share:** 0/20 (0.0%)

### Extraction Accuracy by Difficulty

| Difficulty | Correct Lines | Total Lines | Accuracy |
|---|---:|---:|---:|
| clean | 47 | 57 | 82.5% |
| phone_photo | 48 | 57 | 84.2% |
| poor_scan | 26 | 57 | 45.6% |

### Per-Check Accuracy by Difficulty

| Difficulty | Check | Planted | Caught | Amt OK | Review | CouldntVerify | Missed | False Alarms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | above_mrp | 3 | 2 | 2 | 1 | 0 | 0 | 0 |
| clean | arithmetic | 6 | 3 | 3 | 0 | 3 | 0 | 0 |
| clean | ceiling_price | 3 | 0 | 0 | 2 | 1 | 0 | 0 |
| clean | duplicate | 3 | 3 | 0 | 0 | 0 | 0 | 0 |
| phone_photo | above_mrp | 3 | 3 | 3 | 0 | 0 | 0 | 0 |
| phone_photo | arithmetic | 6 | 1 | 1 | 0 | 3 | 2 | 0 |
| phone_photo | ceiling_price | 3 | 0 | 0 | 2 | 1 | 0 | 0 |
| phone_photo | duplicate | 3 | 2 | 0 | 0 | 0 | 1 | 0 |
| poor_scan | above_mrp | 3 | 3 | 3 | 0 | 0 | 0 | 0 |
| poor_scan | arithmetic | 6 | 1 | 1 | 0 | 4 | 1 | 0 |
| poor_scan | ceiling_price | 3 | 0 | 0 | 1 | 2 | 0 | 0 |
| poor_scan | duplicate | 3 | 2 | 0 | 0 | 0 | 1 | 0 |

### 3 Worst-Performing Bills

- **bill_033.json** (poor_scan): extracted 0/4 lines (unparsed=12); missed duplicate (line -4)
- **bill_012.json** (poor_scan): field mismatch on 2 line(s); missed arithmetic (line None)
- **bill_054.json** (poor_scan): extracted 2/3 lines (unparsed=1)
