"""End-to-end test for the CLI bill checker on overcharged_bill.json."""

import json
from decimal import Decimal
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import Base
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
    assert ("above_mrp", "overcharge", 1) in checks
    assert ("arithmetic", "overcharge", 2) in checks
    assert ("duplicate", "review", 4) in checks
    assert total == Decimal("35.73")
