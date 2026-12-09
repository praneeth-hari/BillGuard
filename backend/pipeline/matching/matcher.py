"""Drug matching, unit normalisation, and Jan Aushadhi generic lookup."""

import re
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from rapidfuzz import fuzz, process
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import CeilingPrice as DBCeilingPrice
from app.models import Drug, Generic
from pipeline.rules.constants import DRUG_MATCH_THRESHOLD
from pipeline.rules.models import CeilingPrice, DrugMatch, GenericOption

_ABBREVIATIONS: dict[str, str] = {
    "tab": "tablet",
    "tabs": "tablet",
    "cap": "capsule",
    "caps": "capsule",
    "inj": "injection",
    "syp": "syrup",
    "susp": "suspension",
    "oint": "ointment",
    "soln": "solution",
}
_PUNCT_RE = re.compile(r"[^\w\s]")
_HALF = Decimal("0.5")
_DOUBLE = Decimal(2)
_TWO_PLACES = Decimal("0.01")
# Explicit pack markers inside a name: "10's" or "1x15". A bare number is a strength, not a pack.
_PACK_MARKER_RE = re.compile(
    r"\(?\s*(?:\b1\s*[x×*]\s*(\d{1,3})|\b(\d{1,3})\s*['’`]\s*s)(?![A-Za-z0-9])\s*\)?", re.IGNORECASE
)
_PACK_CELL_RE = re.compile(
    r"(?:1\s*[x×*]\s*)?(\d{1,4})\s*(?:['’`]?\s*s|tab(?:let)?s?|cap(?:sule)?s?|ml|gm?)?\.?", re.IGNORECASE
)

# Slow or timed release marked in a brand name. Such a product has its own ceiling, or none.
_RELEASE_RE = re.compile(
    r"\b(?:SR|CR|XR|XL|ER|MR|PR|OD|LA|CD)\b|sustained|extended|modified|prolonged|controlled",
    re.IGNORECASE,
)

UnitInterpretation = Literal["per_pack", "per_unit", "unclear"]


@dataclass(frozen=True)
class IndexedDrug:
    """In-memory projection of a Drug row for fast matching and unit resolution."""

    id: int
    brand_name: str
    normalised_name: str
    composition: str | None
    strength: str | None
    form: str | None
    mrp: Decimal | None
    units_per_pack: int | None
    unit_type: str | None
    mrp_per_unit: Decimal | None


@dataclass(frozen=True)
class UnitResolution:
    """Result of deciding whether a billed unit price is per pack, per unit, or unclear."""

    interpretation: UnitInterpretation
    reference_mrp: Decimal | None


@dataclass(frozen=True)
class MatchResult:
    """Full matching result combining rules-engine DrugMatch with pack/unit pricing."""

    drug_match: DrugMatch
    drug: IndexedDrug
    variants: tuple[IndexedDrug, ...] = ()


def normalise_bill_drug_name(text: str) -> str:
    """Split glued digits/CamelCase, lowercase, strip punctuation, expand abbreviations."""
    spaced = re.sub(r"(\d)([a-zA-Z])", r"\1 \2", text.strip())
    spaced = re.sub(r"([a-zA-Z])(\d)", r"\1 \2", spaced)
    spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", spaced)
    spaced = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", spaced)
    lowered = spaced.lower()
    cleaned = _PUNCT_RE.sub(" ", lowered)
    tokens = [_ABBREVIATIONS.get(tok, tok) for tok in cleaned.split()]
    return " ".join(tokens)


def split_pack_marker(name: str) -> tuple[str, int | None]:
    """Take a printed pack size out of a medicine name: "Dolo 650 15's" -> ("Dolo 650", 15)."""
    found = _PACK_MARKER_RE.search(name)
    if found is None:
        return name, None
    rest = " ".join(f"{name[: found.start()]} {name[found.end() :]}".split())
    return (rest or name), int(found.group(1) or found.group(2)) or None


def parse_pack_cell(text: str) -> int | None:
    """Read the units in a Pack column cell: "10", "10's", "1x15", "100ml". Else None."""
    found = _PACK_CELL_RE.fullmatch(text.strip())
    return (int(found.group(1)) or None) if found else None


class DrugIndex:
    """In-memory index of reference drugs for fast exact and fuzzy brand matching."""

    def __init__(self, drugs: list[IndexedDrug]) -> None:
        self._drugs = drugs
        self._by_norm_name: dict[str, list[IndexedDrug]] = {}
        self._norm_names: list[str] = []
        for d in drugs:
            if d.normalised_name not in self._by_norm_name:
                self._by_norm_name[d.normalised_name] = []
                self._norm_names.append(d.normalised_name)
            self._by_norm_name[d.normalised_name].append(d)

    @classmethod
    def from_session(cls, session: Session) -> "DrugIndex":
        """Load all Drug rows once into memory."""
        stmt = select(
            Drug.id,
            Drug.brand_name,
            Drug.composition,
            Drug.strength,
            Drug.form,
            Drug.mrp,
            Drug.units_per_pack,
            Drug.unit_type,
            Drug.mrp_per_unit,
        )
        rows = session.execute(stmt).all()
        indexed = [
            IndexedDrug(
                id=row.id,
                brand_name=row.brand_name,
                normalised_name=normalise_bill_drug_name(row.brand_name),
                composition=row.composition,
                strength=row.strength,
                form=row.form,
                mrp=row.mrp,
                units_per_pack=row.units_per_pack,
                unit_type=row.unit_type,
                mrp_per_unit=row.mrp_per_unit,
            )
            for row in rows
        ]
        return cls(indexed)

    @classmethod
    def from_session_for_names(cls, session: Session, item_names: list[str]) -> "DrugIndex":
        """Load candidate Drug rows matching prefixes/trigrams on brand_name or composition."""
        prefixes: set[str] = set()
        substrings: set[str] = set()
        for raw_name in item_names:
            norm = normalise_bill_drug_name(raw_name)
            parts = [p for p in norm.split() if len(p) >= 3 and not p.isdigit()]
            if not parts:
                continue
            first = parts[0]
            prefixes.add(first[:3])
            if len(first) >= 4:
                # Include shifted 3-char slice in case first character was misread by OCR
                substrings.add(first[1:4])
            for p in parts[:3]:
                if len(p) >= 4:
                    substrings.add(p[:5])

        if not prefixes and not substrings:
            return cls([])

        filters = [Drug.brand_name.ilike(f"{pfx}%") for pfx in sorted(prefixes)]
        for sub in sorted(substrings):
            filters.append(Drug.brand_name.ilike(f"%{sub}%"))
            filters.append(Drug.composition.ilike(f"%{sub}%"))
        stmt = select(
            Drug.id,
            Drug.brand_name,
            Drug.composition,
            Drug.strength,
            Drug.form,
            Drug.mrp,
            Drug.units_per_pack,
            Drug.unit_type,
            Drug.mrp_per_unit,
        ).where(or_(*filters))
        rows = session.execute(stmt).all()
        indexed = [
            IndexedDrug(
                id=row.id,
                brand_name=row.brand_name,
                normalised_name=normalise_bill_drug_name(row.brand_name),
                composition=row.composition,
                strength=row.strength,
                form=row.form,
                mrp=row.mrp,
                units_per_pack=row.units_per_pack,
                unit_type=row.unit_type,
                mrp_per_unit=row.mrp_per_unit,
            )
            for row in rows
        ]
        return cls(indexed)

    def match(self, name_on_bill: str) -> MatchResult | None:
        """Return the best MatchResult with score >= DRUG_MATCH_THRESHOLD, or None."""
        norm_query = normalise_bill_drug_name(name_on_bill)
        if not norm_query or not self._norm_names:
            return None

        exact_list = self._by_norm_name.get(norm_query)
        if exact_list:
            exact = exact_list[0]
            return MatchResult(
                drug_match=DrugMatch(
                    drug_id=str(exact.id),
                    composition=exact.composition or "",
                    strength=exact.strength or "",
                    form=exact.form or "",
                    match_score=1.0,
                ),
                drug=exact,
                variants=tuple(exact_list),
            )

        best = process.extractOne(
            norm_query,
            self._norm_names,
            scorer=fuzz.token_sort_ratio,
            score_cutoff=DRUG_MATCH_THRESHOLD * 100.0,
        )
        if best is None:
            return None

        matched_name, raw_score, _ = best
        score = round(raw_score / 100.0, 4)
        if score < DRUG_MATCH_THRESHOLD:
            return None

        variants = self._by_norm_name[matched_name]
        drug = variants[0]
        return MatchResult(
            drug_match=DrugMatch(
                drug_id=str(drug.id),
                composition=drug.composition or "",
                strength=drug.strength or "",
                form=drug.form or "",
                match_score=score,
            ),
            drug=drug,
            variants=tuple(variants),
        )


def match_drug(
    name_on_bill: str,
    session: Session,
    index: DrugIndex | None = None,
) -> DrugMatch | None:
    """Match a bill line's medicine name against the drugs table."""
    active_index = index if index is not None else DrugIndex.from_session(session)
    result = active_index.match(name_on_bill)
    return result.drug_match if result is not None else None


def resolve_unit_mrp(drug: IndexedDrug, billed_unit_price: Decimal) -> UnitResolution:
    """Decide whether billed_unit_price is per pack, per unit, or unclear."""
    if drug.mrp is not None and (_HALF * drug.mrp) <= billed_unit_price <= (_DOUBLE * drug.mrp):
        return UnitResolution(
            interpretation="per_pack",
            reference_mrp=drug.mrp.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP),
        )

    if (
        drug.mrp_per_unit is not None
        and (_HALF * drug.mrp_per_unit) <= billed_unit_price <= (_DOUBLE * drug.mrp_per_unit)
    ):
        return UnitResolution(
            interpretation="per_unit",
            reference_mrp=drug.mrp_per_unit.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP),
        )

    return UnitResolution(interpretation="unclear", reference_mrp=None)


def select_variant_and_unit(
    match_res: MatchResult,
    billed_unit_price: Decimal,
    bill_pack_units: int | None = None,
) -> tuple[IndexedDrug, UnitResolution]:
    """Choose the reference pack for a line without letting the billed price pick the size.

    A pack size printed on the bill decides. Without one, several listed sizes are only usable
    when the price is clearly per unit for all of them; otherwise the line is "unclear". Among
    equal sizes the highest MRP is the reference, so the choice never favours an accusation.
    """
    candidates = match_res.variants or (match_res.drug,)
    # "1" says nothing about the size (one bottle, one strip), so it is ignored.
    if bill_pack_units is not None and bill_pack_units > 1:
        same_size = tuple(c for c in candidates if c.units_per_pack == bill_pack_units)
        if not same_size:
            return match_res.drug, UnitResolution(interpretation="unclear", reference_mrp=None)
        candidates = same_size

    highest = max(candidates, key=lambda c: c.mrp or Decimal(0))
    if len({(c.units_per_pack, c.unit_type) for c in candidates}) == 1:
        return highest, resolve_unit_mrp(highest, billed_unit_price)

    if all(resolve_unit_mrp(c, billed_unit_price).interpretation == "per_unit" for c in candidates):
        dearest_unit = max(candidates, key=lambda c: c.mrp_per_unit or Decimal(0))
        return dearest_unit, resolve_unit_mrp(dearest_unit, billed_unit_price)
    return highest, UnitResolution(interpretation="unclear", reference_mrp=None)


def find_cheapest_generic(
    composition: str,
    session: Session,
    *,
    strength: str | None = None,
    form: str | None = None,
    unit_type: str | None = None,
) -> GenericOption | None:
    """Find the cheapest Jan Aushadhi generic matching composition, strength, form, and unit_type."""
    if not composition:
        return None

    stmt = select(Generic).where(Generic.generic_name == composition)
    if strength is not None:
        stmt = stmt.where(Generic.strength == strength)
    if unit_type is not None:
        stmt = stmt.where(Generic.unit_type == unit_type, Generic.mrp_per_unit.is_not(None))
    else:
        stmt = stmt.where(or_(Generic.mrp_per_unit.is_not(None), Generic.mrp.is_not(None)))

    rows = session.scalars(stmt).all()
    if not rows:
        return None

    allowed_forms: frozenset[str] | None = None
    if form:
        norm_form = " ".join(form.strip().lower().split())
        allowed_forms = _COMPATIBLE_FORMS.get(norm_form, frozenset({norm_form}))

    candidates: list[tuple[Decimal, Generic]] = []
    for row in rows:
        if allowed_forms is not None:
            if not row.form:
                continue
            row_base_form = " ".join(row.form.split(" (", 1)[0].strip().lower().split())
            if row_base_form not in allowed_forms:
                continue
        price = row.mrp_per_unit if unit_type is not None else (row.mrp_per_unit or row.mrp)
        if price is None or price <= 0:
            continue
        candidates.append((price, row))

    if not candidates:
        return None

    candidates.sort(key=lambda pair: pair[0])
    best_price, best_row = candidates[0]

    return GenericOption(
        drug_code=best_row.drug_code,
        generic_name=best_row.generic_name,
        strength=best_row.strength or "",
        unit_price=best_price,
        source_version=best_row.source_version,
        unit_type=best_row.unit_type or unit_type,
    )


_COMPATIBLE_FORMS: dict[str, frozenset[str]] = {
    "tablet": frozenset({"tablet"}),
    "capsule": frozenset({"capsule"}),
    "syrup": frozenset({"syrup", "suspension", "oral liquid", "solution"}),
    "suspension": frozenset({"suspension", "syrup", "oral liquid"}),
    "injection": frozenset({"injection", "powder"}),
    "drops": frozenset({"drops", "solution"}),
    "cream": frozenset({"cream", "ointment", "gel"}),
    "ointment": frozenset({"ointment", "cream", "gel"}),
    "gel": frozenset({"gel", "cream", "ointment"}),
    "suppository": frozenset({"suppository"}),
    "inhaler": frozenset({"inhaler"}),
}


def _forms_compatible(drug_form: str | None, ceiling_form: str | None) -> bool:
    if not drug_form or not ceiling_form:
        return True
    df = drug_form.strip().lower()
    cf = ceiling_form.strip().lower()
    if df == cf:
        return True
    return cf in _COMPATIBLE_FORMS.get(df, frozenset())


def _ceiling_unit(unit: str | None) -> str:
    """The unit a ceiling price is quoted per: "1 Tablet" -> "tablet", "1 ML" -> "ml"."""
    text = (unit or "").strip().lower()
    text = re.sub(r"^\d+\s*", "", text)
    return {"capusle": "capsule", "gm": "g", "gram": "g"}.get(text, text)


def _unit_compatible(drug_unit_type: str | None, ceiling_unit: str | None) -> bool:
    """True when the ceiling is quoted per the same unit the drug is counted in.

    A price per ml cannot be turned into a pack price when the pack is counted in vials (the
    volume is unknown), and the other way round; using it would set the allowed price too low.
    When the drug's unit is unknown only tablets and capsules, the common case, are accepted.
    """
    wanted = _ceiling_unit(ceiling_unit)
    if drug_unit_type:
        return _ceiling_unit(drug_unit_type) == wanted
    return wanted in ("tablet", "capsule")


def find_ceiling_price(
    drug: IndexedDrug,
    session: Session,
    as_of: date | None = None,
) -> CeilingPrice | None:
    """Find newest NPPA ceiling price (not after as_of) matching composition, strength, form.

    When the newest list gives several prices (they differ by pack), the highest is used, so the
    doubt never counts against the seller. A modified-release brand gets no ceiling, because the
    plain product's lower price would wrongly apply to it. A price quoted per a different unit
    than the drug is counted in (per ml against vials) is not used.
    """
    if not drug.composition or not drug.strength or _RELEASE_RE.search(drug.brand_name):
        return None

    ref_date = as_of or date.today()
    stmt = (
        select(DBCeilingPrice)
        .where(
            DBCeilingPrice.formulation == drug.composition,
            DBCeilingPrice.strength == drug.strength,
            DBCeilingPrice.effective_date <= ref_date,
        )
    )
    candidates = [
        row
        for row in session.scalars(stmt).all()
        if _forms_compatible(drug.form, row.form) and _unit_compatible(drug.unit_type, row.unit)
    ]
    if not candidates:
        return None
    row = max(candidates, key=lambda c: (c.effective_date, c.ceiling_price))
    return CeilingPrice(
        formulation=row.formulation,
        strength=row.strength,
        form=row.form,
        unit=row.unit,
        ceiling_price=row.ceiling_price,
        order_no=row.order_no,
        effective_date=row.effective_date,
        source_version=row.source_version,
    )
