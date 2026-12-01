# Reference Data CI Subset

This directory contains a minimal, committed subset of reference medicine and NPPA ceiling-price rows used by the synthetic bills in `eval/sample_bills/` so CI can run without the full `backend/data/raw/` datasets.

## Contents

- `drugs.json` — Subset of `drugs` rows referenced by `eval/sample_bills/bill_*.json`.
- `ceiling_prices.json` — Matching `ceiling_prices` rows by `(formulation, strength, form)`.
- `export_subset.py` — Script to regenerate both JSON files from `backend/data/raw/dev.sqlite`:
  ```bash
  python backend/tests/fixtures/reference_subset/export_subset.py
  ```

## Attribution & Licences

- **Indian Medicine Dataset (`drugs.json`):** Derived from the open-source *A-Z Indian Medicine Dataset* (`junioralive/Indian-Medicine-Dataset`), distributed under the **MIT License**. Original `source_version` metadata is preserved on every row.
- **NPPA Ceiling Prices (`ceiling_prices.json`):** Derived from official National Pharmaceutical Pricing Authority (NPPA) DPCO 2013 ceiling price notifications (`nppa.gov.in`, Government of India public regulatory orders), preserving `order_no`, `effective_date`, and `source_version`.
