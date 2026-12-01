# Arithmetic Misses & Unverified Lines (Full 108-Bill Set)

## Cause Counts

- **low_ocr_confidence_on_line:** 13
- **numbers_misread_as_consistent:** 5
- **bill_total_misread:** 3
- **bill_total_unparsed_or_low_ocr:** 3

## Detailed Table

| Bill | Difficulty | Line | Outcome | OCR Text | Low-Confidence Tokens | Why Not Verified |
|---|---|---|---|---|---|---|
| bill_007.json | clean | 1 | couldnt_verify | 1 AlerfixTotal TabletSR B42071 12/2027 2 235.82 491.64 | row_min=0.99 | Line 1: OCR confidence 0.75 is below 0.80; could not verify. |
| bill_008.json | phone_photo | 1 | couldnt_verify | 1 Amox 500mg Capsule 84208112/2027 1 54.43 74.43 | row_min=0.98 | Line 1: OCR confidence 0.75 is below 0.80; could not verify. |
| bill_009.json | poor_scan | 1 | missed | 2 Atropine Sulphate Injection B42092 12/2027 3 10.13 30.39 | row_min=0.98 | Extracted qty=3, rate=10.13, amt=30.39 |
| bill_011.json | phone_photo | bill_total | missed | total=None, sub=926.83, tax=46.34 | - | bill_total not flagged (tax/total misread or diff <= 1) |
| bill_012.json | poor_scan | bill_total | missed | total=None, sub=None, tax=31.85 | - | bill_total not flagged (tax/total misread or diff <= 1) |
| bill_025.json | clean | 1 | couldnt_verify | 1 Amnurite 10TabletSR B42251 12/2027 2 126.81 273.62 | row_min=0.97 | Line 1: OCR confidence 0.75 is below 0.80; could not verify. |
| bill_026.json | phone_photo | 1 | couldnt_verify | 1 Alkof Cofgel Tablet B42261 12/2027 3 25.20 95.60 | row_min=1.00 | Line 1: OCR confidence 0.75 is below 0.80; could not verify. |
| bill_027.json | poor_scan | 1 | couldnt_verify | 1 Atchol-FTablet B4227112/2027 2 88.20 196.40 | row_min=0.98 | Line 1: OCR confidence 0.75 is below 0.80; could not verify. |
| bill_029.json | phone_photo | bill_total | couldnt_verify | total=372.33, sub=330.79, tax=16.54 | - | Bill total check skipped due to OCR confidence below 0.80. |
| bill_030.json | poor_scan | bill_total | couldnt_verify | total=1139.55, sub=None, tax=53.07 | - | Bill total check skipped due to unparsed table rows. |
| bill_043.json | clean | 1 | couldnt_verify | 1 Advent625Tablet B42431 12/2027 1 201.10 221.10 | row_min=1.00 | Line 1: OCR confidence 0.75 is below 0.80; could not verify. |
| bill_044.json | phone_photo | 1 | couldnt_verify | 1 Asthakind Expectorant SugarFreeB42441 12/2027 1 57.80 77.80 | row_min=0.93 | Line 1: OCR confidence 0.75 is below 0.80; could not verify. |
| bill_045.json | poor_scan | 1 | couldnt_verify | 1 Alkof Dx Syrup B42451 12/2027 1 99.00 119.00 | row_min=0.97 | Line 1: OCR confidence 0.75 is below 0.80; could not verify. |
| bill_048.json | poor_scan | bill_total | missed | total=None, sub=439.35, tax=21.97 | - | bill_total not flagged (tax/total misread or diff <= 1) |
| bill_061.json | clean | 1 | couldnt_verify | 1 Aziderm20%Cream B42611 12/2027 1 256.50 276.50 | row_min=1.00 | Line 1: OCR confidence 0.75 is below 0.80; could not verify. |
| bill_062.json | phone_photo | 1 | missed | 2 Amaryl M 2mg Tablet PR B42622 12/2027 3 327.01 981.03 | row_min=0.99 | Extracted qty=3, rate=327.01, amt=981.03 |
| bill_063.json | poor_scan | 1 | missed | 2 Ace-ProxyvonCRTablet B42632 12/2027 2 128.93 257.86 | row_min=0.98 | Extracted qty=2, rate=128.93, amt=257.86 |
| bill_079.json | clean | 1 | couldnt_verify | 1 Ace Proxyvon Tablet B42791 12/2027 1 65.25 85.25 | row_min=0.96 | Line 1: OCR confidence 0.75 is below 0.80; could not verify. |
| bill_080.json | phone_photo | 1 | couldnt_verify | 1 Amoxyclav 375 Tablet B42801 12/2027 1 321.23 341.23 | row_min=1.00 | Line 1: OCR confidence 0.75 is below 0.80; could not verify. |
| bill_081.json | poor_scan | 1 | missed | 2 AlerfixTotalTabletSR B42812 12/2027 1 235.82 235.82 | row_min=0.93 | Extracted qty=1, rate=235.82, amt=235.82 |
| bill_097.json | clean | 1 | couldnt_verify | 1 Azulix1 MF TabletPR B4297112/2027 3 139.50 438.50 | row_min=0.95 | Line 1: OCR confidence 0.75 is below 0.80; could not verify. |
| bill_098.json | phone_photo | 1 | couldnt_verify | 1 Asthakind-P Drops B4298112/2027 3 55.80 187.40 | row_min=1.00 | Line 1: OCR confidence 0.75 is below 0.80; could not verify. |
| bill_099.json | poor_scan | 1 | couldnt_verify | 2 Akurit4Tablet B4299212/2027 2 74.34 148.68 | row_min=0.97 | Extracted qty=2, rate=74.34, amt=148.68 |
| bill_100.json | clean | bill_total | couldnt_verify | total=836.05, sub=772.43, tax=38.62 | - | Bill total check skipped due to unparsed table rows. |
