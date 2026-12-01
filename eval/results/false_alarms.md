# False Alarms Analysis

## bill_009.json (poor_scan, scenario=arithmetic_line)
- **Flag:** `[overcharge] arithmetic` line=None amount=235.82
- **Message:** Bill total 343.88 exceeds expected total (108.06) by 235.82.
- **Evidence:** `{"bill_line_text": "Bill total: 343.88", "rule": "arithmetic", "values_compared": {"bill_total": "343.88", "sum_of_line_amounts": "91.68", "tax_total": "16.38", "discount_total": "0", "expected_total": "108.06", "difference": "235.82", "tolerance": "1"}, "formula": "bill_total - (sum(line_amounts) + tax_total - discount_total) > 1"}`
- **Unparsed lines:** 0

## bill_010.json (clean, scenario=arithmetic_total)
- **Flag:** `[overcharge] above_mrp` line=1 amount=59.24
- **Message:** Line 1: unit price 131.77 exceeds MRP 72.53 (overcharge 59.24).
- **Evidence:** `{"bill_line_text": "1 Acivir Cream B42101 12/2027 1 131.77 131.77", "rule": "above_mrp", "values_compared": {"unit_price": "131.77", "mrp": "72.53", "qty": "1"}, "formula": "(unit_price - mrp) * qty", "unit_interpretation": "per_pack"}`
- **Unparsed lines:** 0

## bill_015.json (poor_scan, scenario=duplicate)
- **Flag:** `[overcharge] arithmetic` line=None amount=55.40
- **Message:** Bill total 1163.44 exceeds expected total (1108.04) by 55.40.
- **Evidence:** `{"bill_line_text": "Bill total: 1163.44", "rule": "arithmetic", "values_compared": {"bill_total": "1163.44", "sum_of_line_amounts": "1108.04", "tax_total": "0", "discount_total": "0", "expected_total": "1108.04", "difference": "55.40", "tolerance": "1"}, "formula": "bill_total - (sum(line_amounts) + tax_total - discount_total) > 1"}`
- **Unparsed lines:** 0

## bill_021.json (poor_scan, scenario=clean)
- **Flag:** `[overcharge] arithmetic` line=None amount=936.96
- **Message:** Bill total 1041.45 exceeds expected total (104.49) by 936.96.
- **Evidence:** `{"bill_line_text": "Bill total: 1041.45", "rule": "arithmetic", "values_compared": {"bill_total": "1041.45", "sum_of_line_amounts": "54.90", "tax_total": "49.59", "discount_total": "0", "expected_total": "104.49", "difference": "936.96", "tolerance": "1"}, "formula": "bill_total - (sum(line_amounts) + tax_total - discount_total) > 1"}`
- **Unparsed lines:** 0

## bill_033.json (poor_scan, scenario=duplicate)
- **Flag:** `[review] duplicate` line=3 amount=None
- **Message:** Line 3: possible duplicate of line 1 (Azithral 100 Liquid, batch B42331, date 2026-11-06).
- **Evidence:** `{"bill_line_text": "4 Azithral 100 Liquid B42331 12/2027 2 41.67 83.34", "rule": "duplicate", "values_compared": {"normalised_name": "azithral 100 liquid", "item_date": "2026-11-06", "batch": "b42331", "first_line_no": 1, "duplicate_line_no": 3}, "formula": "same(normalised_name, item_date, batch)"}`
- **Unparsed lines:** 1

## bill_036.json (poor_scan, scenario=ceiling_price)
- **Flag:** `[overcharge] above_mrp` line=1 amount=33.99
- **Message:** Line 1: unit price 82.54 exceeds MRP 48.55 (overcharge 33.99).
- **Evidence:** `{"bill_line_text": "1 Amiong10Tablet C42361 12/2027 1 82.54 82.54", "rule": "above_mrp", "values_compared": {"unit_price": "82.54", "mrp": "48.55", "qty": "1"}, "formula": "(unit_price - mrp) * qty", "unit_interpretation": "per_pack"}`
- **Unparsed lines:** 0

## bill_046.json (clean, scenario=arithmetic_total)
- **Flag:** `[overcharge] arithmetic` line=1 amount=3000.00
- **Message:** Line 1: billed amount 3576.24 exceeds qty * unit_price (576.24) by 3000.00.
- **Evidence:** `{"bill_line_text": "1 Amaryl MV2mgTabletSR B42461 12/2027 3 192.08 3576.24", "rule": "arithmetic", "values_compared": {"qty": "3", "unit_price": "192.08", "expected_amount": "576.24", "billed_amount": "3576.24", "difference": "3000.00", "tolerance": "1"}, "formula": "amount - (qty * unit_price) > 1"}`
- **Unparsed lines:** 0

## bill_054.json (poor_scan, scenario=ceiling_price)
- **Flag:** `[overcharge] above_mrp` line=1 amount=33.99
- **Message:** Line 1: unit price 82.54 exceeds MRP 48.55 (overcharge 33.99).
- **Evidence:** `{"bill_line_text": "1 Amlong10Tablet C42541 12/2027 1 82.54 82.54", "rule": "above_mrp", "values_compared": {"unit_price": "82.54", "mrp": "48.55", "qty": "1"}, "formula": "(unit_price - mrp) * qty", "unit_interpretation": "per_pack"}`
- **Unparsed lines:** 1
