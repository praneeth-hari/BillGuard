"""Tests for the synthetic bill generator in eval.generator."""

import json
import sqlite3
import sys
from decimal import Decimal
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from eval.generator import generate_bills


def _create_mini_db(db_path: Path) -> None:
    con = sqlite3.connect(db_path)
    con.executescript(
        """
        CREATE TABLE drugs (
            id INTEGER PRIMARY KEY,
            brand_name TEXT,
            composition TEXT,
            strength TEXT,
            form TEXT,
            mrp NUMERIC,
            units_per_pack INTEGER,
            unit_type TEXT
        );
        CREATE TABLE ceiling_prices (
            id INTEGER PRIMARY KEY,
            formulation TEXT,
            strength TEXT,
            form TEXT,
            unit TEXT,
            ceiling_price NUMERIC
        );
        INSERT INTO drugs (brand_name, composition, strength, form, mrp, units_per_pack, unit_type)
        VALUES
            ('Drug A Tablet', 'comp a 500 mg', '500 mg', 'tablet', 50.00, 10, 'tablet'),
            ('Drug B Capsule', 'comp b 250 mg', '250 mg', 'capsule', 80.00, 10, 'capsule'),
            ('Drug C Syrup', 'comp c 100 mg/5 ml', '100 mg/5 ml', 'syrup', 120.00, 100, 'ml'),
            ('Drug D Tablet', 'paracetamol 650 mg', '650 mg', 'tablet', 34.27, 15, 'tablet');
        INSERT INTO ceiling_prices (formulation, strength, form, unit, ceiling_price)
        VALUES ('paracetamol 650 mg', '650 mg', 'tablet', '1 Tablet', 1.83);
        """
    )
    con.commit()
    con.close()


def test_generator_is_deterministic_and_grand_totals_match_clean_bills(tmp_path: Path) -> None:
    """Same seed yields identical JSONs, valid planted labels, and exact clean totals."""
    db_path = tmp_path / "mini.sqlite"
    _create_mini_db(db_path)

    out1 = tmp_path / "run1"
    out2 = tmp_path / "run2"
    paths1 = generate_bills(count=6, seed=42, out_dir=out1, db_path=db_path)
    paths2 = generate_bills(count=6, seed=42, out_dir=out2, db_path=db_path)

    assert len(paths1) == 6
    for p1, p2 in zip(paths1, paths2, strict=True):
        assert p1.read_text(encoding="utf-8") == p2.read_text(encoding="utf-8")
        assert (out1 / f"{p1.stem}.png").exists()

    for p in paths1:
        data = json.loads(p.read_text(encoding="utf-8"))
        if data["scenario"] == "clean":
            assert data["planted_errors"] == []
            line_sum = sum(Decimal(it["amount"]) for it in data["items"])
            expected_total = line_sum + Decimal(data["tax_total"]) - Decimal(data["discount_total"])
            assert Decimal(data["bill_total"]) == expected_total
        else:
            assert len(data["planted_errors"]) == 1
            err = data["planted_errors"][0]
            assert err["check"] in {"above_mrp", "arithmetic", "ceiling_price", "duplicate"}
