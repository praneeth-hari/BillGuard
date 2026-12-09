# BillGuard

**AI auditor for Indian hospital and pharmacy bills.** Upload a photo or PDF of a bill; BillGuard reads the line items, checks each medicine against official government prices, flags possible overcharges with evidence, and drafts a complaint you can send yourself.

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)
[![CI](https://github.com/praneeth-hari/BillGuard/actions/workflows/ci.yml/badge.svg)](https://github.com/praneeth-hari/BillGuard/actions/workflows/ci.yml)

## Live demo

- **Web app:** <https://billguard-web.onrender.com> (click **Try a sample bill**)
- **API health:** <https://billguard-api-lbh8.onrender.com/health>

The demo runs on Render's free plan: the API sleeps after 15 minutes idle, so the first request can take 30–60 seconds, and a bill takes about 1–2.5 minutes to read on its 0.1 CPU. Do not upload real patient bills to the public demo.

The public demo runs in **single-container inline mode** (`TASK_RUNNER=inline` with SQLite, see [`render.yaml`](render.yaml) and [`docs/deploy.md`](docs/deploy.md)), whereas [`deploy/docker-compose.yml`](deploy/docker-compose.yml) shows the full multi-service architecture (PostgreSQL, Redis, Celery worker, Celery beat, and Nginx frontend).

## Why

Patients in India rarely know whether a pharmacy or hospital bill is fair. Official reference prices exist (NPPA ceiling prices under DPCO 2013, Jan Aushadhi generic prices, printed MRPs), but checking a long bill against them by hand is slow and confusing. BillGuard does the checking and shows its working for every flag, so the user can decide what to do.

## Architecture

### System architecture

```mermaid
flowchart TB
    B["Browser<br/>React PWA<br/>EN / HI / TE"]
    C["Caddy<br/>HTTPS reverse proxy"]
    API["FastAPI API<br/>POST /bills · GET /bills/{id}"]
    R[["Redis queue"]]
    W["Celery worker<br/>OCR → extract → match → rules"]
    BT["Celery beat<br/>cleanup every 15 min"]
    AI["LLM guard → Ollama<br/>qwen2.5:3b-instruct (optional)"]
    REF["Reference data<br/>NPPA · Jan Aushadhi · medicine dataset"]

    subgraph STORE["Storage"]
        direction LR
        PG[("PostgreSQL<br/>bills, flags, reference prices")]
        FS[("File store<br/>uploads, deleted after 24 h")]
    end

    B --> C --> API
    API -- "save bill + file" --> STORE
    API -- "enqueue job" --> R --> W
    W -- "read file, save results" --> STORE
    W -. "messy lines only" .-> AI
    BT -- "delete expired" --> STORE
    REF -- "ingestion CLI" --> STORE

    classDef core fill:#E8F0FD,stroke:#1F5FD1,color:#0F1E3D
    classDef store fill:#EAF7EE,stroke:#2E8B57,color:#0F1E3D
    classDef ai fill:#FFF4E0,stroke:#D98E04,color:#0F1E3D
    class API,W,BT,R core
    class PG,FS,REF store
    class AI ai
    class B,C core
```

Everything except Caddy runs on a private Docker network. The API, worker, beat, PostgreSQL and Redis are defined in [`deploy/docker-compose.yml`](deploy/docker-compose.yml).

### How a bill is checked

```mermaid
flowchart TD
    U["Upload<br/>JPG / PNG / PDF"] --> V["Validate<br/>type by magic bytes, max 10 MB"]
    V --> OCR["OCR<br/>RapidOCR + image preprocessing"]
    OCR --> EX["Line-item extraction<br/>columns, footer, totals"]
    EX --> M["Drug matching<br/>exact, then fuzzy, min score 0.85"]
    M --> RE["Rules engine<br/>5 deterministic checks"]
    RE --> RES["Results with evidence<br/>overcharge / review / couldn't verify"]
    RES --> CP["Complaint draft EN / HI / TE<br/>user sends it themselves"]

    EX -. "row could not be parsed" .-> LG["LLM guard + Ollama<br/>validated JSON only"]
    LG -. "valid" .-> M
    LG -. "invalid" .-> CV1["couldn't verify"]
    M -. "OCR < 0.80 or match < 0.85" .-> CV2["couldn't verify<br/>no money amount"]

    classDef step fill:#E8F0FD,stroke:#1F5FD1,color:#0F1E3D
    classDef ai fill:#FFF4E0,stroke:#D98E04,color:#0F1E3D
    classDef safe fill:#F1F1F1,stroke:#9A9A9A,color:#333333
    class U,V,OCR,EX,M,RE,RES,CP step
    class LG ai
    class CV1,CV2 safe
```

Job states recorded for every bill:
`uploaded → queued → ocr → extracting → matching → checking → done` (or `failed` after 3 retries, with the error recorded).

## Design principles

1. **Rules decide, the LLM reads.** Overcharges are decided by deterministic, tested rules. The LLM only helps read messy lines and (later) word the complaint.
2. **Every flag has evidence.** The bill line, the rule, the reference price, its source and version, the formula and the amount.
3. **Uncertain means "couldn't verify", never an accusation.** OCR confidence below 0.80 or drug-match score below 0.85 gives a `couldnt_verify` result with no money amount.
4. **The user stays in control.** BillGuard drafts complaints; it never sends them.
5. **Privacy by default.** Uploaded files are deleted after 24 hours. No real patient data in the repo.
6. **Measured.** A labelled set of synthetic bills with planted errors defines "works".

## The six checks

| Check | Flags when | Severity | Money counted |
|---|---|---|---|
| `arithmetic` | qty × unit price ≠ line amount (± ₹1), or lines don't add up to the bill total | overcharge | the difference |
| `above_mrp` | charged unit price > MRP printed on the bill (read when the bill has both an MRP and a Rate column; an MRP from the medicine dataset gives "review" only, because it may be out of date) | overcharge | (price − MRP) × qty |
| `ceiling_price` | medicine is an NPPA scheduled formulation and unit price > ceiling price + allowed GST | overcharge | (price − allowed) × qty |
| `duplicate` | same medicine, same date, same batch (1-character OCR tolerance) billed twice | review | not counted |
| `generic_saving` | a cheaper Jan Aushadhi equivalent exists with the same composition, strength, form and unit type (compared per unit) | info | shown as possible saving |
| `expiry` | the printed expiry month ends before the bill date (review) or within 60 days of it (info); skipped when OCR is unsure or the date looks like a misread | review / info | not counted |

All money is `Decimal`, rounded half-up to 2 places. The total possible overcharge takes the largest price check per line plus arithmetic errors, so one rupee is never counted twice.

## Results so far

**In short (9 December 2026, branch `next`).** All figures are for **synthetic bills**; BillGuard has not yet been scored on a labelled set of real bills.

| Setup | Bills | Lines read correctly | Overcharge precision | Overcharge recall |
|---|---:|---:|---:|---:|
| CI gate on GitHub (one reader), CI set | 54 | 151 / 171 (88.3%) | 1.000 | 0.556 |
| Local with the second reader, full set | 108 | 346 / 366 (94.5%) | 1.000 | 0.667 |

The test bills were rebuilt on 9 December 2026 against the April 2026 NPPA prices, with the pack size printed on the ceiling-price bills as real bills do, so these figures are not comparable with earlier ones (the hosted demo on `main` still uses the older set and prices).

No false alarms in any setup. Recall is deliberately low for two checks: synthetic bills print no MRP, and an MRP taken from the medicine dataset may be out of date, so `above_mrp` there gives "review" with no rupee amount. `ceiling_price` now uses the NPPA list effective 1 April 2026 and can give a rupee amount when the bill prints the pack size. `above_mrp` "review" is not counted as a rupee overcharge. The history below explains how the reading figures were reached.

**Two readers (2 December 2026):** BillGuard now reads every bill with two independent OCR engines: RapidOCR and OCRia-nano (LlamaIndex, run locally through LiteParse; see [third-party notices](docs/third-party-notices.md)). Where they agree the line is kept; where they differ, the reading whose quantity x rate reproduces the amount wins; when they differ and neither adds up, the line becomes "couldn't verify". Lines read correctly rose from 87.2% to 97.3% on the 108-bill set (poor scans 72.1% to 95.1%) and overall recall from 0.528 to 0.611, with precision 1.000 and no false alarms. This needs the optional `second-reader` extra (`pip install -e "backend[second-reader]"`, about 70 MB of model files); without it BillGuard falls back to the first reader alone. The hosted demo runs on the first reader only because of its 512 MB memory limit.

**Reading improvements with one reader (2 December 2026):** lines read correctly rose from 70.5% to 87.2% on the 108-bill set (poor scans 42.6% to 72.1%), and overall recall from 0.486 to 0.528, with precision still 1.000. The gains came from repairing common OCR slips with fixed rules (a header with a misread letter, a name that swallowed its batch and expiry, decimals fused or split by a space, a quantity glued to the rate when quantity x rate reproduces the amount) and from matching names whose spaces were lost. Every price check now also treats a poorly read number column as "couldn't verify". Tried and rejected: a trained drug-name matcher (the matcher already resolved 99.7% of readable names, with no wrong matches), a learned layout classifier (the remaining misses are missing or misread cells), and image clean-up before OCR (removing speckle also removed decimal points and sharpening corrupted digits, so poor scans read worse: 78 and 76 of 122 lines against 88).

**Real bill layouts:** the figures above are for the synthetic bill layout. A trial on public sample bills showed real bills add pack-size, HSN, discount and tax columns, print MRP instead of rate, wrap product names and write expiry as `Jun-2019`. BillGuard now reads the header row and places each value under its column; a line is trusted only when quantity x rate (or / pack size) reproduces the printed amount, otherwise it says "couldn't verify". Very blurry photos and rows with no readable name are still left unread.

Evaluated on **108 synthetic bill images** (`full` set: 6 scenarios × 3 image qualities × 6 seeds, including 10-line clean bills and mixed pharmacy + hospital-service bills) from [`eval/generator`](eval/generator), with `autocontrast` preprocessing on and the LLM fallback off. Full report: [`eval/results/latest.md`](eval/results/latest.md).

| Image quality | Lines read correctly |
|---|---:|
| Clean | 121 / 122 (99.2%) |
| Phone photo | 115 / 122 (94.3%) |
| Poor scan | 110 / 122 (90.2%) |
| **Overall** | **346 / 366 (94.5%)** |

| Check (overcharge flags) | Planted | Precision | Recall | Review | Couldn't verify |
|---|---:|---:|---:|---:|---:|
| `above_mrp` | 18 | 1.000 | 0.000 | 13 | 5 |
| `arithmetic` | 36 | 1.000 | 0.917 | 0 | 3 |
| `ceiling_price` | 18 | 1.000 | 0.833 | 0 | 3 |
| **Overall** | **72** | **1.000** | **0.667** | **13** | **11** |

| Safety metric | Result |
|---|---:|
| False alarms on clean bills | **0 / 9 (0.0%)** |
| Overall false alarms | **0 / 64 (0.0%)** |
| Average time per bill | about 4.7 s with two readers |
| Backend / Frontend unit / Browser end-to-end tests | 179 / 45 / 3 passing |

Note on `ceiling_price` (0.833): 15 of 18 caught; the other 3 are "couldn't verify" where the medicine's pack size or unit could not be settled. These bills print the pack size, which many real bills do not; without it the check does not guess. References older than 400 days are still downgraded to `review` (the April 2026 list stays current until about May 2027). Note on `above_mrp` recall (0.000): the synthetic bills print no MRP; since 8 December 2026 an MRP looked up in the medicine dataset only produces `review`, because it may be out of date (until then these 15 were counted as caught). Poor scans remain the hardest to read (90.2%).

**What-if (not the product's behaviour):** `python -m eval.sensitivity_ceiling --set full` lifts the age limit for the ceiling check in memory only. Since the April 2026 list was loaded this what-if is no longer needed: it gives the same result as the product (15 of 18). The limit that remains is the pack size: when a medicine is sold in several pack sizes and the bill prints none, BillGuard does not guess. Before 9 December it picked the pack size that best fitted the billed price, which flattered this figure.

## Web app

- **Price report:** results read like a lab report. Each medicine shows what you paid, the allowed price as a range bar (red above the limit, green within, dashed when it could not be checked) and a High / Within / Not checked badge. Every row shows its source.
- **Languages:** the full interface is available in English, Hindi and Telugu. Translations were drafted by machine and reviewed by native speakers ([`docs/translation-review.md`](docs/translation-review.md)).
- **Complaint drafts:** edit and copy the text; BillGuard never sends it. A "Where to send it" section lists the official channels that fit the bill (NPPA helpline for price issues, the state Drugs Control department for an expired pack, the National Consumer Helpline 1915, and the District Consumer Commission).
- **Plain-language explanations:** each flag has a "What does this mean?" note with what the user can do, written from fixed text (no AI model).
- **Ask about your bill:** six fixed questions (why flagged, how much back, what could not be checked, how to save, what next, is my bill stored) answered only from the report. It is not a chatbot and cannot make anything up.
- **Complaint tone:** polite or firm. Both use the same facts; the firm one asks for a written reply and names the NPPA helpline, the Pharma Jan Samadhan portal and the District Consumer Commission.
- **Complaint evidence in your language:** the evidence lines in Hindi and Telugu drafts are now in Hindi and Telugu.
- **Listen:** a button reads the summary aloud in English, Hindi or Telugu using the browser's own voices; nothing is sent anywhere.
- **"How accurate is this?" page** (`/accuracy`): shows the measured results, including the weak spots. Regenerate its data with `python -m eval.export_accuracy` after an evaluation run.
- **Share and save:** a `/bills/<id>` link reopens a result while the bill is still stored (24 h), and "Download report" prints a PDF.
- **Photo help:** tips plus a quick image-quality check before upload.
- **Works with poor networks:** uploads made offline are queued on the device and sent when the connection returns.
- **History on this device:** the last 5 results are kept in `localStorage`; there is no login.
- **Accessible:** range bars have screen-reader labels; the interface is keyboard-friendly.

### Lighthouse (mobile emulation, 2026-12-02)

| Page | Performance | Accessibility | Best Practices | SEO |
|---|---:|---:|---:|---:|
| Upload | 99 | 100 | 100 | 100 |
| Report | 99 | 100 | 100 | 100 |

Details: [`docs/lighthouse.md`](docs/lighthouse.md).

## Tech stack

| Layer | Tools |
|---|---|
| API | FastAPI, Pydantic, Uvicorn |
| Database | PostgreSQL 16, SQLAlchemy 2, Alembic (SQLite for local tests) |
| Jobs | Celery, Redis |
| Reading bills | RapidOCR (ONNX Runtime), Pillow, pdfplumber, pypdfium2 |
| Matching | rapidfuzz |
| LLM (optional) | Ollama with `qwen2.5:3b-instruct`, behind a validating guard |
| Web app | React 19, Vite, TypeScript, installable PWA, English / Hindi / Telugu interface, offline upload queue |
| Testing | pytest, Vitest + Testing Library, Playwright (Chromium), Lighthouse |
| Ops | Docker Compose, Caddy, GitHub Actions CI, Render demo |

## Quick start

### 1. Run the tests

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
pytest -q
```

### 2. Check a sample bill from the command line

Load reference data first (raw files are not committed; see Data sources), then:

```powershell
python -m data.ingest medicines --file data/raw/<medicine-dataset-file> --version <label>
python -m data.ingest ceiling --file data/reference/nppa_ceiling_2026-04.csv --version nppa-wpi-2026-04
python -m pipeline.cli check samples/overcharged_bill.json --db data/raw/dev.sqlite
python -m pipeline.cli check-image ../eval/sample_bills/bill_002.png --db data/raw/dev.sqlite
```

Each line prints its flags with full evidence, followed by the total possible overcharge.

### 3. Run the web app

```powershell
cd frontend
npm install
npm run dev      # http://localhost:5173, proxies the API on :8000
npm test         # unit tests
npm run test:e2e # Playwright end-to-end tests
```

### 4. Run the full stack with Docker

```powershell
copy .env.example .env
docker compose --env-file .env -f deploy/docker-compose.yml up -d --build
docker compose --env-file .env -f deploy/docker-compose.yml exec api alembic upgrade head
curl.exe -F "file=@eval/sample_bills/bill_002.png" http://localhost:8000/bills
curl.exe http://localhost:8000/bills/1
```

`POST /bills` returns `{"bill_id": 1, "status": "queued"}`; poll `GET /bills/{id}` until `status` is `done` to see line items, flags with evidence and totals.

## API

| Method | Path | Purpose | Status |
|---|---|---|---|
| POST | `/bills` | Upload a bill (JPG/PNG/PDF, ≤ 10 MB, rate limited) | ✅ |
| GET | `/bills/{id}` | Status, line items, flags, totals | ✅ |
| POST | `/bills/{id}/complaint` | Draft a complaint in `en`, `hi` or `te` | ✅ |
| GET | `/health` | Liveness | ✅ |

Errors returned to clients never include stack traces.

## Data sources

| Source | Used for | Notes |
|---|---|---|
| NPPA ceiling prices (DPCO 2013) | `ceiling_price` | Official PDF from nppa.gov.in. The list loaded is the April 2026 revision (order S.O. 1575(E)); 12 medicines changed by later orders are held back, and a reference older than 400 days is shown as "review" instead of an amount. |
| Jan Aushadhi (PMBJP) product list | `generic_saving` | Official product list from janaushadhi.gov.in (2,100 priced products loaded). Matched by composition, strength, form and unit type; shown as information, never as an accusation. |
| [Indian Medicine Dataset](https://github.com/junioralive/Indian-Medicine-Dataset) | brand → composition, strength, pack size, MRP | About 254,000 brands, MIT licence. |

Every flag stores the dataset version and effective date it used. Raw data files live in `backend/data/raw/` and are not committed.

## Privacy

- Uploaded files are stored under random names and deleted after 24 hours by a scheduled job.
- The repository contains only synthetic bills with fictional shop names; no real patient data.
- Bill text is treated as untrusted data by the LLM guard, never as instructions.
- Complaints are drafts. BillGuard never sends anything on the user's behalf.

## Project status

| Phase | Scope | Status |
|---|---|---|
| 0 | Design, repository setup | ✅ Done |
| 1 | Reference data and rules engine | ✅ Done |
| 2 | OCR, extraction, LLM guard, job pipeline, upload API | ✅ Done |
| 3 | Web app, complaint drafts (EN/HI/TE) | ✅ Done |
| 4 | Larger test set, evaluation, CI | ✅ Done |
| 5 | Deployment and public demo | ⏳ In progress |
| 6 | Report, video, submission | ⏳ Planned |

## Repository layout

```text
frontend/       React + Vite PWA, Vitest and Playwright tests
backend/
  app/          FastAPI app, routers, storage
  pipeline/     ocr, extraction, matching, rules, llm_guard, cli
  workers/      Celery app and tasks
  data/         reference-data ingestion
  tests/
eval/           synthetic bill generator, sample bills, evaluation results
deploy/         docker-compose
render.yaml     one-click demo deployment
docs/           design.md, build-plan.md
```

Design details: [`docs/design.md`](docs/design.md). How to test on a few real bills without leaking personal data: [`docs/real-bill-validation.md`](docs/real-bill-validation.md).

## How it was built

BillGuard was built for the OpenAI × GeeksforGeeks **Build with Codex** hackathon. The design, rules, test set and review of every change are by the author; an AI coding assistant was used to write code from step-by-step prompts, and every step was checked by running the tests, the evaluation and the app itself. The deterministic rules, the synthetic evaluation set and its published thresholds are the evidence that it works, not the assistant.

## License

[MIT](LICENSE)
