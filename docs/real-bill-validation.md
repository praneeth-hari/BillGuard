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
3. Run each one locally against the full reference database:

   ```powershell
   cd backend
   .venv\Scripts\activate
   python -m pipeline.cli check-image ..\eval\real_private\bill_a.jpg --db data\raw\dev.sqlite
   ```

4. Read the bill yourself and fill in this table in your own notes (do not commit it with real shop names):

   | Bill | Lines on bill | Lines read correctly | Flags raised | Flags that were right | Flags that were wrong | Missed by BillGuard |
   |---|---:|---:|---:|---:|---:|---:|
   | A | | | | | | |

5. Count a flag as **right** only if you checked the printed MRP or the official price yourself.

## What to report

Report honestly, even if it is worse than the synthetic results:

- lines read correctly out of lines on the bills (compare with 70.5% on synthetic bills);
- number of overcharge flags that were wrong (the target is zero);
- the most common reading mistakes (for example, a column merged with the next one).

A good sentence for the README or report: *"On N real bills (details blurred, not stored in the repository), BillGuard read X of Y lines correctly and raised Z overcharge flags, W of which were wrong."*
