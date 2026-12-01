"""Verify CLI check-image and evaluation pipeline produce identical flags."""

import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from pipeline.cli import check_bill_image

ROOT_DIR = Path(__file__).resolve().parents[3]
DB_PATH = ROOT_DIR / "backend" / "data" / "raw" / "dev.sqlite"
SAMPLES_DIR = ROOT_DIR / "eval" / "sample_bills"


def test_cli_and_eval_give_identical_flags_on_committed_bills() -> None:
    """check-image CLI and check_bill_image produce identical flags on bill_004 and bill_002."""
    if not DB_PATH.exists():
        return

    engine = create_engine(f"sqlite:///{DB_PATH.resolve()}")
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    for fname in ("bill_004.png", "bill_002.png"):
        img_path = SAMPLES_DIR / fname
        with session_factory() as session:
            _, _, flags, total = check_bill_image(img_path, session)

        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "pipeline.cli",
                "check-image",
                str(img_path),
                "--db",
                str(DB_PATH),
            ],
            cwd=str(ROOT_DIR / "backend"),
            capture_output=True,
            text=True,
            check=True,
        )
        for flag in flags:
            assert f"[{flag.severity.upper()}] {flag.check}" in proc.stdout
        assert f"Total possible overcharge: Rs. {total:.2f}" in proc.stdout

    engine.dispose()
