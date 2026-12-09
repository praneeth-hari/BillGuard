# Checking BillGuard on a few real bills

BillGuard is tested on synthetic bills. A handful of real bills shows how it behaves on real fonts, folds and phone photos. Follow these rules so that no personal data ever reaches the repository.

## Privacy rules

- **Never commit a real bill**, a photo of one, or its output. Keep files in a folder outside the repository, or inside `backend/uploads/` or `eval/real_private/`, both of which are git-ignored.
- **Blur before you use it:** patient name, age, phone number, address, hospital registration number, doctor's name and signature, and any barcode or QR code. Keep the medicine names, batch, expiry, quantity, rate and amount: those are what BillGuard reads.
- **Use bills with the owner's permission.** Your own or your family's, with their consent.
- **Do not upload real bills to the public demo.** Run them locally.

## Steps

1. Photograph or scan 5–10 bills: a mix of pharmacy and hospital bills, printed and phone-photographed.
2. Blur the personal details, as above, then save them to `eval/real_private/` (git-ignored).
3. Run them all locally against the full reference database. The report is printed to the terminal only and nothing is written to disk:

   ```powershell
   backend\.venv\Scripts\python.exe -m eval.check_real_bills
   ```

   It lists every line BillGuard read (name, quantity, rate, amount), every row it could not understand, and every flag with its message.

   To get counts you can quote, label each bill and score it (numbers only, nothing from the bill is printed):

   ```powershell
   backend\.venv\Scripts\python.exe -m eval.score_real_bills --make-labels
   # fix each eval\real_private\*.labels.json by hand against the paper bill, then:
   backend\.venv\Scripts\python.exe -m eval.score_real_bills
   ```

   `--make-labels` writes a draft label file from what BillGuard read; correct it so it holds what the paper bill says, and add under `real_overcharges` each overcharge you verified yourself (check name and line number). The label files stay in the git-ignored folder.

4. Read the bill yourself and fill in this table in your own notes (do not commit it with real shop names):

   | Bill | Lines on bill | Lines read correctly | Flags raised | Flags that were right | Flags that were wrong | Missed by BillGuard |
   |---|---:|---:|---:|---:|---:|---:|
   | A | | | | | | |

5. Count a flag as **right** only if you checked the printed MRP or the official price yourself.

## What to report

Report honestly, even if it is worse than the synthetic results:

- lines read correctly out of lines on the bills (compare with 87.2% on synthetic bills);
- number of overcharge flags that were wrong (the target is zero);
- the most common reading mistakes (for example, a column merged with the next one).

A good sentence for the README or report: *"On N real bills (details blurred, not stored in the repository), BillGuard read X of Y lines correctly and raised Z overcharge flags, W of which were wrong."*

## What the first real-bill trial showed

A first trial on five public sample bills (pharmacy and hospital layouts) found that BillGuard originally assumed the last three numbers on a row were quantity, rate and amount. Real bills put pack size, HSN, discount and tax columns around them, print MRP instead of rate, wrap long product names over two lines, and write expiry as `Jun-2019` or `4/25`. BillGuard now reads the header row, learns where each column sits, and reads each box under its column (`backend/pipeline/extraction/columns.py`). A line is trusted only when quantity x rate (or x rate / pack size) reproduces the printed amount; otherwise it gets number confidence 0 and every price check says "couldn't verify". Rows without a readable product name are left unread rather than guessed.

The 87.2% lines-read figure is for the synthetic layout. Real layouts and very blurry photos read less reliably, and that is stated plainly in the README.
