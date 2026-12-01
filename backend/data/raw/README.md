# Reference Data Sources (`backend/data/raw/`)

Downloaded source files and local dev databases placed in this directory are gitignored.

## Sources

1. **Indian Medicine Dataset** (`drugs`)
   - URL: https://github.com/junioralive/Indian-Medicine-Dataset
   - Licence: MIT
   - Download: `python -m data.download_medicines`
   - Ingest: `python -m data.ingest medicines --file data/raw/<file> --version <label>`

2. **Jan Aushadhi (PMBJP) Product List** (`generics`)
   - URL: https://janaushadhi.gov.in/
   - Licence: Government of India public data
   - Ingest: `python -m data.ingest generics --file data/raw/<pmbjp>.pdf --version <label>`

3. **NPPA Ceiling Prices (DPCO 2013)** (`ceiling_prices`)
   - URL: https://www.nppa.gov.in/
   - Licence: Government of India public data
   - Ingest (PDF): `python -m data.ingest ceiling --file data/raw/<nppa_order>.pdf --version <label>`
   - Ingest (Manual CSV): `python -m data.ingest ceiling --file data/raw/nppa_manual.csv --version <label>`

## Manual NPPA CSV Format (`nppa_manual.csv`)

UTF-8 CSV with header row:

```csv
formulation,strength,form,unit,ceiling_price,order_no,effective_date
Paracetamol,500 mg,Tablet,1 Tablet,1.0000,S.O. 1234(E),2026-04-01
```

- `ceiling_price`: per-unit ceiling price excluding GST (decimal, up to 4 decimal places).
- `effective_date`: `YYYY-MM-DD` (also accepts `DD-MM-YYYY` or `DD/MM/YYYY`).
