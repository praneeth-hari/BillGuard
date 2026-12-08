# Deploying the Free Demo on Render

BillGuard includes a [`render.yaml`](../render.yaml) Blueprint for a free public demo on Render:

- **`billguard-api`**: Single-container Docker web service (`free` plan: 512 MB RAM, 0.1 CPU, ephemeral `/tmp` disk, sleeps after 15 min idle). Runs `TASK_RUNNER=inline` (single-worker background queue) with a read-only `reference.sqlite` baked at build time and `/tmp/bills.sqlite` migrated on startup.
- **`billguard-web`**: Free static site serving the React + Vite PWA from `frontend/dist` with an SPA rewrite (`/* -> /index.html`).

*(For the full multi-container architecture with PostgreSQL, Redis, Celery worker, and Celery beat, see [`deploy/docker-compose.yml`](../deploy/docker-compose.yml).)*

---

## Step-by-Step Deployment

1. **Push your repository to GitHub.**
2. **Create the Blueprint on Render:**
   - Sign in to [Render](https://dashboard.render.com/).
   - Click **New +** → **Blueprint**.
   - Connect your GitHub account and select the `BillGuard` repository (branch `main`).
   - Render detects `render.yaml` and shows two services: `billguard-api` and `billguard-web`.
3. **Set the two service URLs (if your Render URLs differ from the defaults):**
   - In **`billguard-api` → Environment**, set `CORS_ORIGINS` to a JSON list containing your static site URL (for example `["https://billguard-web-xxxx.onrender.com"]`; a bare URL fails to parse and the API will not start).
   - In **`billguard-web` → Environment**, set `VITE_API_URL` to your API URL (for example `https://billguard-api-xxxx.onrender.com`).
4. **Deploy:**
   - Click **Apply** (or **Manual Deploy → Deploy latest commit** on `billguard-web` after updating `VITE_API_URL`, since Vite bakes `VITE_API_URL` at build time).
5. **Verify:**
   - Open `https://<your-api-url>/health` — it should return `{"status": "ok", "task_runner": "inline", "reference_data": {"drugs": ["imd-2026-12"], "ceiling_prices": ["nppa-dpco-2020-09"], "generics": ["pmbjp-2026-12-01"]}}`.
   - Open `https://<your-web-url>/` and click **Try a sample bill**.

---

## Checking Logs

- In the Render Dashboard, open **`billguard-api`** → **Logs** to inspect startup Alembic migrations, inline worker stages, and rate-limit / cleanup messages.
- Open **`billguard-web`** → **Events** / **Logs** to inspect the `npm ci && npm run build` output.

---

## Known Limits of the Free Plan

- **Cold starts:** The `billguard-api` free web service sleeps after 15 minutes of inactivity. The first request after sleeping can take **30–60 seconds**; the frontend shows a wake-up banner automatically after 10 seconds.
- **0.1 CPU & 1 bill at a time:** `TASK_RUNNER=inline` processes one bill at a time in a single-worker thread pool to stay inside the 512 MB RAM limit. OCR + matching on a bill typically takes ~15–40 seconds on 0.1 CPU.
- **Ephemeral disk:** `/tmp/bills.sqlite` and `/tmp/uploads` are wiped whenever the container restarts or sleeps (uploaded bills are already deleted after 24 hours by policy).
- **512 MB memory limit:** the OCR detector needs 450–600 MB when it sees a whole upscaled bill, and Render kills the instance ("Ran out of memory"). The Render image therefore sets `OCR_TILE_PIXELS=1100000`, which runs OCR on overlapping horizontal strips at the same resolution, and `OCR_DET_LIMIT_SIDE_LEN=256` so the detector does not re-upscale each strip. On the 54-bill CI set (re-run 8 Dec 2026) extraction is 90.6% with strips and 89.5% without, with the same precision (1.000) and no false alarms. Both settings are off by default, so tests and the Docker Compose stack are unchanged.
- **Second OCR reader is not installed on Render:** the better-accuracy setup (RapidOCR plus OCRia-nano, 97.3% of lines read on the synthetic set) needs the optional `second-reader` extra (`pip install -e ".[second-reader]"`) and about 70 MB of model files. The Render image does not install it, so the hosted demo uses the first reader only (90.6% of lines on the CI set with strip-based OCR) and falls back automatically. Run BillGuard locally with the extra for the full accuracy.
- **No Ollama in demo:** `ENABLE_LLM_FALLBACK` and `ENABLE_COMPLAINT_LLM_POLISH` are `false`; all extraction and EN/HI/TE complaint drafts use deterministic rules and templates.
