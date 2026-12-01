# AGENTS.md

## What BillGuard is

BillGuard is an AI auditor for Indian hospital and pharmacy bills. A user uploads a bill photo or PDF, and BillGuard extracts the line items, checks medicines against official government prices (NPPA ceiling prices, Jan Aushadhi generics, and an Indian medicine dataset), flags possible overcharges with evidence, and drafts a complaint in English, Hindi, or Telugu for the user to send.

## Principles (must follow)

1. **Rules decide, the LLM reads.** Overcharges are decided by deterministic, tested rules; the LLM only helps read messy lines and write complaint text.
2. **Every flag has evidence.** A flag must show the bill line, the rule, the reference price, its source and version, and the amount.
3. **Uncertain means "couldn't verify", never an accusation.** Low OCR (< 0.80) or drug-matching (< 0.85) confidence produces a `couldnt_verify` result with no money amount.
4. **The user stays in control.** BillGuard drafts complaints; it never sends them.
5. **Privacy by default.** Uploaded files are deleted after 24 hours. No real patient data in the repo; tests use synthetic bills.
6. **Measured.** A labelled test set of bills with known errors is the definition of "works".

## Build rules

- Build in small, reviewable steps; one feature per commit, each with tests.
- Rules engine and money calculations are pure functions with unit tests for every check.
- No real patient data in the repo.
- Keep secrets in `.env` (never committed).

## Planned repository layout

```text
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

## Working rules

- Build in small steps; one feature per commit.
- Add tests with every feature.
- Never commit secrets or real patient data.
- Use `Decimal` for all money values.
- Keep the rules engine as pure functions.
