# Reference Data for Single-Container Demo (`backend/data/reference/`)

- **`nppa_ceiling_2020-09.csv`**: Parsed NPPA ceiling price rows (DPCO 2013, effective `2020-09-30`) from the official National Pharmaceutical Pricing Authority (NPPA) ceiling price list (`https://www.nppa.gov.in/`). This is public Government of India regulatory price data.
- Columns: `formulation,strength,form,unit,ceiling_price,order_no,effective_date`.
- Used at Docker build time by `backend/Dockerfile.render` to populate `/app/reference.sqlite`.
