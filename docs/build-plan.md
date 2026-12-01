# BillGuard — Build plan (target: submit by 20 Dec 2026)

Contest rule: the majority of the project must be built with Codex, verified by the Codex
Evidence Pack. So: **Codex writes the code**; planning and docs may use other tools.

## Codex habits

1. Always start Codex inside this repo: `cd D:\BillGuard` then `codex`.
2. First run `/init` so Codex writes `AGENTS.md` from `docs/design.md`.
3. One small task per prompt; commit after each task.
4. Ask for tests with every feature.
5. Run `codex review` before merging a branch.

## Schedule

| Dates | Phase | Done when |
|---|---|---|
| 1 Dec | Phase 0: design, data checks, repo setup | `docs/` committed, `AGENTS.md` generated |
| 2–5 Dec | Phase 1: data + rules engine | a list of medicines with prices returns correct flags |
| 6–9 Dec | Phase 2: OCR, extraction, LLM guard, Celery pipeline, upload API | uploading a bill image returns line items and flags |
| 10–13 Dec | Phase 3: web app, complaint drafts (EN/HI/TE), cleanup jobs, optional login | full flow works on a phone |
| 14–16 Dec | Phase 4: test set, evaluation, CI | accuracy numbers reported; CI green |
| 17–18 Dec | Phase 5: deploy, hardening, optional monitoring | public demo link works |
| 19 Dec | Phase 6: README, report, 2-minute video, Evidence Pack | ready to submit |
| 20 Dec | Buffer + submit | submitted |

If behind schedule, cut in this order: Grafana → login → Hindi → hosted LLM.
Never cut: the rules engine, tests, evaluation numbers, the demo video.

## First Codex prompts (Phase 0–1)

Paste these into Codex one at a time, reviewing and committing after each.

1. `/init` — then: "Read docs/design.md and docs/build-plan.md. Update AGENTS.md so it
   summarises the principles in design.md section 1 and the build rules in section 12."
2. "Create the backend skeleton from docs/design.md section 11: a FastAPI app with a
   /health endpoint, pytest set up, and a docker-compose with api, postgres and redis.
   Add a test for /health."
3. "Implement the rules engine in backend/pipeline/rules as pure functions for the five
   checks in docs/design.md section 4. Use plain dataclasses for LineItem, BillContext and
   Flag. Write unit tests for each check, including edge cases and the couldnt_verify rule."
4. "Write an ingestion script for the Indian medicine dataset
   (github.com/junioralive/Indian-Medicine-Dataset, MIT licence) that loads brand,
   composition, strength, pack size and MRP into the drugs table, with a source_version.
   Add tests with a small fixture file."
5. "Implement drug matching in backend/pipeline/matching: normalise names and strengths,
   exact match first, then fuzzy match with a score; below 0.85 return no match.
   Add tests."
