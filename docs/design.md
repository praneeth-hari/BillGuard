# BillGuard — Design

AI auditor for Indian hospital and pharmacy bills. A user uploads a bill photo or PDF;
BillGuard extracts the line items, checks medicines against official government prices,
flags possible overcharges with evidence, and drafts a complaint the user can send.

> Status (8 Dec 2026): implemented and deployed as a public demo. Where this document and
> the code differ, the notes marked **As built** describe what actually runs.

## 1. Principles

1. **Rules decide, the LLM reads.** Overcharges are decided by deterministic, tested rules.
   The LLM only helps read messy lines and write the complaint text.
2. **Every flag has evidence.** A flag shows the bill line, the rule, the reference price,
   its source and version, and the amount.
3. **Uncertain means "couldn't verify", never an accusation.** Low OCR or matching
   confidence produces a "couldn't verify" result with no money amount.
4. **The user stays in control.** BillGuard drafts complaints; it never sends them.
5. **Privacy by default.** Uploaded files are deleted after 24 hours. No real patient data
   in the repo; tests use synthetic bills.
6. **Measured.** A labelled test set of bills with known errors is the definition of "works".

## 2. Scope

### In scope (MVP)
- Upload a bill (JPG/PNG/PDF), see progress, see results.
- Five checks (section 4).
- Evidence panel per flag; total "possible overcharge" in rupees.
- Complaint draft in English, Hindi and Telugu.
- Bill history kept on the device (last 5, 24 hours); login was cut.
- Evaluation harness with precision/recall per check.

### Out of scope
- Payments, native mobile apps, sending complaints automatically.
- Hard checks on hospital service charges (rooms, procedures). These are only highlighted
  for the user to review, because they have no fixed legal price.

## 3. Architecture

```
Browser (React PWA)
   │ HTTPS
Caddy (TLS, reverse proxy)          ← only public entry point
   │
FastAPI API ── PostgreSQL (bills, line items, flags, reference data)
   │       └── File store (uploads, deleted after 24 h)
   │ enqueue job
Redis queue
   │
Celery audit workers:
   OCR → line-item extraction → drug matching → rules engine → result
        (rules first, LLM fallback via LLM guard → Ollama)
Celery beat scheduler: upload cleanup
```

Everything except Caddy runs on a private Docker network.

**As built:** the public demo runs as one container on Render: FastAPI with an in-process
single-worker queue (`TASK_RUNNER=inline`), SQLite for bills, a read-only SQLite file for
reference data, and a cleanup thread. That is the product shape. The Docker Compose stack
above (Postgres, Redis, Celery, Caddy) is kept as an optional self-host setup. Prometheus and
Grafana were dropped; the LLM fallback is off by default and runs only locally. Reference data
is refreshed by hand (NPPA publishes PDFs), not by a scheduler.

## 4. Checks (rules engine)

| Check | Flags when | Severity | Money counted |
|---|---|---|---|
| `arithmetic` | qty × unit price ≠ line amount (± ₹1), or line amounts don't sum to the bill total, or GST is computed wrong | overcharge | difference |
| `above_mrp` | charged unit price > MRP printed on the bill (read when the bill has both an MRP and a Rate column, converted per unit when a Pack column is used; an MRP from the dataset gives `review` only, because it may be out of date) | overcharge | (price − MRP) × qty |
| `ceiling_price` | medicine matched to an NPPA scheduled formulation and unit price > ceiling price + allowed GST | overcharge | (price − allowed) × qty |
| `duplicate` | same item (same drug/service, same date, same batch) billed more than once | review | not counted |
| `generic_saving` | a Jan Aushadhi equivalent exists and is cheaper | info | not counted (shown as possible saving) |

Rules for every check:
- Input: one line item plus bill context. Output: zero or more flags.
- Each flag records: `check`, `severity`, `amount`, `evidence` (bill line text, reference
  value, source dataset and version, formula used), `confidence`.
- If OCR confidence for the line < 0.80, or drug-match score < 0.85, the check returns
  `couldnt_verify` instead of a money flag.

## 5. Data sources

| Source | Use | Status (checked 1 Dec 2026) |
|---|---|---|
| NPPA ceiling prices (scheduled formulations, DPCO 2013) | `ceiling_price` | Published as PDF orders on nppa.gov.in. Each price stores its order number and effective date. **As built (branch `next`):** the loaded list is the April 2026 revision (S.O. 1575(E)), hand-checked on a 40-row sample; 12 medicines changed by later orders are held back. References older than 400 days are shown as `review`. |
| Jan Aushadhi (PMBJP) product list (~2,110 generics as of 31 Dec 2025) | `generic_saving` | Official list available as PDF (drug code, generic name, unit size). MRP column to be confirmed on janaushadhi.gov.in. |
| Indian medicine dataset (junioralive/Indian-Medicine-Dataset, ~254k brands, MIT licence) | brand → composition, strength, pack size, MRP | Available as CSV/JSON, MIT licence. |

Reference data is versioned: every check result stores which dataset version it used.

## 6. Data model (PostgreSQL)

- `users` — id, email, password_hash, created_at (optional login)
- `bills` — id, public_id (random link token), user_id (nullable), status, file_key, file_sha256, ocr_confidence,
  total_billed, total_possible_overcharge, created_at, expires_at
- `line_items` — id, bill_id, line_no, raw_text, name, qty, unit_price, amount, mrp,
  batch, item_date, confidence, drug_id (nullable), match_score
- `flags` — id, bill_id, line_item_id (nullable), check, severity, amount, evidence (JSON),
  confidence, message
- `drugs` — id, brand_name, composition, strength, form, pack_size, mrp, manufacturer, source_version
- `ceiling_prices` — id, formulation, strength, form, unit, ceiling_price, order_no,
  effective_date, source_version
- `generics` — id, drug_code, generic_name, strength, unit_size, mrp, source_version
- `complaints` — id, bill_id, language, body, created_at
- `job_events` — id, bill_id, stage, status, error, started_at, finished_at

## 7. Job states

`uploaded → queued → ocr → extracting → matching → checking → done`

- Any stage can go to `failed` after bounded retries (3), with the error recorded.
- `done` may contain `couldnt_verify` items; that is a normal result, not a failure.

## 8. API (FastAPI)

| Method | Path | Purpose |
|---|---|---|
| POST | `/bills` | Upload a bill; validates type, size (≤ 10 MB), PDF pages (≤ 5) and image pixels; returns `bill_id` |
| GET | `/bills/{bill_id}` | Status, line items, flags, totals, and the date of the loaded NPPA list |
| POST | `/bills/{bill_id}/complaint` | Draft a complaint; body: `{ "language": "en" \| "hi" \| "te" }` |
| GET | `/health` | Liveness and loaded reference-data versions |

`bill_id` is a random 128-bit token, the only way to open a bill; the database's integer id is
never exposed. Login and server-side history were cut. Rate limits on `POST /bills`. Errors returned to clients never include
stack traces or internal details.

## 9. LLM guard

All LLM calls go through one module that:
- treats bill text as untrusted data, never as instructions;
- requires structured JSON output, validated with Pydantic;
- checks that any quoted evidence appears exactly in the OCR text;
- never lets the LLM decide money amounts;
- falls back to `couldnt_verify` when validation fails.

## 10. Evaluation

- **Synthetic bill generator:** realistic pharmacy and hospital bills with planted errors
  of each check type, rendered to images, with ground-truth labels.
- **Test set:** ~120 bills (100 synthetic + 10–20 real bills with personal details removed).
- **Metrics:** per check, precision and recall; extraction field accuracy; share of items
  marked `couldnt_verify`.
- **CI gate:** the evaluation runs in GitHub Actions; the build fails if overcharge recall
  drops below the agreed threshold.

## 11. Repository layout

```
backend/
  app/            FastAPI app, routers, auth
  pipeline/       ocr, extraction, matching, rules, llm_guard
  workers/        Celery tasks and schedules
  data/           reference-data ingestion
  tests/
frontend/         React + Vite PWA
eval/             bill generator, test set, metrics
deploy/           docker-compose, Caddyfile
docs/             design.md, build-plan.md
```

## 12. Build rules (for Codex)

- Build in small, reviewable steps; one feature per commit, each with tests.
- Rules engine and money calculations are pure functions with unit tests for every check.
- No real patient data in the repo.
- Keep secrets in `.env` (never committed).
