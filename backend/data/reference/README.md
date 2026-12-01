# Reference Data for Single-Container Demo (`backend/data/reference/`)

- **`nppa_ceiling_2020-09.csv`**: Parsed NPPA ceiling price rows (DPCO 2013, effective `2020-09-30`) from the official National Pharmaceutical Pricing Authority (NPPA) ceiling price list (`https://www.nppa.gov.in/`). Public Government of India regulatory price data.
  - Columns: `formulation,strength,form,unit,ceiling_price,order_no,effective_date`.
- **`janaushadhi_2026-12.csv`**: Jan Aushadhi (PMBJP) generic medicine product list from the official Pharmaceuticals & Medical Devices Bureau of India portal (`https://janaushadhi.gov.in/`), downloaded **1 Dec 2026** (`2,100` rows with positive MRP). Public Government of India data.
  - Columns: `Sr No,Drug Code,Generic Name,Unit Size,MRP,Group Name`.
- Used at Docker build time by `backend/Dockerfile.render` to populate `/app/reference.sqlite`, and by `deploy/load_reference_data.ps1` for the Docker Compose stack.
