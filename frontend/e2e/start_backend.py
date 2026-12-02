"""Launch the real BillGuard FastAPI backend in inline mode with a temp SQLite + reference fixture."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
FIXTURE_DIR = BACKEND_DIR / "tests" / "fixtures" / "reference_subset"

sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(BACKEND_DIR))


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="billguard-e2e-") as tmp_str:
        tmp_dir = Path(tmp_str)
        ref_db = tmp_dir / "fixture.sqlite"
        bills_db = tmp_dir / "bills.sqlite"
        upload_dir = tmp_dir / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)

        # Set environment variables BEFORE importing app.config / app.db
        os.environ["DATABASE_URL"] = f"sqlite:///{bills_db.resolve()}"
        os.environ["REFERENCE_DATABASE_URL"] = f"sqlite:///{ref_db.resolve()}"
        os.environ["TASK_RUNNER"] = "inline"
        os.environ["UPLOAD_DIR"] = str(upload_dir.resolve())

        from eval.run_eval import _build_fixture_db  # noqa: E402

        _build_fixture_db(FIXTURE_DIR, tmp_dir)

        from app.db import Base, engine  # noqa: E402
        from app.main import app  # noqa: E402
        import uvicorn  # noqa: E402

        Base.metadata.create_all(engine)
        print("E2E backend starting on 127.0.0.1:8000", flush=True)
        uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")


if __name__ == "__main__":
    main()
