"""End-to-end test for the CLI bill checker on overcharged_bill.json."""

import json
from decimal import Decimal
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import Base
from app.models import CeilingPrice as DBCeilingPrice
from app.models import Drug
from pipeline.cli import check_bill_data

SAMPLES_DIR = Path(__file__).resolve().parents[2] / "samples"


def test_cli_check_overcharged_bill_end_to_end() -> None:
    """check_bill_data on overcharged_bill.json produces expected flags and total."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with session_factory() as session:
        session.add_all(
            [
                Drug(
                    brand_name="Dolo 650 Tablet",
                    composition="paracetamol 650 mg",
                    strength="650 mg",
                    form="tablet",
                    pack_size="strip of 15 tablets",
                    units_per_pack=15,
                    unit_type="tablet",
                    mrp=Decimal("34.27"),
                    mrp_per_unit=Decimal("2.2847"),
                    manufacturer="Micro Labs Ltd",
                    source_version="test-v1",
                ),
                Drug(
                    brand_name="Augmentin 625 Duo Tablet",
                    composition="amoxycillin 500 mg + clavulanic acid 125 mg",
                    strength="500 mg + 125 mg",
                    form="tablet",
                    pack_size="strip of 10 tablets",
                    units_per_pack=10,
                    unit_type="tablet",
                    mrp=Decimal("223.42"),
                    mrp_per_unit=Decimal("22.3420"),
                    manufacturer="GSK",
                    source_version="test-v1",
                ),
                Drug(
                    brand_name="Crocin Pain Relief Tablet",
                    composition="caffeine 50 mg + paracetamol 650 mg",
                    strength="50 mg + 650 mg",
                    form="tablet",
                    pack_size="strip of 15 tablets",
                    units_per_pack=15,
                    unit_type="tablet",
                    mrp=Decimal("65.73"),
                    mrp_per_unit=Decimal("4.3820"),
                    manufacturer="Haleon",
                    source_version="test-v1",
                ),
            ]
        )
        session.commit()

        bill_data = json.loads((SAMPLES_DIR / "overcharged_bill.json").read_text(encoding="utf-8"))
        _, flags, total = check_bill_data(bill_data, session)

    engine.dispose()

    checks = {(f.check, f.severity, f.line_no) for f in flags}
    # The bill prints no MRP, so the database MRP can only ask for review (no rupee amount).
    assert ("above_mrp", "review", 1) in checks
    assert ("above_mrp", "overcharge", 1) not in checks
    mrp_flag = next(f for f in flags if f.check == "above_mrp" and f.line_no == 1)
    assert mrp_flag.amount is None
    assert mrp_flag.evidence["mrp_source"] == "dataset"
    assert mrp_flag.evidence["source_version"] == "test-v1"
    assert ("arithmetic", "overcharge", 2) in checks
    assert ("duplicate", "review", 4) in checks
    assert total == sum(
        (f.amount for f in flags if f.severity == "overcharge" and f.amount is not None),
        Decimal(0),
    )
    assert total < Decimal("35.73")


def test_cli_check_ceiling_bill_per_pack_conversion() -> None:
    """Per-pack ceiling conversion flags Dolo 650 above ceiling but below MRP."""
    from datetime import date

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with session_factory() as session:
        session.add(
            Drug(
                brand_name="Dolo 650 Tablet",
                composition="paracetamol 650 mg",
                strength="650 mg",
                form="tablet",
                pack_size="strip of 15 tablets",
                units_per_pack=15,
                unit_type="tablet",
                mrp=Decimal("34.27"),
                mrp_per_unit=Decimal("2.2847"),
                manufacturer="Micro Labs Ltd",
                source_version="test-v1",
            )
        )
        session.add(
            DBCeilingPrice(
                formulation="paracetamol 650 mg",
                strength="650 mg",
                form="tablet",
                unit="1 Tablet",
                ceiling_price=Decimal("1.8300"),
                order_no="DPCO 2013 (Updated 30.09.2020)",
                effective_date=date(2026, 4, 1),
                source_version="nppa-dpco-2026-04",
            )
        )
        session.commit()

        bill_data = json.loads((SAMPLES_DIR / "ceiling_bill.json").read_text(encoding="utf-8"))
        _, flags, total = check_bill_data(bill_data, session)

    engine.dispose()

    assert len(flags) == 1
    flag = flags[0]
    assert flag.check == "ceiling_price"
    assert flag.severity == "overcharge"
    assert flag.amount == Decimal("2.26")
    assert flag.evidence["order_no"] == "DPCO 2013 (Updated 30.09.2020)"
    assert flag.evidence["unit_interpretation"] == "per_pack"
    assert flag.evidence["units_per_pack"] == 15
    assert total == Decimal("2.26")


def test_cli_duplicate_with_bill_level_date_only() -> None:
    """Items without per-line dates inherit bill_date so duplicates are caught."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    bill_data = {
        "bill_date": "2026-11-15",
        "bill_total": "105.00",
        "tax_total": "5.00",
        "discount_total": "0.00",
        "gst_rate": "0.05",
        "items": [
            {"name": "Dolo 650 Tablet", "qty": 1, "unit_price": "50.00", "amount": "50.00", "batch": "B1"},
            {"name": "Dolo 650 Tablet", "qty": 1, "unit_price": "50.00", "amount": "50.00", "batch": "B1"},
        ],
    }

    with session_factory() as session:
        _, flags, _ = check_bill_data(bill_data, session)
    engine.dispose()

    assert any(f.check == "duplicate" and f.severity == "review" and f.line_no == 2 for f in flags)


def test_unknown_pack_size_is_unverified_unless_price_beats_every_pack() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)() as session:
        session.add_all(
            Drug(
                brand_name="Samplecet 10 Tablet",
                composition="cetirizine 10 mg",
                strength="10 mg",
                form="tablet",
                units_per_pack=units,
                unit_type="tablet",
                mrp=Decimal(mrp),
                mrp_per_unit=Decimal(mrp) / units,
                source_version="test-v1",
            )
            for units, mrp in ((10, "50.00"), (15, "75.00"))
        )
        session.commit()

        def severities(price: str, name: str = "Samplecet 10 Tablet", conf: float = 0.99) -> list:
            line = {"name": name, "qty": 1, "unit_price": price, "amount": price, "ocr_confidence": conf}
            _, flags, total = check_bill_data({"items": [line]}, session)
            assert total == 0
            return [(f.check, f.severity) for f in flags]

        assert severities("60.00") == [("above_mrp", "couldnt_verify")]
        assert severities("200.00") == [("above_mrp", "review")]
        assert severities("200.00", conf=0.5).count(("above_mrp", "review")) == 0
        # The size printed with the name settles it: 60 is above the 10-pack MRP of 50.
        assert severities("60.00", name="Samplecet 10 Tablet 10's") == [("above_mrp", "review")]
        assert severities("60.00", name="Samplecet 10 Tablet 15's") == []
    engine.dispose()
