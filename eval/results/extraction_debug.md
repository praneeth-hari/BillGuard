# Clean-Image Extraction Debug Report

## bill_001.json (extracted 3/3, unparsed=0)
### OCR Rows:
- row 0: `SAMPLE-SunriseDemoPharmacy` | boxes=[('SAMPLE-SunriseDemoPharmacy', 31.0, 269.0, 33.0)]
- row 1: `12MGRoad,Secunderabad,Telangana50o003` | boxes=[('12MGRoad,Secunderabad,Telangana50o003', 31.0, 354.0, 57.5)]
- row 2: `Bill No:BG-42-001Date:2026-11-02[SYNTHETICSAMPLE]` | boxes=[('Bill No:BG-42-001Date:2026-11-02[SYNTHETICSAMPLE]', 32.0, 448.0, 85.0)]
- row 3 [HEADER]: `S.No Item Batch Exp Qty Rate Amount` | boxes=[('S.No Item', 31.0, 102.0, 130.0), ('Batch', 193.0, 236.0, 129.5), ('Exp', 249.0, 278.0, 130.5), ('Qty', 301.0, 329.0, 130.5), ('Rate', 347.0, 382.0, 130.0), ('Amount', 394.0, 452.0, 129.0)]
- row 4: `1 Azulix 1 MF Tablet PR B42011 12/2027 3 139.50 418.50` | boxes=[('1', 33.0, 41.0, 165.5), ('Azulix 1 MF Tablet PR', 55.0, 202.0, 165.0), ('B42011', 243.0, 299.0, 165.5), ('12/2027', 312.0, 372.0, 165.5), ('3', 393.0, 404.0, 165.5), ('139.50', 416.0, 466.0, 165.5), ('418.50', 481.0, 532.0, 165.5)]
- row 5: `2 AlkasolOralSolution B42012 12/2027 2 109.85 219.70` | boxes=[('2', 32.0, 42.0, 202.0), ('AlkasolOralSolution', 57.0, 192.0, 201.0), ('B42012', 234.0, 291.0, 201.5), ('12/2027', 304.0, 363.0, 201.5), ('2', 384.0, 395.0, 202.5), ('109.85', 407.0, 457.0, 201.5), ('219.70', 473.0, 523.0, 201.0)]
- row 6: `3 Atarax25mg Tablet B42013 12/2027 1 76.95 76.95` | boxes=[('3', 33.0, 42.0, 237.5), ('Atarax25mg Tablet', 53.0, 190.0, 238.5), ('B42013', 239.0, 296.0, 237.5), ('12/2027', 308.0, 367.0, 237.5), ('1', 389.0, 398.0, 237.5), ('76.95', 415.0, 456.0, 238.0), ('76.95', 475.0, 516.0, 237.5)]
- row 7 [FOOTER]: `Subtotal:Rs.715.15` | boxes=[('Subtotal:Rs.715.15', 620.0, 764.0, 301.0)]
- row 8 [FOOTER]: `GST (5%):Rs.35.76` | boxes=[('GST (5%):Rs.35.76', 620.0, 763.0, 325.0)]
- row 9 [FOOTER]: `Discount:Rs.0.00` | boxes=[('Discount:Rs.0.00', 620.0, 748.0, 350.0)]
- row 10 [FOOTER]: `Grand Total:Rs.750.91` | boxes=[('Grand Total:Rs.750.91', 621.0, 776.0, 373.0)]
### Ground Truth Items:
- 1: `Azulix 1 MF Tablet PR` | batch=B42011 exp=12/2027 qty=3 rate=139.50 amt=418.50
- 2: `Alkasol Oral Solution` | batch=B42012 exp=12/2027 qty=2 rate=109.85 amt=219.70
- 3: `Atarax 25mg Tablet` | batch=B42013 exp=12/2027 qty=1 rate=76.95 amt=76.95
### Extracted Items:
- 1: `Azulix 1 MF Tablet PR` | batch=B42011 exp=12/2027 qty=3 rate=139.50 amt=418.50
- 2: `AlkasolOralSolution` | batch=B42012 exp=12/2027 qty=2 rate=109.85 amt=219.70
- 3: `Atarax25mg Tablet` | batch=B42013 exp=12/2027 qty=1 rate=76.95 amt=76.95

## bill_007.json (extracted 0/3, unparsed=0)
### OCR Rows:
- row 0: `SAMPLE-Narmada Medicals (Demo)` | boxes=[('SAMPLE-Narmada Medicals (Demo)', 32.0, 281.0, 33.0)]
- row 1: `88Anna Salai,Chennai,Tamil Nadu 600002` | boxes=[('88Anna Salai,Chennai,Tamil Nadu 600002', 31.0, 321.0, 57.0)]
- row 2: `Bill No:BG-42-007 Date:2026-11-08[SYNTHETICSAMPLE]` | boxes=[('Bill No:BG-42-007 Date:2026-11-08[SYNTHETICSAMPLE]', 32.0, 448.0, 85.0)]
- row 3 [HEADER]: `S.No Item Batch Exp Qty Rate Amount` | boxes=[('S.No Item', 31.0, 102.0, 130.0), ('Batch', 193.0, 236.0, 129.5), ('Exp', 249.0, 277.0, 130.5), ('Qty', 301.0, 329.0, 130.0), ('Rate', 347.0, 382.0, 130.0), ('Amount', 394.0, 452.0, 129.0)]
- row 4 [FOOTER]: `1 AlerfixTotal Tablet SR B42071 12/2027 2 235.82 491.64` | boxes=[('1', 32.0, 41.0, 165.5), ('AlerfixTotal Tablet SR', 56.0, 204.0, 165.0), ('B42071', 239.0, 295.0, 165.5), ('12/2027', 308.0, 367.0, 165.5), ('2', 388.0, 400.0, 165.5), ('235.82', 413.0, 462.0, 165.5), ('491.64', 478.0, 529.0, 165.5)]
- row 5: `2 Aztolet10Tablet B42072 12/2027 2 153.00 306.00` | boxes=[('2', 32.0, 42.0, 202.5), ('Aztolet10Tablet', 56.0, 172.0, 201.5), ('B42072', 225.0, 282.0, 201.5), ('12/2027', 292.0, 355.0, 201.0), ('2', 374.0, 385.0, 202.0), ('153.00', 398.0, 447.0, 201.5), ('306.00', 465.0, 514.0, 201.5)]
- row 6: `3 AnovateCream B42073 12/2027 3 120.78 362.34` | boxes=[('3', 33.0, 42.0, 237.0), ('AnovateCream', 55.0, 159.0, 238.5), ('B42073', 225.0, 281.0, 237.5), ('12/2027', 294.0, 354.0, 237.5), ('3', 375.0, 385.0, 238.0), ('120.78', 399.0, 448.0, 238.5), ('362.34', 464.0, 514.0, 237.5)]
- row 7 [FOOTER]: `Subtotal:Rs.1159.98` | boxes=[('Subtotal:Rs.1159.98', 620.0, 773.0, 300.5)]
- row 8 [FOOTER]: `GST(5%):Rs.58.00` | boxes=[('GST(5%):Rs.58.00', 620.0, 762.0, 325.0)]
- row 9 [FOOTER]: `Discount:Rs.0.00` | boxes=[('Discount:Rs.0.00', 620.0, 748.0, 350.0)]
- row 10 [FOOTER]: `Grand Total:Rs.1217.98` | boxes=[('Grand Total:Rs.1217.98', 620.0, 785.0, 373.0)]
### Ground Truth Items:
- 1: `Alerfix Total Tablet SR` | batch=B42071 exp=12/2027 qty=2 rate=235.82 amt=491.64
- 2: `Aztolet 10 Tablet` | batch=B42072 exp=12/2027 qty=2 rate=153.00 amt=306.00
- 3: `Anovate Cream` | batch=B42073 exp=12/2027 qty=3 rate=120.78 amt=362.34
### Extracted Items:

## bill_010.json (extracted 3/3, unparsed=0)
### OCR Rows:
- row 0: `SAMPLE-Lotus Care Chemists (Demo)` | boxes=[('SAMPLE-Lotus Care Chemists (Demo)', 31.0, 293.0, 33.5)]
- row 1: `45 Residency Road,Bengaluru,Karnataka 560025` | boxes=[('45 Residency Road,Bengaluru,Karnataka 560025', 31.0, 366.0, 58.0)]
- row 2: `Bill No:BG-42-010Date:2026-11-11[SYNTHETICSAMPLE]` | boxes=[('Bill No:BG-42-010Date:2026-11-11[SYNTHETICSAMPLE]', 32.0, 448.0, 85.0)]
- row 3 [HEADER]: `S.No Item Batch Exp Qty Rate Amount` | boxes=[('S.No Item', 31.0, 103.0, 130.0), ('Batch', 192.0, 236.0, 129.5), ('Exp', 250.0, 278.0, 130.5), ('Qty', 301.0, 329.0, 130.0), ('Rate', 347.0, 382.0, 130.0), ('Amount', 394.0, 452.0, 130.0)]
- row 4: `1 Acivir Cream B42101 12/2027 1 131.77 131.77` | boxes=[('1', 32.0, 41.0, 165.5), ('Acivir Cream', 55.0, 140.0, 165.0), ('B42101', 209.0, 265.0, 165.5), ('12/2027', 278.0, 337.0, 165.5), ('1', 359.0, 367.0, 165.5), ('131.77', 383.0, 431.0, 165.5), ('131.77', 448.0, 498.0, 165.5)]
- row 5: `2 Acnesol Gel B42102 12/2027 1 78.30 78.30` | boxes=[('2', 32.0, 42.0, 202.0), ('Acnesol Gel', 54.0, 136.0, 201.5), ('B42102', 206.0, 263.0, 201.0), ('12/2027', 276.0, 335.0, 201.5), ('1', 357.0, 365.0, 201.5), ('78.30', 382.0, 424.0, 201.5), ('78.30', 442.0, 483.0, 201.5)]
- row 6: `3 Alrgee 120mg Tablet B4210312/2027 1 29.93 29.93` | boxes=[('3', 33.0, 42.0, 237.5), ('Alrgee 120mg Tablet', 54.0, 198.0, 238.5), ('B4210312/2027', 244.0, 375.0, 238.0), ('1', 395.0, 404.0, 237.5), ('29.93', 422.0, 462.0, 238.0), ('29.93', 481.0, 522.0, 238.0)]
- row 7 [FOOTER]: `Subtotal:Rs.240.00` | boxes=[('Subtotal:Rs.240.00', 620.0, 763.0, 301.0)]
- row 8 [FOOTER]: `GST (5%):Rs.12.00` | boxes=[('GST (5%):Rs.12.00', 620.0, 762.0, 325.0)]
- row 9 [FOOTER]: `Discount:Rs.0.00` | boxes=[('Discount:Rs.0.00', 620.0, 748.0, 350.0)]
- row 10 [FOOTER]: `Grand Total:Rs.277.00` | boxes=[('Grand Total:Rs.277.00', 621.0, 776.0, 373.0)]
### Ground Truth Items:
- 1: `Acivir Cream` | batch=B42101 exp=12/2027 qty=1 rate=131.77 amt=131.77
- 2: `Acnesol Gel` | batch=B42102 exp=12/2027 qty=1 rate=78.30 amt=78.30
- 3: `Alrgee 120mg Tablet` | batch=B42103 exp=12/2027 qty=1 rate=29.93 amt=29.93
### Extracted Items:
- 1: `Acivir Cream` | batch=B42101 exp=12/2027 qty=1 rate=131.77 amt=131.77
- 2: `Acnesol Gel` | batch=B42102 exp=12/2027 qty=1 rate=78.30 amt=78.30
- 3: `Alrgee 120mg Tablet B4210312/2027` | batch=None exp=None qty=1 rate=29.93 amt=29.93

## bill_016.json (extracted 3/3, unparsed=0)
### OCR Rows:
- row 0: `SAMPLE-Banyan Health Store(Demo)` | boxes=[('SAMPLE-Banyan Health Store(Demo)', 31.0, 293.0, 33.5)]
- row 1: `19 FC Road,Pune,Maharashtra 411004` | boxes=[('19 FC Road,Pune,Maharashtra 411004', 31.0, 299.0, 57.5)]
- row 2: `BillNo:BG-42-016Date:2026-11-17[SYNTHETICSAMPLE]` | boxes=[('BillNo:BG-42-016Date:2026-11-17[SYNTHETICSAMPLE]', 32.0, 448.0, 85.5)]
- row 3 [HEADER]: `S.No Item Batch Exp Qty Rate Amount` | boxes=[('S.No Item', 31.0, 103.0, 130.0), ('Batch', 193.0, 236.0, 129.5), ('Exp', 249.0, 278.0, 130.5), ('Qty', 301.0, 329.0, 130.0), ('Rate', 347.0, 382.0, 130.0), ('Amount', 394.0, 452.0, 130.0)]
- row 4: `1 Azee250Tablet C42161 12/2027 1 69.28 69.28` | boxes=[('1', 33.0, 41.0, 165.5), ('Azee250Tablet', 55.0, 167.0, 165.0), ('C42161', 226.0, 283.0, 165.0), ('12/2027', 295.0, 354.0, 165.5), ('1', 376.0, 385.0, 165.5), ('69.28', 401.0, 444.0, 165.5), ('69.28', 461.0, 504.0, 165.5)]
- row 5: `2 Alrgee120mgTablet B42162 12/2027 3 29.93 89.79` | boxes=[('2', 33.0, 42.0, 202.0), ('Alrgee120mgTablet', 56.0, 198.0, 202.0), ('B42162', 245.0, 303.0, 201.0), ('12/2027', 309.0, 374.0, 201.5), ('3', 394.0, 406.0, 202.0), ('29.93', 421.0, 463.0, 201.5), ('89.79', 481.0, 522.0, 201.5)]
- row 6: `3 Angicam-Beta Tablet B42163 12/2027 3 33.30 99.90` | boxes=[('3', 33.0, 42.0, 237.5), ('Angicam-Beta Tablet', 53.0, 198.0, 238.0), ('B42163', 245.0, 300.0, 237.5), ('12/2027', 313.0, 373.0, 237.5), ('3', 393.0, 405.0, 238.0), ('33.30', 420.0, 461.0, 238.0), ('99.90', 479.0, 522.0, 237.5)]
- row 7 [FOOTER]: `Subtotal:Rs.258.97` | boxes=[('Subtotal:Rs.258.97', 620.0, 763.0, 301.0)]
- row 8 [FOOTER]: `GST (5%):Rs.12.95` | boxes=[('GST (5%):Rs.12.95', 620.0, 763.0, 325.0)]
- row 9 [FOOTER]: `Discount:Rs.0.00` | boxes=[('Discount:Rs.0.00', 620.0, 748.0, 350.0)]
- row 10 [FOOTER]: `Grand Total:Rs.271.92` | boxes=[('Grand Total:Rs.271.92', 621.0, 777.0, 373.0)]
### Ground Truth Items:
- 1: `Azee 250 Tablet` | batch=C42161 exp=12/2027 qty=1 rate=69.28 amt=69.28
- 2: `Alrgee 120mg Tablet` | batch=B42162 exp=12/2027 qty=3 rate=29.93 amt=89.79
- 3: `Angicam-Beta Tablet` | batch=B42163 exp=12/2027 qty=3 rate=33.30 amt=99.90
### Extracted Items:
- 1: `Azee250Tablet` | batch=C42161 exp=12/2027 qty=1 rate=69.28 amt=69.28
- 2: `Alrgee120mgTablet` | batch=B42162 exp=12/2027 qty=3 rate=29.93 amt=89.79
- 3: `Angicam-Beta Tablet` | batch=B42163 exp=12/2027 qty=3 rate=33.30 amt=99.90

## bill_019.json (extracted 3/3, unparsed=0)
### OCR Rows:
- row 0: `SAMPLE-Narmada Medicals (Demo)` | boxes=[('SAMPLE-Narmada Medicals (Demo)', 32.0, 281.0, 33.0)]
- row 1: `88Anna Salai,Chennai,Tamil Nadu 600002` | boxes=[('88Anna Salai,Chennai,Tamil Nadu 600002', 31.0, 320.0, 57.0)]
- row 2: `BillNo:BG-42-019Date:2026-11-20[SYNTHETICSAMPLE]` | boxes=[('BillNo:BG-42-019Date:2026-11-20[SYNTHETICSAMPLE]', 32.0, 448.0, 85.0)]
- row 3 [HEADER]: `S.No Item Batch Exp Qty Rate Amount` | boxes=[('S.No Item', 31.0, 103.0, 130.0), ('Batch', 193.0, 236.0, 129.5), ('Exp', 251.0, 277.0, 130.5), ('Qty', 301.0, 329.0, 130.0), ('Rate', 347.0, 382.0, 130.0), ('Amount', 394.0, 452.0, 130.0)]
- row 4: `1 Amrox-LS Syrup B42191 12/2027 2 67.50 135.00` | boxes=[('1', 33.0, 41.0, 165.5), ('Amrox-LS Syrup', 54.0, 166.0, 166.0), ('B42191', 229.0, 286.0, 165.5), ('12/2027', 296.0, 358.0, 165.5), ('2', 379.0, 390.0, 165.5), ('67.50', 406.0, 446.0, 165.5), ('135.00', 461.0, 512.0, 165.5)]
- row 5: `2 Augmentin625DuoTablet B42192 12/2027 3 201.08 603.24` | boxes=[('2', 33.0, 42.0, 202.0), ('Augmentin625DuoTablet', 56.0, 236.0, 201.5), ('B42192', 268.0, 326.0, 201.5), ('12/2027', 335.0, 396.0, 201.0), ('3', 418.0, 428.0, 202.0), ('201.08', 442.0, 491.0, 201.5), ('603.24', 503.0, 558.0, 202.0)]
- row 6: `3 Asthalin Syrup B42193 12/2027 1 17.14 17.14` | boxes=[('3', 33.0, 42.0, 237.5), ('Asthalin Syrup', 53.0, 151.0, 238.5), ('B42193', 214.0, 272.0, 237.5), ('12/2027', 283.0, 343.0, 237.5), ('1', 364.0, 373.0, 238.0), ('17.14', 391.0, 431.0, 237.5), ('17.14', 450.0, 492.0, 238.0)]
- row 7 [FOOTER]: `Subtotal:Rs.755.38` | boxes=[('Subtotal:Rs.755.38', 620.0, 764.0, 301.0)]
- row 8 [FOOTER]: `GST (5%):Rs.37.77` | boxes=[('GST (5%):Rs.37.77', 620.0, 762.0, 325.0)]
- row 9 [FOOTER]: `Discount:Rs.0.00` | boxes=[('Discount:Rs.0.00', 620.0, 748.0, 350.0)]
- row 10 [FOOTER]: `Grand Total:Rs.793.15` | boxes=[('Grand Total:Rs.793.15', 621.0, 776.0, 373.0)]
### Ground Truth Items:
- 1: `Amrox-LS Syrup` | batch=B42191 exp=12/2027 qty=2 rate=67.50 amt=135.00
- 2: `Augmentin 625 Duo Tablet` | batch=B42192 exp=12/2027 qty=3 rate=201.08 amt=603.24
- 3: `Asthalin Syrup` | batch=B42193 exp=12/2027 qty=1 rate=17.14 amt=17.14
### Extracted Items:
- 1: `Amrox-LS Syrup` | batch=B42191 exp=12/2027 qty=2 rate=67.50 amt=135.00
- 2: `Augmentin625DuoTablet` | batch=B42192 exp=12/2027 qty=3 rate=201.08 amt=603.24
- 3: `Asthalin Syrup` | batch=B42193 exp=12/2027 qty=1 rate=17.14 amt=17.14

## bill_022.json (extracted 3/3, unparsed=0)
### OCR Rows:
- row 0: `SAMPLE-Lotus Care Chemists (Demo)` | boxes=[('SAMPLE-Lotus Care Chemists (Demo)', 31.0, 293.0, 33.5)]
- row 1: `45 Residency Road,Bengaluru,Karnataka 560025` | boxes=[('45 Residency Road,Bengaluru,Karnataka 560025', 31.0, 366.0, 58.0)]
- row 2: `BillNo:BG-42-022Date:2026-11-23[SYNTHETICSAMPLE]` | boxes=[('BillNo:BG-42-022Date:2026-11-23[SYNTHETICSAMPLE]', 32.0, 448.0, 85.0)]
- row 3 [HEADER]: `S.No Item Batch Exp Qty Rate Amount` | boxes=[('S.No Item', 31.0, 103.0, 130.0), ('Batch', 193.0, 236.0, 129.5), ('Exp', 250.0, 278.0, 130.5), ('Qty', 301.0, 329.0, 130.0), ('Rate', 346.0, 381.0, 130.0), ('Amount', 394.0, 452.0, 130.0)]
- row 4: `1 Aztor Asp75 Capsule B42221 12/2027 3 53.50 160.50` | boxes=[('1', 32.0, 41.0, 166.0), ('Aztor Asp75 Capsule', 54.0, 200.0, 165.5), ('B42221', 244.0, 300.0, 165.5), ('12/2027', 313.0, 373.0, 165.5), ('3', 393.0, 405.0, 165.5), ('53.50', 420.0, 464.0, 165.5), ('160.50', 476.0, 527.0, 164.5)]
- row 5: `2 AscorilPlusExpectorant B42222 12/2027 N 163.80 327.60` | boxes=[('2', 32.0, 42.0, 202.0), ('AscorilPlusExpectorant', 56.0, 217.0, 202.0), ('B42222', 248.0, 305.0, 202.0), ('12/2027', 319.0, 378.0, 201.5), ('N', 400.0, 408.0, 202.0), ('163.80', 424.0, 471.0, 201.5), ('327.60', 487.0, 538.0, 201.0)]
- row 6: `3 Augmentin ES Oral Suspension B42223 12/2027 2 182.95 365.90` | boxes=[('3', 34.0, 41.0, 238.0), ('Augmentin ES Oral Suspension', 55.0, 260.0, 238.5), ('B42223', 281.0, 339.0, 237.5), ('12/2027', 340.0, 410.0, 237.5), ('2', 432.0, 441.0, 238.5), ('182.95', 453.0, 504.0, 237.5), ('365.90', 519.0, 569.0, 237.5)]
- row 7 [FOOTER]: `Subtotal:Rs.854.00` | boxes=[('Subtotal:Rs.854.00', 620.0, 764.0, 301.5)]
- row 8 [FOOTER]: `GST (5%):Rs.42.70` | boxes=[('GST (5%):Rs.42.70', 619.0, 763.0, 325.5)]
- row 9 [FOOTER]: `Discount:Rs.O.00` | boxes=[('Discount:Rs.O.00', 621.0, 748.0, 350.0)]
- row 10 [FOOTER]: `GrandTotal:Rs.896.70` | boxes=[('GrandTotal:Rs.896.70', 621.0, 776.0, 373.0)]
### Ground Truth Items:
- 1: `Aztor Asp 75 Capsule` | batch=B42221 exp=12/2027 qty=3 rate=53.50 amt=160.50
- 2: `Ascoril Plus Expectorant` | batch=B42222 exp=12/2027 qty=2 rate=163.80 amt=327.60
- 3: `Augmentin ES Oral Suspension` | batch=B42223 exp=12/2027 qty=2 rate=182.95 amt=365.90
### Extracted Items:
- 1: `Aztor Asp75 Capsule` | batch=B42221 exp=12/2027 qty=3 rate=53.50 amt=160.50
- 2: `AscorilPlusExpectorant` | batch=B42222 exp=12/2027 qty=2 rate=163.80 amt=327.60
- 3: `Augmentin ES Oral Suspension` | batch=B42223 exp=12/2027 qty=2 rate=182.95 amt=365.90

## bill_025.json (extracted 3/3, unparsed=0)
### OCR Rows:
- row 0: `SAMPLE-SunriseDemoPharmacy` | boxes=[('SAMPLE-SunriseDemoPharmacy', 31.0, 269.0, 33.5)]
- row 1: `12MGRoad,Secunderabad,Telangana50o003` | boxes=[('12MGRoad,Secunderabad,Telangana50o003', 31.0, 354.0, 57.5)]
- row 2: `BillNo:BG-42-025Date:2026-11-26[SYNTHETICSAMPLE]` | boxes=[('BillNo:BG-42-025Date:2026-11-26[SYNTHETICSAMPLE]', 32.0, 448.0, 85.0)]
- row 3 [HEADER]: `S.No Item Batch Exp Qty Rate Amount` | boxes=[('S.No Item', 31.0, 102.0, 130.0), ('Batch', 193.0, 236.0, 129.5), ('Exp', 249.0, 278.0, 130.5), ('Qty', 301.0, 329.0, 130.0), ('Rate', 347.0, 382.0, 130.0), ('Amount', 394.0, 452.0, 129.0)]
- row 4: `1 Amnurite10Tablet SR B42251 12/2027 2 126.81 273.62` | boxes=[('1', 33.0, 41.0, 165.5), ('Amnurite10Tablet SR', 56.0, 206.0, 164.5), ('B42251', 248.0, 305.0, 165.5), ('12/2027', 316.0, 377.0, 165.5), ('2', 398.0, 409.0, 165.5), ('126.81', 422.0, 473.0, 165.5), ('273.62', 486.0, 538.0, 165.5)]
- row 5: `2 AdventForte457mgSyrupTangyOB42252 12/2027 2 174.37 348.74` | boxes=[('2', 32.0, 42.0, 202.0), ('AdventForte457mgSyrupTangyOB42252', 56.0, 363.0, 202.0), ('12/2027', 376.0, 436.0, 201.0), ('2', 457.0, 467.0, 202.0), ('174.37', 481.0, 531.0, 201.5), ('348.74', 545.0, 597.0, 201.5)]
- row 6: `3 Altraday Capsule SR B42253 12/2027 2 115.20 230.40` | boxes=[('3', 33.0, 42.0, 237.5), ('Altraday Capsule SR', 53.0, 192.0, 238.5), ('B42253', 239.0, 303.0, 237.5), ('12/2027', 296.0, 367.0, 237.5), ('2', 389.0, 400.0, 238.0), ('115.20', 402.0, 462.0, 238.5), ('230.40', 478.0, 528.0, 238.0)]
- row 7 [FOOTER]: `Subtotal:Rs.852.76` | boxes=[('Subtotal:Rs.852.76', 620.0, 765.0, 301.5)]
- row 8 [FOOTER]: `GST (5%):Rs.42.64` | boxes=[('GST (5%):Rs.42.64', 619.0, 764.0, 325.5)]
- row 9 [FOOTER]: `Discount:Rs.0.00` | boxes=[('Discount:Rs.0.00', 620.0, 748.0, 350.0)]
- row 10 [FOOTER]: `GrandTotal:Rs.895.40` | boxes=[('GrandTotal:Rs.895.40', 621.0, 776.0, 373.0)]
### Ground Truth Items:
- 1: `Amnurite 10 Tablet SR` | batch=B42251 exp=12/2027 qty=2 rate=126.81 amt=273.62
- 2: `Advent Forte 457mg Syrup Tangy Orange` | batch=B42252 exp=12/2027 qty=2 rate=174.37 amt=348.74
- 3: `Altraday Capsule SR` | batch=B42253 exp=12/2027 qty=2 rate=115.20 amt=230.40
### Extracted Items:
- 1: `Amnurite10Tablet SR` | batch=B42251 exp=12/2027 qty=2 rate=126.81 amt=273.62
- 2: `AdventForte457mgSyrupTangyOB42252` | batch=None exp=12/2027 qty=2 rate=174.37 amt=348.74
- 3: `Altraday Capsule SR` | batch=B42253 exp=12/2027 qty=2 rate=115.20 amt=230.40

## bill_028.json (extracted 3/3, unparsed=0)
### OCR Rows:
- row 0: `SAMPLE-Banyan Health Store(Demo)` | boxes=[('SAMPLE-Banyan Health Store(Demo)', 31.0, 293.0, 33.5)]
- row 1: `19 FC Road,Pune,Maharashtra 411004` | boxes=[('19 FC Road,Pune,Maharashtra 411004', 31.0, 299.0, 57.5)]
- row 2: `BillNo:BG-42-028Date:2026-11-01[SYNTHETICSAMPLE]` | boxes=[('BillNo:BG-42-028Date:2026-11-01[SYNTHETICSAMPLE]', 32.0, 447.0, 85.5)]
- row 3 [HEADER]: `S.No Item Batch Exp Qty Rate Amount` | boxes=[('S.No Item', 31.0, 103.0, 130.0), ('Batch', 192.0, 236.0, 129.0), ('Exp', 250.0, 278.0, 130.5), ('Qty', 302.0, 329.0, 130.5), ('Rate', 347.0, 382.0, 130.0), ('Amount', 394.0, 452.0, 130.0)]
- row 4: `1 Amaryl M 1mg Tablet PR B42281 12/2027 2 218.56 437.12` | boxes=[('1', 33.0, 41.0, 165.5), ('Amaryl M 1mg Tablet PR', 54.0, 223.0, 165.5), ('B42281', 260.0, 318.0, 165.5), ('12/2027', 330.0, 390.0, 165.5), ('2', 411.0, 422.0, 165.5), ('218.56', 434.0, 485.0, 165.5), ('437.12', 499.0, 550.0, 165.5)]
- row 5: `2 Axcer90mgTablet B42282 12/2027 2 378.00 756.00` | boxes=[('2', 32.0, 42.0, 202.0), ('Axcer90mgTablet', 54.0, 185.0, 202.5), ('B42282', 237.0, 295.0, 201.5), ('12/2027', 304.0, 365.0, 201.5), ('2', 386.0, 398.0, 201.5), ('378.00', 410.0, 460.0, 201.0), ('756.00', 475.0, 526.0, 201.5)]
- row 6: `3 Amrox-LS Syrup B42283 12/2027 3 67.50 202.50` | boxes=[('3', 33.0, 42.0, 237.5), ('Amrox-LS Syrup', 54.0, 166.0, 239.0), ('B42283', 229.0, 286.0, 237.5), ('12/2027', 298.0, 358.0, 237.5), ('3', 379.0, 390.0, 238.0), ('67.50', 405.0, 446.0, 238.0), ('202.50', 462.0, 512.0, 238.0)]
- row 7 [FOOTER]: `Subtotal:Rs.1395.62` | boxes=[('Subtotal:Rs.1395.62', 620.0, 773.0, 301.0)]
- row 8 [FOOTER]: `GST(5%):Rs.69.78` | boxes=[('GST(5%):Rs.69.78', 620.0, 762.0, 325.0)]
- row 9 [FOOTER]: `Discount:Rs.0.00` | boxes=[('Discount:Rs.0.00', 620.0, 748.0, 350.0)]
- row 10 [FOOTER]: `Grand Total:Rs.1490.40` | boxes=[('Grand Total:Rs.1490.40', 621.0, 785.0, 373.0)]
### Ground Truth Items:
- 1: `Amaryl M 1mg Tablet PR` | batch=B42281 exp=12/2027 qty=2 rate=218.56 amt=437.12
- 2: `Axcer 90mg Tablet` | batch=B42282 exp=12/2027 qty=2 rate=378.00 amt=756.00
- 3: `Amrox-LS Syrup` | batch=B42283 exp=12/2027 qty=3 rate=67.50 amt=202.50
### Extracted Items:
- 1: `Amaryl M 1mg Tablet PR` | batch=B42281 exp=12/2027 qty=2 rate=218.56 amt=437.12
- 2: `Axcer90mgTablet` | batch=B42282 exp=12/2027 qty=2 rate=378.00 amt=756.00
- 3: `Amrox-LS Syrup` | batch=B42283 exp=12/2027 qty=3 rate=67.50 amt=202.50

## bill_031.json (extracted 4/4, unparsed=0)
### OCR Rows:
- row 0: `SAMPLE-Narmada Medicals (Demo)` | boxes=[('SAMPLE-Narmada Medicals (Demo)', 32.0, 282.0, 33.5)]
- row 1: `88Anna SalaiChennai,Tamil Nadu 600002` | boxes=[('88Anna SalaiChennai,Tamil Nadu 600002', 30.0, 322.0, 57.0)]
- row 2: `Bill No:BG-42-031 Date:2026-11-04[SYNTHETIC SAMPLE]` | boxes=[('Bill No:BG-42-031 Date:2026-11-04[SYNTHETIC SAMPLE]', 31.0, 448.0, 85.0)]
- row 3 [HEADER]: `S.No Item Batch Exp Qty Rate Amount` | boxes=[('S.No Item', 31.0, 103.0, 130.0), ('Batch', 193.0, 236.0, 130.0), ('Exp', 249.0, 278.0, 130.5), ('Qty', 301.0, 330.0, 130.5), ('Rate', 346.0, 382.0, 130.0), ('Amount', 395.0, 452.0, 129.5)]
- row 4: `1 ActaproTablet B42311 12/2027 1 108.00 108.00` | boxes=[('1', 32.0, 42.0, 166.0), ('ActaproTablet', 54.0, 158.0, 165.5), ('B42311', 218.0, 276.0, 165.0), ('12/2027', 289.0, 349.0, 165.0), ('1', 369.0, 379.0, 165.5), ('108.00', 393.0, 443.0, 165.0), ('108.00', 458.0, 508.0, 165.0)]
- row 5: `2 Ascoril LS Syrup B42312 12/2027 3 106.20 318.60` | boxes=[('2', 32.0, 42.0, 202.0), ('Ascoril LS Syrup', 54.0, 166.0, 201.5), ('B42312', 223.0, 280.0, 201.0), ('12/2027', 293.0, 351.0, 201.5), ('3', 373.0, 383.0, 201.0), ('106.20', 397.0, 446.0, 201.5), ('318.60', 462.0, 512.0, 202.0)]
- row 6: `3 Aciloc300Tablet B42313 12/2027 3 45.00 135.00` | boxes=[('3', 32.0, 42.0, 237.5), ('Aciloc300Tablet', 54.0, 175.0, 237.5), ('B42313', 228.0, 282.0, 237.5), ('12/2027', 297.0, 356.0, 237.5), ('3', 377.0, 387.0, 237.5), ('45.00', 404.0, 444.0, 237.5), ('135.00', 461.0, 509.0, 237.0)]
- row 7: `4 ActaproTablet B42311 12/2027 1 108.00 108.00` | boxes=[('4', 33.0, 42.0, 274.0), ('ActaproTablet', 52.0, 158.0, 274.5), ('B42311', 220.0, 275.0, 274.0), ('12/2027', 288.0, 348.0, 274.0), ('1', 370.0, 377.0, 274.0), ('108.00', 393.0, 442.0, 274.0), ('108.00', 458.0, 508.0, 274.0)]
- row 8 [FOOTER]: `Subtotal:Rs.669.60` | boxes=[('Subtotal:Rs.669.60', 621.0, 764.0, 337.5)]
- row 9 [FOOTER]: `GST(5%):Rs.33.48` | boxes=[('GST(5%):Rs.33.48', 620.0, 763.0, 362.0)]
- row 10 [FOOTER]: `Discount:Rs.0.00` | boxes=[('Discount:Rs.0.00', 620.0, 748.0, 386.0)]
- row 11 [FOOTER]: `GrandTotal:Rs.703.08` | boxes=[('GrandTotal:Rs.703.08', 620.0, 777.0, 410.0)]
### Ground Truth Items:
- 1: `Actapro Tablet` | batch=B42311 exp=12/2027 qty=1 rate=108.00 amt=108.00
- 2: `Ascoril LS Syrup` | batch=B42312 exp=12/2027 qty=3 rate=106.20 amt=318.60
- 3: `Aciloc 300 Tablet` | batch=B42313 exp=12/2027 qty=3 rate=45.00 amt=135.00
- 4: `Actapro Tablet` | batch=B42311 exp=12/2027 qty=1 rate=108.00 amt=108.00
### Extracted Items:
- 1: `ActaproTablet` | batch=B42311 exp=12/2027 qty=1 rate=108.00 amt=108.00
- 2: `Ascoril LS Syrup` | batch=B42312 exp=12/2027 qty=3 rate=106.20 amt=318.60
- 3: `Aciloc300Tablet` | batch=B42313 exp=12/2027 qty=3 rate=45.00 amt=135.00
- 4: `ActaproTablet` | batch=B42311 exp=12/2027 qty=1 rate=108.00 amt=108.00

## bill_034.json (extracted 3/3, unparsed=0)
### OCR Rows:
- row 0: `SAMPLE-Lotus Care Chemists (Demo)` | boxes=[('SAMPLE-Lotus Care Chemists (Demo)', 31.0, 293.0, 33.5)]
- row 1: `45 Residency Road,Bengaluru,Karnataka 560025` | boxes=[('45 Residency Road,Bengaluru,Karnataka 560025', 31.0, 366.0, 58.0)]
- row 2: `Bill No:BG-42-034Date:2026-11-07 [SYNTHETICSAMPLE]` | boxes=[('Bill No:BG-42-034Date:2026-11-07 [SYNTHETICSAMPLE]', 32.0, 448.0, 85.0)]
- row 3 [HEADER]: `S.No Item Batch Exp Qty Rate Amount` | boxes=[('S.No Item', 31.0, 103.0, 130.0), ('Batch', 193.0, 236.0, 129.5), ('Exp', 250.0, 277.0, 130.5), ('Qty', 301.0, 329.0, 130.5), ('Rate', 347.0, 382.0, 130.0), ('Amount', 395.0, 452.0, 130.0)]
- row 4: `1 AzoranTablet C42341 12/2027 1 215.52 215.52` | boxes=[('1', 33.0, 41.0, 165.5), ('AzoranTablet', 55.0, 151.0, 165.0), ('C42341', 216.0, 273.0, 165.5), ('12/2027', 285.0, 344.0, 165.5), ('1', 366.0, 375.0, 165.5), ('215.52', 389.0, 440.0, 165.5), ('215.52', 454.0, 505.0, 165.5)]
- row 5: `2 AcecloPlusTablet B42342 12/2027 3 81.77 245.31` | boxes=[('2', 32.0, 42.0, 202.5), ('AcecloPlusTablet', 55.0, 180.0, 201.5), ('B42342', 230.0, 288.0, 201.5), ('12/2027', 298.0, 359.0, 201.5), ('3', 380.0, 391.0, 201.5), ('81.77', 406.0, 447.0, 202.0), ('245.31', 463.0, 512.0, 201.5)]
- row 6: `3 Alprax0.5mg Tablet B42343 12/2027 2 60.21 120.42` | boxes=[('3', 33.0, 42.0, 237.5), ('Alprax0.5mg Tablet', 55.0, 191.0, 238.5), ('B42343', 239.0, 295.0, 237.5), ('12/2027', 306.0, 367.0, 237.5), ('2', 388.0, 398.0, 238.5), ('60.21', 414.0, 454.0, 238.0), ('120.42', 471.0, 521.0, 238.0)]
- row 7 [FOOTER]: `Subtotal:Rs.581.25` | boxes=[('Subtotal:Rs.581.25', 620.0, 763.0, 301.0)]
- row 8 [FOOTER]: `GST (5%):Rs.29.06` | boxes=[('GST (5%):Rs.29.06', 620.0, 763.0, 325.0)]
- row 9 [FOOTER]: `Discount:Rs.0.00` | boxes=[('Discount:Rs.0.00', 620.0, 748.0, 350.0)]
- row 10 [FOOTER]: `GrandTotal:Rs.610.31` | boxes=[('GrandTotal:Rs.610.31', 620.0, 775.0, 373.0)]
### Ground Truth Items:
- 1: `Azoran Tablet` | batch=C42341 exp=12/2027 qty=1 rate=215.52 amt=215.52
- 2: `Aceclo Plus Tablet` | batch=B42342 exp=12/2027 qty=3 rate=81.77 amt=245.31
- 3: `Alprax 0.5mg Tablet` | batch=B42343 exp=12/2027 qty=2 rate=60.21 amt=120.42
### Extracted Items:
- 1: `AzoranTablet` | batch=C42341 exp=12/2027 qty=1 rate=215.52 amt=215.52
- 2: `AcecloPlusTablet` | batch=B42342 exp=12/2027 qty=3 rate=81.77 amt=245.31
- 3: `Alprax0.5mg Tablet` | batch=B42343 exp=12/2027 qty=2 rate=60.21 amt=120.42

## bill_040.json (extracted 3/3, unparsed=0)
### OCR Rows:
- row 0: `SAMPLE-Banyan Health Store (Demo)` | boxes=[('SAMPLE-Banyan Health Store (Demo)', 32.0, 293.0, 33.0)]
- row 1: `19 FC Road,Pune,Maharashtra 411004` | boxes=[('19 FC Road,Pune,Maharashtra 411004', 31.0, 299.0, 57.5)]
- row 2: `Bill No:BG-42-040Date:2026-11-13[SYNTHETICSAMPLE]` | boxes=[('Bill No:BG-42-040Date:2026-11-13[SYNTHETICSAMPLE]', 32.0, 447.0, 85.0)]
- row 3 [HEADER]: `S.No Item Batch Exp Qty Rate Amount` | boxes=[('S.No Item', 31.0, 103.0, 130.0), ('Batch', 193.0, 236.0, 129.5), ('Exp', 250.0, 278.0, 130.5), ('Qty', 302.0, 329.0, 130.5), ('Rate', 347.0, 382.0, 130.0), ('Amount', 394.0, 452.0, 130.0)]
- row 4: `1 AB Phylline SR 200 Tablet B42401 12/2027 3 267.00 801.00` | boxes=[('1', 32.0, 41.0, 166.0), ('AB Phylline SR 200 Tablet', 54.0, 231.0, 165.5), ('B42401', 259.0, 316.0, 165.5), ('12/2027', 328.0, 387.0, 165.5), ('3', 408.0, 420.0, 165.5), ('267.00', 433.0, 482.0, 165.5), ('801.00', 496.0, 548.0, 165.5)]
- row 5: `2 Addnok0.2mgTablet B42402 12/2027 3 68.94 206.82` | boxes=[('2', 32.0, 42.0, 202.0), ('Addnok0.2mgTablet', 55.0, 202.0, 202.0), ('B42402', 248.0, 306.0, 201.5), ('12/2027', 319.0, 377.0, 201.0), ('3', 397.0, 410.0, 202.0), ('68.94', 424.0, 467.0, 201.5), ('206.82', 482.0, 532.0, 202.0)]
- row 6: `3 Almox 500 Capsule B42403 12/2027 2 72.23 144.46` | boxes=[('3', 33.0, 41.0, 237.5), ('Almox 500 Capsule', 54.0, 185.0, 238.0), ('B42403', 239.0, 296.0, 237.5), ('12/2027', 307.0, 367.0, 237.5), ('2', 388.0, 398.0, 238.5), ('72.23', 415.0, 455.0, 238.0), ('144.46', 471.0, 521.0, 237.5)]
- row 7 [FOOTER]: `Subtotal:Rs.1152.28` | boxes=[('Subtotal:Rs.1152.28', 620.0, 773.0, 301.0)]
- row 8 [FOOTER]: `GST (5%):Rs.57.61` | boxes=[('GST (5%):Rs.57.61', 620.0, 762.0, 325.0)]
- row 9 [FOOTER]: `Discount:Rs.O.00` | boxes=[('Discount:Rs.O.00', 621.0, 748.0, 350.0)]
- row 10 [FOOTER]: `Grand Total:Rs.1209.89` | boxes=[('Grand Total:Rs.1209.89', 621.0, 786.0, 373.0)]
### Ground Truth Items:
- 1: `AB Phylline SR 200 Tablet` | batch=B42401 exp=12/2027 qty=3 rate=267.00 amt=801.00
- 2: `Addnok 0.2mg Tablet` | batch=B42402 exp=12/2027 qty=3 rate=68.94 amt=206.82
- 3: `Almox 500 Capsule` | batch=B42403 exp=12/2027 qty=2 rate=72.23 amt=144.46
### Extracted Items:
- 1: `AB Phylline SR 200 Tablet` | batch=B42401 exp=12/2027 qty=3 rate=267.00 amt=801.00
- 2: `Addnok0.2mgTablet` | batch=B42402 exp=12/2027 qty=3 rate=68.94 amt=206.82
- 3: `Almox 500 Capsule` | batch=B42403 exp=12/2027 qty=2 rate=72.23 amt=144.46

## bill_043.json (extracted 3/3, unparsed=0)
### OCR Rows:
- row 0: `SAMPLE-Narmada Medicals (Demo)` | boxes=[('SAMPLE-Narmada Medicals (Demo)', 32.0, 281.0, 33.0)]
- row 1: `88Anna Salai,Chennai,Tamil Nadu 600002` | boxes=[('88Anna Salai,Chennai,Tamil Nadu 600002', 31.0, 321.0, 57.0)]
- row 2: `Bill No:BG-42-043Date:2026-11-16[SYNTHETICSAMPLE]` | boxes=[('Bill No:BG-42-043Date:2026-11-16[SYNTHETICSAMPLE]', 32.0, 448.0, 85.0)]
- row 3 [HEADER]: `S.No Item Batch Exp Qty Rate Amount` | boxes=[('S.No Item', 31.0, 103.0, 130.0), ('Batch', 193.0, 236.0, 129.5), ('Exp', 249.0, 277.0, 130.5), ('Qty', 301.0, 329.0, 130.0), ('Rate', 347.0, 382.0, 130.0), ('Amount', 394.0, 452.0, 130.0)]
- row 4: `1 Advent625Tablet B42431 12/2027 1 201.10 221.10` | boxes=[('1', 33.0, 41.0, 165.5), ('Advent625Tablet', 55.0, 180.0, 165.0), ('B42431', 234.0, 291.0, 165.5), ('12/2027', 304.0, 363.0, 165.5), ('1', 384.0, 393.0, 165.5), ('201.10', 407.0, 459.0, 165.5), ('221.10', 472.0, 523.0, 165.5)]
- row 5: `2 AvomineTablet B42432 12/2027 1 50.38 50.38` | boxes=[('2', 32.0, 42.0, 202.5), ('AvomineTablet', 55.0, 163.0, 201.5), ('B42432', 224.0, 281.0, 201.5), ('12/2027', 293.0, 353.0, 202.0), ('1', 374.0, 383.0, 202.0), ('50.38', 400.0, 442.0, 201.5), ('50.38', 459.0, 502.0, 202.0)]
- row 6: `3 Acamprol Tablet B42433 12/2027 1 94.95 94.95` | boxes=[('3', 33.0, 42.0, 237.5), ('Acamprol Tablet', 54.0, 168.0, 238.5), ('B42433', 227.0, 284.0, 237.5), ('12/2027', 296.0, 356.0, 237.5), ('1', 377.0, 386.0, 237.5), ('94.95', 403.0, 445.0, 238.0), ('94.95', 462.0, 505.0, 237.5)]
- row 7 [FOOTER]: `Subtotal:Rs.366.43` | boxes=[('Subtotal:Rs.366.43', 620.0, 764.0, 301.0)]
- row 8 [FOOTER]: `GST(5%):Rs.18.32` | boxes=[('GST(5%):Rs.18.32', 620.0, 763.0, 325.0)]
- row 9 [FOOTER]: `Discount:Rs.0.00` | boxes=[('Discount:Rs.0.00', 620.0, 748.0, 350.0)]
- row 10 [FOOTER]: `Grand Total:Rs.384.75` | boxes=[('Grand Total:Rs.384.75', 621.0, 776.0, 373.0)]
### Ground Truth Items:
- 1: `Advent 625 Tablet` | batch=B42431 exp=12/2027 qty=1 rate=201.10 amt=221.10
- 2: `Avomine Tablet` | batch=B42432 exp=12/2027 qty=1 rate=50.38 amt=50.38
- 3: `Acamprol Tablet` | batch=B42433 exp=12/2027 qty=1 rate=94.95 amt=94.95
### Extracted Items:
- 1: `Advent625Tablet` | batch=B42431 exp=12/2027 qty=1 rate=201.10 amt=221.10
- 2: `AvomineTablet` | batch=B42432 exp=12/2027 qty=1 rate=50.38 amt=50.38
- 3: `Acamprol Tablet` | batch=B42433 exp=12/2027 qty=1 rate=94.95 amt=94.95

## bill_046.json (extracted 3/3, unparsed=0)
### OCR Rows:
- row 0: `SAMPLE-Lotus Care Chemists (Demo)` | boxes=[('SAMPLE-Lotus Care Chemists (Demo)', 31.0, 293.0, 33.5)]
- row 1: `45 Residency Road,Bengaluru,Karnataka 560025` | boxes=[('45 Residency Road,Bengaluru,Karnataka 560025', 31.0, 365.0, 58.0)]
- row 2: `Bill No:BG-42-046Date:2026-11-19[SYNTHETICSAMPLE]` | boxes=[('Bill No:BG-42-046Date:2026-11-19[SYNTHETICSAMPLE]', 32.0, 448.0, 85.0)]
- row 3 [HEADER]: `S.No Item Batch Exp Qty Rate Amount` | boxes=[('S.No Item', 31.0, 103.0, 130.0), ('Batch', 192.0, 236.0, 129.5), ('Exp', 250.0, 277.0, 130.5), ('Qty', 301.0, 329.0, 130.5), ('Rate', 347.0, 382.0, 130.0), ('Amount', 394.0, 452.0, 130.0)]
- row 4: `1 Amaryl MV2mgTabletSR B42461 12/2027 3 192.08 3576.24` | boxes=[('1', 33.0, 41.0, 165.5), ('Amaryl MV2mgTabletSR', 56.0, 232.0, 166.0), ('B42461', 266.0, 325.0, 165.0), ('12/2027', 337.0, 395.0, 165.5), ('3', 417.0, 428.0, 165.5), ('192.08', 440.0, 491.0, 165.5), ('3576.24', 486.0, 557.0, 166.0)]
- row 5: `2 Aldigesic-SP Tablet B42462 12/2027 2 108.00 216.00` | boxes=[('2', 32.0, 42.0, 202.0), ('Aldigesic-SP Tablet', 56.0, 188.0, 202.0), ('B42462', 234.0, 292.0, 201.0), ('12/2027', 299.0, 363.0, 201.5), ('2', 385.0, 394.0, 202.0), ('108.00', 407.0, 458.0, 201.0), ('216.00', 472.0, 523.0, 201.0)]
- row 6: `3 Aulin 100mgTablet B42463 12/2027 1 45.50 45.50` | boxes=[('3', 33.0, 42.0, 237.5), ('Aulin 100mgTablet', 54.0, 188.0, 238.0), ('B42463', 238.0, 294.0, 237.5), ('12/2027', 305.0, 366.0, 237.5), ('1', 387.0, 395.0, 238.0), ('45.50', 414.0, 454.0, 238.0), ('45.50', 473.0, 514.0, 237.5)]
- row 7 [FOOTER]: `Subtotal:Rs.837.74` | boxes=[('Subtotal:Rs.837.74', 620.0, 765.0, 301.5)]
- row 8 [FOOTER]: `GST (5%):Rs.41.89` | boxes=[('GST (5%):Rs.41.89', 619.0, 763.0, 325.5)]
- row 9 [FOOTER]: `Discount:Rs.0.00` | boxes=[('Discount:Rs.0.00', 620.0, 748.0, 350.0)]
- row 10 [FOOTER]: `GrandTotal:Rs.904.63` | boxes=[('GrandTotal:Rs.904.63', 621.0, 777.0, 373.0)]
### Ground Truth Items:
- 1: `Amaryl MV 2mg Tablet SR` | batch=B42461 exp=12/2027 qty=3 rate=192.08 amt=576.24
- 2: `Aldigesic-SP Tablet` | batch=B42462 exp=12/2027 qty=2 rate=108.00 amt=216.00
- 3: `Aulin 100mg Tablet` | batch=B42463 exp=12/2027 qty=1 rate=45.50 amt=45.50
### Extracted Items:
- 1: `Amaryl MV2mgTabletSR` | batch=B42461 exp=12/2027 qty=3 rate=192.08 amt=3576.24
- 2: `Aldigesic-SP Tablet` | batch=B42462 exp=12/2027 qty=2 rate=108.00 amt=216.00
- 3: `Aulin 100mgTablet` | batch=B42463 exp=12/2027 qty=1 rate=45.50 amt=45.50

## bill_049.json (extracted 4/4, unparsed=0)
### OCR Rows:
- row 0: `SAMPLE-Sunrise Demo Pharmacy` | boxes=[('SAMPLE-Sunrise Demo Pharmacy', 32.0, 268.0, 33.5)]
- row 1: `12MGRoad,Secunderabad,Telangana50o003` | boxes=[('12MGRoad,Secunderabad,Telangana50o003', 32.0, 355.0, 57.5)]
- row 2: `Bill No:BG-42-049 Date:2026-11-22 [SYNTHETIC SAMPLE]` | boxes=[('Bill No:BG-42-049 Date:2026-11-22 [SYNTHETIC SAMPLE]', 31.0, 448.0, 85.0)]
- row 3 [HEADER]: `S.No Item Batch Exp Qty Rate Amount` | boxes=[('S.No Item', 32.0, 103.0, 130.0), ('Batch', 193.0, 236.0, 130.0), ('Exp', 248.0, 278.0, 130.5), ('Qty', 302.0, 329.0, 130.5), ('Rate', 347.0, 382.0, 130.0), ('Amount', 395.0, 451.0, 130.0)]
- row 4: `1 AtorfitCV10Capsule B42491 12/2027 2 267.30 534.60` | boxes=[('1', 32.0, 41.0, 166.0), ('AtorfitCV10Capsule', 56.0, 195.0, 165.0), ('B42491', 237.0, 295.0, 165.0), ('12/2027', 308.0, 367.0, 165.0), ('2', 388.0, 400.0, 166.0), ('267.30', 411.0, 462.0, 166.0), ('534.60', 475.0, 527.0, 165.0)]
- row 5: `2 Avil 25Tablet B42492 12/2027 2 9.86 19.72` | boxes=[('2', 32.0, 42.0, 202.0), ('Avil 25Tablet', 55.0, 149.0, 201.5), ('B42492', 209.0, 268.0, 201.5), ('12/2027', 279.0, 339.0, 201.5), ('2', 361.0, 370.0, 201.5), ('9.86', 388.0, 421.0, 201.5), ('19.72', 440.0, 482.0, 201.5)]
- row 6: `3 Amoxyclav375Tablet B42493 12/2027 321.23 321.23` | boxes=[('3', 32.0, 42.0, 238.0), ('Amoxyclav375Tablet', 55.0, 208.0, 238.0), ('B42493', 251.0, 308.0, 237.5), ('12/2027', 320.0, 380.0, 237.5), ('321.23', 426.0, 473.0, 237.5), ('321.23', 490.0, 540.0, 238.0)]
- row 7: `4 Atorfit CV10 Capsule B42491 12/2027 2 267.30 534.60` | boxes=[('4', 33.0, 42.0, 274.0), ('Atorfit CV10 Capsule', 52.0, 197.0, 274.0), ('B42491', 238.0, 295.0, 274.0), ('12/2027', 306.0, 368.0, 274.0), ('2', 388.0, 398.0, 274.0), ('267.30', 411.0, 461.0, 274.0), ('534.60', 476.0, 527.0, 274.0)]
- row 8 [FOOTER]: `Subtotal:Rs.1410.15` | boxes=[('Subtotal:Rs.1410.15', 621.0, 773.0, 337.5)]
- row 9 [FOOTER]: `GST(5%):Rs.70.51` | boxes=[('GST(5%):Rs.70.51', 619.0, 762.0, 361.0)]
- row 10 [FOOTER]: `Discount:Rs.0.00` | boxes=[('Discount:Rs.0.00', 620.0, 748.0, 386.0)]
- row 11 [FOOTER]: `GrandTotal:Rs.1480.66` | boxes=[('GrandTotal:Rs.1480.66', 620.0, 786.0, 410.0)]
### Ground Truth Items:
- 1: `Atorfit CV 10 Capsule` | batch=B42491 exp=12/2027 qty=2 rate=267.30 amt=534.60
- 2: `Avil 25 Tablet` | batch=B42492 exp=12/2027 qty=2 rate=9.86 amt=19.72
- 3: `Amoxyclav 375 Tablet` | batch=B42493 exp=12/2027 qty=1 rate=321.23 amt=321.23
- 4: `Atorfit CV 10 Capsule` | batch=B42491 exp=12/2027 qty=2 rate=267.30 amt=534.60
### Extracted Items:
- 1: `AtorfitCV10Capsule` | batch=B42491 exp=12/2027 qty=2 rate=267.30 amt=534.60
- 2: `Avil 25Tablet` | batch=B42492 exp=12/2027 qty=2 rate=9.86 amt=19.72
- 3: `Amoxyclav375Tablet` | batch=B42493 exp=None qty=1 rate=321.23 amt=321.23
- 4: `Atorfit CV10 Capsule` | batch=B42491 exp=12/2027 qty=2 rate=267.30 amt=534.60

## bill_052.json (extracted 3/3, unparsed=0)
### OCR Rows:
- row 0: `SAMPLE-Banyan Health Store (Demo)` | boxes=[('SAMPLE-Banyan Health Store (Demo)', 32.0, 293.0, 33.0)]
- row 1: `19 FC Road,Pune,Maharashtra 411004` | boxes=[('19 FC Road,Pune,Maharashtra 411004', 31.0, 299.0, 57.5)]
- row 2: `BillNo:BG-42-052Date:2026-11-25[SYNTHETICSAMPLE]` | boxes=[('BillNo:BG-42-052Date:2026-11-25[SYNTHETICSAMPLE]', 32.0, 448.0, 85.5)]
- row 3 [HEADER]: `S.No Item Batch Exp Qty Rate Amount` | boxes=[('S.No Item', 31.0, 103.0, 130.0), ('Batch', 193.0, 235.0, 129.5), ('Exp', 250.0, 277.0, 130.5), ('Qty', 301.0, 329.0, 130.0), ('Rate', 347.0, 382.0, 130.0), ('Amount', 394.0, 452.0, 130.0)]
- row 4: `1 Atorlip10Tablet C42521 12/2027 1 89.15 89.15` | boxes=[('1', 32.0, 41.0, 165.5), ('Atorlip10Tablet', 54.0, 169.0, 165.5), ('C42521', 221.0, 278.0, 165.5), ('12/2027', 289.0, 350.0, 165.5), ('1', 371.0, 380.0, 165.5), ('89.15', 397.0, 439.0, 165.5), ('89.15', 455.0, 499.0, 165.5)]
- row 5: `2 Ascoril LSJuniorSyrup B42522 12/2027 2 86.40 172.80` | boxes=[('2', 33.0, 42.0, 202.0), ('Ascoril LSJuniorSyrup', 56.0, 210.0, 202.0), ('B42522', 246.0, 303.0, 201.5), ('12/2027', 311.0, 376.0, 200.5), ('2', 396.0, 407.0, 201.5), ('86.40', 422.0, 462.0, 201.5), ('172.80', 479.0, 529.0, 201.5)]
- row 6: `3 Akt 4 Kit B42523 12/2027 3 22.23 66.69` | boxes=[('3', 32.0, 42.0, 238.5), ('Akt 4 Kit', 54.0, 113.0, 237.5), ('B42523', 189.0, 246.0, 237.5), ('12/2027', 258.0, 318.0, 237.5), ('3', 339.0, 350.0, 238.5), ('22.23', 365.0, 406.0, 238.0), ('66.69', 424.0, 467.0, 237.5)]
- row 7 [FOOTER]: `Subtotal:Rs.328.64` | boxes=[('Subtotal:Rs.328.64', 620.0, 765.0, 301.0)]
- row 8 [FOOTER]: `GST (5%):Rs.16.43` | boxes=[('GST (5%):Rs.16.43', 620.0, 763.0, 325.0)]
- row 9 [FOOTER]: `Discount:Rs.0.00` | boxes=[('Discount:Rs.0.00', 620.0, 748.0, 350.0)]
- row 10 [FOOTER]: `Grand Total:Rs.345.07` | boxes=[('Grand Total:Rs.345.07', 621.0, 776.0, 373.0)]
### Ground Truth Items:
- 1: `Atorlip 10 Tablet` | batch=C42521 exp=12/2027 qty=1 rate=89.15 amt=89.15
- 2: `Ascoril LS Junior Syrup` | batch=B42522 exp=12/2027 qty=2 rate=86.40 amt=172.80
- 3: `Akt 4 Kit` | batch=B42523 exp=12/2027 qty=3 rate=22.23 amt=66.69
### Extracted Items:
- 1: `Atorlip10Tablet` | batch=C42521 exp=12/2027 qty=1 rate=89.15 amt=89.15
- 2: `Ascoril LSJuniorSyrup` | batch=B42522 exp=12/2027 qty=2 rate=86.40 amt=172.80
- 3: `Akt 4 Kit` | batch=B42523 exp=12/2027 qty=3 rate=22.23 amt=66.69
