"""Verify CLI check-image and evaluation pipeline produce identical flags."""

import json
import subprocess
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import Base
from app.models import CeilingPrice, Drug
from pipeline.cli import check_bill_image

ROOT_DIR = Path(__file__).resolve().parents[3]
FIXTURE_DIR = ROOT_DIR / "backend" / "tests" / "fixtures" / "reference_subset"
SAMPLES_DIR = ROOT_DIR / "eval" / "sample_bills"


def _build_fixture_sqlite(db_path: Path) -> None:
    engine = create_engine(f"sqlite:///{db_path.resolve()}")
    try:
        Base.metadata.create_all(engine)
        drugs_data = json.loads((FIXTURE_DIR / "drugs.json").read_text(encoding="utf-8"))
        ceiling_data = json.loads((FIXTURE_DIR / "ceiling_prices.json").read_text(encoding="utf-8"))
        session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
        with session_factory() as session:
            session.add_all(
                [
                    Drug(
                        brand_name=row["brand_name"],
                        composition=row.get("composition"),
                        strength=row.get("strength"),
                        form=row.get("form"),
                        pack_size=row.get("pack_size"),
                        units_per_pack=row.get("units_per_pack"),
                        unit_type=row.get("unit_type"),
                        mrp=Decimal(row["mrp"]) if row.get("mrp") is not None else None,
                        manufacturer=row.get("manufacturer"),
                        source_version=row["source_version"],
                    )
                    for row in drugs_data
                ]
            )
            session.add_all(
                [
                    CeilingPrice(
                        formulation=row["formulation"],
                        strength=row["strength"],
                        form=row["form"],
                        unit=row.get("unit") or row["form"],
                        ceiling_price=Decimal(row["ceiling_price"]),
                        order_no=row["order_no"],
                        effective_date=date.fromisoformat(row["effective_date"]),
                        source_version=row["source_version"],
                    )
                    for row in ceiling_data
                ]
            )
            session.commit()
    finally:
        engine.dispose()


def test_cli_and_eval_give_identical_flags_on_committed_bills(tmp_path: Path) -> None:
    """check-image CLI and check_bill_image produce identical flags on bill_004 and bill_002."""
    db_path = tmp_path / "fixture.sqlite"
    _build_fixture_sqlite(db_path)

    engine = create_engine(f"sqlite:///{db_path.resolve()}")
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
                str(db_path),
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


def test_demo_sample_bill_flags_printed_mrp_overcharge(tmp_path: Path) -> None:
    """The web app's "Try a sample bill" image shows a ₹30.00 overcharge from its printed MRP."""
    db_path = tmp_path / "fixture.sqlite"
    _build_fixture_sqlite(db_path)
    engine = create_engine(f"sqlite:///{db_path.resolve()}")
    try:
        with sessionmaker(bind=engine)() as session:
            _, items, flags, total = check_bill_image(
                ROOT_DIR / "frontend" / "public" / "sample-bill.png", session
            )
    finally:
        engine.dispose()

    avomine = items[0]
    assert avomine.mrp == Decimal("55.98")
    assert avomine.mrp_source == "bill"
    overcharges = [f for f in flags if f.severity == "overcharge"]
    assert [(f.check, f.line_no, f.amount) for f in overcharges] == [
        ("above_mrp", 1, Decimal("30.00"))
    ]
    assert overcharges[0].evidence["mrp_source"] == "bill"
    assert total == Decimal("30.00")
