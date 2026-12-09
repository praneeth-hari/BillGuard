# Reference Data for Single-Container Demo (`backend/data/reference/`)

- **`nppa_ceiling_2020-09.csv`**: Parsed NPPA ceiling price rows (DPCO 2013, effective `2020-09-30`) from the official National Pharmaceutical Pricing Authority (NPPA) ceiling price list (`https://www.nppa.gov.in/`). Public Government of India regulatory price data.
  - Columns: `formulation,strength,form,unit,ceiling_price,order_no,effective_date`.
- **`janaushadhi_2026-12.csv`**: Jan Aushadhi (PMBJP) generic medicine product list from the official Pharmaceuticals & Medical Devices Bureau of India portal (`https://janaushadhi.gov.in/`), downloaded **1 Dec 2026** (`2,100` rows with positive MRP). Public Government of India data.
  - Columns: `Sr No,Drug Code,Generic Name,Unit Size,MRP,Group Name`.
- Used at Docker build time by `backend/Dockerfile.render` to populate `/app/reference.sqlite`, and by `deploy/load_reference_data.ps1` for the Docker Compose stack.
- **`nppa_ceiling_2026-04.csv`**: NPPA ceiling prices for 767 scheduled formulations (NLEM 2022), S.O. 1575(E) dated 25.03.2026, effective `2026-04-01`, extracted by `python -m data.extract_nppa_wpi`. Every price agrees between the Hindi and English tables of the notification. 12 rows are held back (`excluded_reason`) because later NPPA orders changed them. Hand-checked against the PDF on 9 December 2026 (a 40-row sample). The Docker build loads this file instead of the 2020 one.
