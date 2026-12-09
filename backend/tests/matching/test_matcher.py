"""Unit tests for drug matching, unit resolution, and generic lookup."""

from collections.abc import Generator
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db import Base
from app.models import CeilingPrice as DBCeilingPrice
from app.models import Drug, Generic
from pipeline.matching.matcher import (
    DrugIndex,
    IndexedDrug,
    find_ceiling_price,
    find_cheapest_generic,
    match_drug,
    normalise_bill_drug_name,
    parse_pack_cell,
    resolve_unit_mrp,
    select_variant_and_unit,
    split_pack_marker,
)


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Create a small in-memory SQLite fixture database for matching tests."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = session_factory()
    try:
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
            ]
        )
        session.add_all(
            [
                Generic(
                    drug_code="PMBJP-101",
                    generic_name="paracetamol 650 mg",
                    strength="650 mg",
                    unit_size="10's",
                    mrp=Decimal("12.0000"),
                    source_version="pmbjp-v1",
                ),
                Generic(
                    drug_code="PMBJP-102",
                    generic_name="paracetamol 650 mg",
                    strength="650 mg",
                    unit_size="10's",
                    mrp=Decimal("9.5000"),
                    source_version="pmbjp-v1",
                ),
            ]
        )
        session.commit()
        yield session
    finally:
        session.close()
        engine.dispose()


def test_match_drug_exact_abbreviation_misspelling_and_below_threshold(
    db_session: Session,
) -> None:
    """match_drug handles exact, abbreviation expansion, misspelling, and threshold."""
    exact = match_drug("Dolo 650 Tablet", db_session)
    assert exact is not None
    assert exact.match_score == 1.0
    assert exact.composition == "paracetamol 650 mg"

    abbrev = match_drug("Tab. Dolo 650", db_session)
    assert abbrev is not None
    assert abbrev.match_score == 1.0

    misspelled = match_drug("Augmentn 625 Duo Tablet", db_session)
    assert misspelled is not None
    assert misspelled.match_score >= 0.85
    assert "amoxycillin" in misspelled.composition

    unmatched = match_drug("Completely Unknown XYZ 999", db_session)
    assert unmatched is None


def test_resolve_unit_mrp_per_pack_per_unit_and_unclear_boundaries() -> None:
    """resolve_unit_mrp classifies per_pack, per_unit, and unclear with 0.5x/2x boundaries."""
    drug = IndexedDrug(
        id=1,
        brand_name="Sample Tablet",
        normalised_name="sample tablet",
        composition="paracetamol 500 mg",
        strength="500 mg",
        form="tablet",
        mrp=Decimal("100.00"),
        units_per_pack=10,
        unit_type="tablet",
        mrp_per_unit=Decimal("10.0000"),
    )

    # Exact 0.5x and 2x pack MRP boundaries -> per_pack
    assert resolve_unit_mrp(drug, Decimal("50.00")).interpretation == "per_pack"
    assert resolve_unit_mrp(drug, Decimal("200.00")).interpretation == "per_pack"
    assert resolve_unit_mrp(drug, Decimal("120.00")).reference_mrp == Decimal("100.00")

    # Exact 0.5x and 2x unit MRP boundaries -> per_unit
    assert resolve_unit_mrp(drug, Decimal("5.00")).interpretation == "per_unit"
    assert resolve_unit_mrp(drug, Decimal("20.00")).interpretation == "per_unit"
    assert resolve_unit_mrp(drug, Decimal("12.00")).reference_mrp == Decimal("10.00")

    # Outside both ranges (between 20.01 and 49.99, or < 5, or > 200) -> unclear
    unclear_mid = resolve_unit_mrp(drug, Decimal("35.00"))
    assert unclear_mid.interpretation == "unclear"
    assert unclear_mid.reference_mrp is None
    assert resolve_unit_mrp(drug, Decimal("4.99")).interpretation == "unclear"
    assert resolve_unit_mrp(drug, Decimal("200.01")).interpretation == "unclear"


def test_find_cheapest_generic_returns_lowest_mrp(db_session: Session) -> None:
    """find_cheapest_generic returns the cheapest matching Jan Aushadhi option."""
    option = find_cheapest_generic("paracetamol 650 mg", db_session)
    assert option is not None
    assert option.drug_code == "PMBJP-102"
    assert option.unit_price == Decimal("9.5000")


def test_find_cheapest_generic_enforces_form_strength_and_unit_type(db_session: Session) -> None:
    """Generic matching requires matching form/strength/unit_type and non-null mrp_per_unit."""
    db_session.add_all(
        [
            Generic(
                drug_code="PMBJP-U1",
                generic_name="atorvastatin 10 mg",
                strength="10 mg",
                form="tablet",
                unit_size="10's",
                units_per_pack=10,
                unit_type="tablet",
                mrp=Decimal("12.0000"),
                mrp_per_unit=Decimal("1.2000"),
                source_version="pmbjp-test",
            ),
            Generic(
                drug_code="PMBJP-U2",
                generic_name="atorvastatin 10 mg",
                strength="10 mg",
                form="syrup",
                unit_size="10 ml",
                units_per_pack=10,
                unit_type="ml",
                mrp=Decimal("5.0000"),
                mrp_per_unit=Decimal("0.5000"),
                source_version="pmbjp-test",
            ),
            Generic(
                drug_code="PMBJP-U3",
                generic_name="atorvastatin 10 mg",
                strength="10 mg",
                form="tablet",
                unit_size="Pack",
                units_per_pack=None,
                unit_type=None,
                mrp=Decimal("2.0000"),
                mrp_per_unit=None,
                source_version="pmbjp-test",
            ),
        ]
    )
    db_session.commit()

    matched = find_cheapest_generic(
        "atorvastatin 10 mg",
        db_session,
        strength="10 mg",
        form="tablet",
        unit_type="tablet",
    )
    assert matched is not None
    assert matched.drug_code == "PMBJP-U1"
    assert matched.unit_price == Decimal("1.2000")

    assert (
        find_cheapest_generic(
            "atorvastatin 10 mg",
            db_session,
            strength="20 mg",
            form="tablet",
            unit_type="tablet",
        )
        is None
    )


def test_find_ceiling_price_exact_combination_and_form_mismatch(db_session: Session) -> None:
    """find_ceiling_price matches exact & combination drugs and rejects form mismatch."""
    from datetime import date

    db_session.add_all(
        [
            DBCeilingPrice(
                formulation="paracetamol 650 mg",
                strength="650 mg",
                form="tablet",
                unit="1 Tablet",
                ceiling_price=Decimal("1.8300"),
                order_no="DPCO-TEST-1",
                effective_date=date(2020, 9, 30),
                source_version="nppa-v1",
            ),
            DBCeilingPrice(
                formulation="amoxycillin 500 mg + clavulanic acid 125 mg",
                strength="500 mg + 125 mg",
                form="tablet",
                unit="1 Tablet",
                ceiling_price=Decimal("15.0000"),
                order_no="DPCO-TEST-2",
                effective_date=date(2020, 9, 30),
                source_version="nppa-v1",
            ),
            DBCeilingPrice(
                formulation="paracetamol 500 mg",
                strength="500 mg",
                form="syrup",
                unit="1 ml",
                ceiling_price=Decimal("0.5000"),
                order_no="DPCO-TEST-3",
                effective_date=date(2020, 9, 30),
                source_version="nppa-v1",
            ),
        ]
    )
    db_session.commit()

    index = DrugIndex.from_session(db_session)
    dolo = index.match("Dolo 650 Tablet")
    assert dolo is not None
    cp_dolo = find_ceiling_price(dolo.drug, db_session)
    assert cp_dolo is not None
    assert cp_dolo.ceiling_price == Decimal("1.8300")
    assert cp_dolo.order_no == "DPCO-TEST-1"

    aug = index.match("Augmentin 625 Duo Tablet")
    assert aug is not None
    cp_aug = find_ceiling_price(aug.drug, db_session)
    assert cp_aug is not None
    assert cp_aug.order_no == "DPCO-TEST-2"

    # Form mismatch: paracetamol 500 mg tablet must NOT match syrup ceiling price
    tablet_500 = IndexedDrug(
        id=999,
        brand_name="Para 500 Tablet",
        normalised_name="para 500 tablet",
        composition="paracetamol 500 mg",
        strength="500 mg",
        form="tablet",
        mrp=Decimal("20.00"),
        units_per_pack=10,
        unit_type="tablet",
        mrp_per_unit=Decimal("2.0000"),
    )
    assert find_ceiling_price(tablet_500, db_session) is None


def test_normalise_bill_drug_name_splits_glued_tokens() -> None:
    """OCR-glued digits and CamelCase boundaries are separated before matching."""
    assert normalise_bill_drug_name("Avil 25Tablet") == "avil 25 tablet"
    assert normalise_bill_drug_name("Aeromont-BTablet") == "aeromont b tablet"


def test_billed_price_never_picks_the_pack_size() -> None:
    """With several pack sizes, only a size printed on the bill selects one."""
    small = IndexedDrug(
        id=1,
        brand_name="Acivir Cream",
        normalised_name="acivir cream",
        composition="acyclovir 5%",
        strength="5%",
        form="cream",
        mrp=Decimal("72.53"),
        units_per_pack=5,
        unit_type="gm",
        mrp_per_unit=Decimal("14.5060"),
    )
    large = IndexedDrug(
        id=2,
        brand_name="Acivir Cream",
        normalised_name="acivir cream",
        composition="acyclovir 5%",
        strength="5%",
        form="cream",
        mrp=Decimal("146.41"),
        units_per_pack=10,
        unit_type="gm",
        mrp_per_unit=Decimal("14.6410"),
    )
    idx = DrugIndex([small, large])
    match_res = idx.match("Acivir Cream")
    assert match_res is not None
    assert select_variant_and_unit(match_res, Decimal("131.77"))[1].interpretation == "unclear"

    chosen, unit_res = select_variant_and_unit(match_res, Decimal("131.77"), bill_pack_units=5)
    assert chosen.id == 1
    assert unit_res.reference_mrp == Decimal("72.53")
    assert select_variant_and_unit(match_res, Decimal("131.77"), 30)[1].interpretation == "unclear"

    # A clearly per-gram price does not depend on the pack size; the dearer unit is the reference.
    chosen, unit_res = select_variant_and_unit(match_res, Decimal("16.00"))
    assert (chosen.id, unit_res.interpretation) == (2, "per_unit")


def test_pack_marker_is_read_from_the_name_but_strength_is_not() -> None:
    assert split_pack_marker("Dolo 650 Tablet 15's") == ("Dolo 650 Tablet", 15)
    assert split_pack_marker("Pan 40 (1x15)") == ("Pan 40", 15)
    assert split_pack_marker("Augmentin 625 Tablet") == ("Augmentin 625 Tablet", None)
    assert [parse_pack_cell(c) for c in ("10", "10's", "1x15", "100ML", "A12")] == [10, 10, 15, 100, None]


def _drug(brand: str, composition: str = "metformin 500 mg") -> IndexedDrug:
    return IndexedDrug(
        id=1, brand_name=brand, normalised_name=normalise_bill_drug_name(brand),
        composition=composition, strength="500 mg", form="tablet", mrp=None,
        units_per_pack=10, unit_type="tablet", mrp_per_unit=None,
    )


def test_ceiling_uses_highest_price_and_skips_modified_release_brands(db_session: Session) -> None:
    from datetime import date

    db_session.add_all(
        DBCeilingPrice(
            formulation="metformin 500 mg", strength="500 mg", form="tablet", unit="1 Tablet",
            ceiling_price=Decimal(price), order_no="O", effective_date=eff, source_version="v",
        )
        for price, eff in (("2.00", date(2026, 4, 1)), ("3.00", date(2026, 4, 1)), ("9.00", date(2020, 9, 30)))
    )
    db_session.commit()

    found = find_ceiling_price(_drug("Glycomet 500 Tablet"), db_session)
    assert found is not None and found.ceiling_price == Decimal("3.0000")  # newest list, highest
    assert find_ceiling_price(_drug("Glycomet 500 SR Tablet"), db_session) is None
    assert find_ceiling_price(_drug("Obimet Extended Release Tablet"), db_session) is None


def test_ceiling_per_ml_is_not_used_for_a_drug_counted_in_vials(db_session: Session) -> None:
    from datetime import date

    db_session.add(
        DBCeilingPrice(
            formulation="metformin 500 mg", strength="500 mg", form="tablet", unit="1 ML",
            ceiling_price=Decimal("2.00"), order_no="O", effective_date=date(2026, 4, 1),
            source_version="v",
        )
    )
    db_session.commit()
    assert find_ceiling_price(_drug("Glycomet 500 Tablet"), db_session) is None
