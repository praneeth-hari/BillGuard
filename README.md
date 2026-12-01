# BillGuard

**AI auditor for Indian hospital and pharmacy bills.** Upload a photo or PDF of a bill; BillGuard reads the line items, checks each medicine against official government prices, flags possible overcharges with evidence, and drafts a complaint you can send yourself.

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)
<!-- CI badge: added when GitHub Actions is set up (Phase 4) -->

## Why

Patients in India rarely know whether a pharmacy or hospital bill is fair. Official reference prices exist (NPPA ceiling prices under DPCO 2013, Jan Aushadhi generic prices, printed MRPs), but checking a long bill against them by hand is slow and confusing. BillGuard does the checking and shows its working for every flag, so the user can decide what to do.

## Architecture

### System architecture

```mermaid
flowchart LR
    subgraph USER["User"]
        B["Browser<br/>React PWA (planned)"]
    end

    subgraph EDGE["Edge"]
        C["Caddy<br/>reverse proxy + TLS (planned)"]
    end

    subgraph APP["Application"]
        API["FastAPI API<br/>POST /bills<br/>GET /bills/{id}"]
    end

    subgraph STORE["Storage"]
        PG[("PostgreSQL<br/>bills, line items, flags,<br/>reference data")]
        FS[("File store<br/>uploads, deleted after 24 h")]
    end

    subgraph JOBS["Async jobs"]
        R[["Redis queue"]]
        W["Celery worker<br/>audit pipeline"]
        BT["Celery beat<br/>scheduled cleanup"]
    end

    subgraph AI["AI (optional)"]
        LG["LLM guard"]
        O["Ollama<br/>qwen2.5:3b-instruct"]
    end

    subgraph REF["Reference data"]
        D1["NPPA ceiling prices"]
        D2["Jan Aushadhi list"]
        D3["Indian medicine dataset"]
        ING["Ingestion CLI"]
    end

    B --> C --> API
    API --> PG
    API --> FS
    API -- "enqueue job" --> R --> W
    W --> FS
    W --> PG
    W -. "messy lines only" .-> LG -.-> O
    BT -- "delete expired" --> FS
    BT -- "delete expired" --> PG
    D1 & D2 & D3 --> ING --> PG

    classDef user fill:#E8F0FD,stroke:#1F5FD1,color:#0F1E3D
    classDef store fill:#EAF7EE,stroke:#2E8B57,color:#0F1E3D
    classDef ai fill:#FFF4E0,stroke:#D98E04,color:#0F1E3D
    classDef planned fill:#F1F1F1,stroke:#9A9A9A,color:#555555,stroke-dasharray:4 3
    class API,W,BT user
    class PG,FS,R,ING,D1,D2,D3 store
    class LG,O ai
    class B,C planned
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
    RES --> CP["Complaint draft EN / HI / TE<br/>user sends it themselves (planned)"]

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

## The five checks

| Check | Flags when | Severity | Money counted |
|---|---|---|---|
| `arithmetic` | qty × unit price ≠ line amount (± ₹1), or lines don't add up to the bill total | overcharge | the difference |
| `above_mrp` | charged unit price > MRP per unit | overcharge | (price − MRP) × qty |
| `ceiling_price` | medicine is an NPPA scheduled formulation and unit price > ceiling price + allowed GST | overcharge | (price − allowed) × qty |
| `duplicate` | same medicine, same date, same batch (1-character OCR tolerance) billed twice | review | not counted |
| `generic_saving` | a cheaper Jan Aushadhi equivalent exists | info | shown as possible saving |

All money is `Decimal`, rounded half-up to 2 places. The total possible overcharge takes the largest price check per line plus arithmetic errors, so one rupee is never counted twice.

## Results so far

Evaluated on **54 synthetic bill images** from [`eval/generator`](eval/generator) (6 error scenarios × 3 image qualities × 3 seeds), with image preprocessing on and the LLM fallback off. Full report: [`eval/results/latest.md`](eval/results/latest.md).

| Image quality | Lines read correctly |
|---|---:|
| Clean | 50 / 57 (87.7%) |
| Phone photo | 48 / 57 (84.2%) |
| Poor scan | 25 / 57 (43.9%) |
| **Overall** | **123 / 171 (71.9%)** |

| Safety metric | Result |
|---|---:|
| False alarms on clean bills | **0 / 9 (0%)** |
| Average time per bill | 4.9 s |
| Backend tests | 77 passing |

Known gaps: poor scans are still hard to read; ceiling-price errors show as "review" because the NPPA list in use is dated 2020 (see Data sources).

## Tech stack

| Layer | Tools |
|---|---|
| API | FastAPI, Pydantic, Uvicorn |
| Database | PostgreSQL 16, SQLAlchemy 2, Alembic (SQLite for local tests) |
| Jobs | Celery, Redis |
| Reading bills | RapidOCR (ONNX Runtime), Pillow, pdfplumber, pypdfium2 |
| Matching | rapidfuzz |
| LLM (optional) | Ollama with `qwen2.5:3b-instruct`, behind a validating guard |
| Web app (planned) | React, Vite, TypeScript, PWA |
| Ops | Docker Compose, Caddy (planned) |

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
python -m data.ingest ceiling --file data/raw/nppa_ceiling_list.pdf --version nppa-dpco-2020-09
python -m pipeline.cli check samples/overcharged_bill.json --db data/raw/dev.sqlite
python -m pipeline.cli check-image ../eval/sample_bills/bill_002.png --db data/raw/dev.sqlite
```

Each line prints its flags with full evidence, followed by the total possible overcharge.

### 3. Run the full stack with Docker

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
| POST | `/bills/{id}/complaint` | Draft a complaint in `en`, `hi` or `te` | ⏳ |
| GET | `/health` | Liveness | ✅ |

Errors returned to clients never include stack traces.

## Data sources

| Source | Used for | Notes |
|---|---|---|
| NPPA ceiling prices (DPCO 2013) | `ceiling_price` | Official PDF from nppa.gov.in. The list loaded now is dated 30 Sep 2020, so BillGuard marks these flags as "review" (reference older than 400 days) instead of claiming an amount. |
| Jan Aushadhi (PMBJP) product list | `generic_saving` | Official list from janaushadhi.gov.in. |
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
| 3 | Web app, complaint drafts (EN/HI/TE) | ⏳ In progress |
| 4 | Larger test set, evaluation, CI | ⏳ Planned |
| 5 | Deployment and public demo | ⏳ Planned |
| 6 | Report, video, submission | ⏳ Planned |

## Repository layout

```text
backend/
  app/          FastAPI app, routers, storage
  pipeline/     ocr, extraction, matching, rules, llm_guard, cli
  workers/      Celery app and tasks
  data/         reference-data ingestion
  tests/
eval/           synthetic bill generator, sample bills, evaluation results
deploy/         docker-compose
docs/           design.md, build-plan.md
```

Design details: [`docs/design.md`](docs/design.md).

## Built with Codex

BillGuard is being built with OpenAI Codex for the OpenAI × GeeksforGeeks **Build with Codex** hackathon.

## License

[MIT](LICENSE)
