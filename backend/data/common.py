"""Shared text, money, strength, composition, and pack-size helpers for data ingestion."""

import re
from collections import Counter
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

_CURRENCY_RE = re.compile(r"(?:rs\.?|inr|₹)", re.IGNORECASE)
_BLANK_TOKENS = frozenset({"", "-", "--", "na", "n/a", "none", "null"})

_STRENGTH_TOKEN_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(mcg|µg|ug|mg|gms?|g|ml|l|iu|%)(?![a-z])",
    re.IGNORECASE,
)
_STRENGTH_EXTRACT_RE = re.compile(
    r"(\d+(?:\.\d+)?\s*(?:mcg|µg|ug|mg|gms?|g|ml|l|iu|%)"
    r"(?:\s*[/+]\s*(?:\d+(?:\.\d+)?\s*)?(?:mcg|µg|ug|mg|gms?|g|ml|l|iu|%))*)",
    re.IGNORECASE,
)

_DOSAGE_NOISE_RE = re.compile(
    r"\b(?:tablets?|tabs?|capsules?|caps?|syrups?|injections?|inj|ip|bp|usp)\b",
    re.IGNORECASE,
)

_PACK_CONTAINERS = frozenset({"vial", "ampoule", "bottle", "tube", "sachet", "strip", "box", "pack"})
_UNIT_ALIASES: dict[str, str] = {
    "tablet": "tablet",
    "tablets": "tablet",
    "tab": "tablet",
    "tabs": "tablet",
    "capsule": "capsule",
    "capsules": "capsule",
    "cap": "capsule",
    "caps": "capsule",
    "ml": "ml",
    "gm": "gm",
    "gms": "gm",
    "g": "gm",
    "gram": "gm",
    "grams": "gm",
    "vial": "vial",
    "vials": "vial",
    "ampoule": "ampoule",
    "ampoules": "ampoule",
    "sachet": "sachet",
    "sachets": "sachet",
    "bottle": "bottle",
    "bottles": "bottle",
    "tube": "tube",
    "tubes": "tube",
    "drop": "drop",
    "drops": "drop",
    "respule": "respule",
    "respules": "respule",
    "suppository": "suppository",
    "suppositories": "suppository",
    "unit": "unit",
    "units": "unit",
    "pc": "unit",
    "pcs": "unit",
    "piece": "unit",
    "pieces": "unit",
}
_PACK_RE = re.compile(
    r"(?:^(?P<container>[a-z]+)\s+of\s+)?(?P<qty>\d+)\s*(?P<unit>[a-z]+)?",
    re.IGNORECASE,
)


@dataclass
class IngestSummary:
    """Summary statistics collected during a reference-data ingest."""

    source: str
    version: str
    rows_read: int = 0
    rows_loaded: int = 0
    rows_skipped: int = 0
    skip_reasons: Counter[str] = field(default_factory=Counter)

    def skip(self, reason: str) -> None:
        """Record one skipped row with its reason."""
        self.rows_skipped += 1
        self.skip_reasons[reason] += 1

    def format_summary(self, top_n: int = 5) -> str:
        """Format a human-readable summary of the ingestion run."""
        lines = [
            f"Ingest [{self.source}] version={self.version}",
            f"  rows_read:    {self.rows_read}",
            f"  rows_loaded:  {self.rows_loaded}",
            f"  rows_skipped: {self.rows_skipped}",
        ]
        if self.skip_reasons:
            top = ", ".join(
                f"{reason} ({count})" for reason, count in self.skip_reasons.most_common(top_n)
            )
            lines.append(f"  top_skip_reasons: {top}")
        return "\n".join(lines)


def normalise_text(text: str | None) -> str:
    """Lowercase, trim, and collapse internal whitespace."""
    if text is None:
        return ""
    return " ".join(text.strip().lower().split())


def clean_optional_text(text: str | None) -> str | None:
    """Trim and collapse whitespace, returning None for blank values."""
    if text is None:
        return None
    cleaned = " ".join(text.strip().split())
    return cleaned or None


def parse_money(value: str | float | Decimal | None) -> Decimal | None:
    """Parse an Indian currency string or number into Decimal, or None if blank/invalid."""
    if value is None:
        return None
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)):
        return Decimal(str(value))

    cleaned = value.strip()
    if cleaned.lower() in _BLANK_TOKENS:
        return None

    cleaned = _CURRENCY_RE.sub("", cleaned)
    cleaned = cleaned.replace(",", "").replace("/-", "").strip()
    if cleaned.lower() in _BLANK_TOKENS:
        return None

    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def _format_number(value: Decimal) -> str:
    normalised = value.normalize()
    text = format(normalised, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def _normalise_strength_token(match: re.Match[str]) -> str:
    num = Decimal(match.group(1))
    unit = match.group(2).lower()

    if unit in {"gm", "gms"}:
        unit = "g"
    elif unit in {"ug", "µg"}:
        unit = "mcg"

    if unit == "g" and num < Decimal(1):
        num = num * Decimal(1000)
        unit = "mg"

    if unit == "%":
        return f"{_format_number(num)}%"
    return f"{_format_number(num)} {unit}"


def parse_strength(text: str | None) -> str | None:
    """Extract and normalise drug strength expressions (e.g. '500 mg', '250 mg/5 ml')."""
    if text is None:
        return None
    cleaned = " ".join(text.strip().split())
    if not cleaned:
        return None

    match = _STRENGTH_EXTRACT_RE.search(cleaned)
    if match is None:
        return None

    expr = match.group(1)
    expr = _STRENGTH_TOKEN_RE.sub(_normalise_strength_token, expr)
    expr = re.sub(r"\s*/\s*", "/", expr)
    expr = re.sub(r"\s*\+\s*", " + ", expr)
    return " ".join(expr.split())


def parse_composition_and_strength(
    text: str | None,
    strip_dosage_words: bool = False,
) -> tuple[str | None, str | None]:
    """Normalise composition into alphabetically sorted ingredients with strengths."""
    if text is None:
        return None, None
    cleaned = " ".join(text.strip().split())
    if not cleaned:
        return None, None

    parts = [p.strip() for p in cleaned.split("+") if p.strip()]
    if not parts:
        return None, None

    parsed_items: list[tuple[str, str | None]] = []
    for part in parts:
        strength = parse_strength(part)
        name_part = _STRENGTH_EXTRACT_RE.sub("", part)
        if strip_dosage_words:
            name_part = _DOSAGE_NOISE_RE.sub("", name_part)
        name_part = re.sub(r"[()\[\],]", " ", name_part)
        name_norm = normalise_text(name_part)
        if not name_norm and strength is None:
            continue
        parsed_items.append((name_norm, strength))

    if not parsed_items:
        return None, None

    parsed_items.sort(key=lambda item: (item[0], item[1] or ""))
    comp_parts = [
        f"{name} {strength}".strip() if strength else name
        for name, strength in parsed_items
    ]
    strength_parts = [strength for _, strength in parsed_items if strength]

    composition = " + ".join(comp_parts)
    combined_strength = " + ".join(strength_parts) if strength_parts else None
    return composition, combined_strength


def parse_pack_size(label: str | None) -> tuple[int | None, str | None]:
    """Parse pack size labels into (units_per_pack, unit_type)."""
    cleaned = clean_optional_text(label)
    if cleaned is None:
        return None, None

    match = _PACK_RE.search(cleaned)
    if match is None:
        return None, None

    qty = int(match.group("qty"))
    if qty <= 0:
        return None, None

    raw_unit = (match.group("unit") or "").lower()
    raw_container = (match.group("container") or "").lower()

    unit_type = _UNIT_ALIASES.get(raw_unit)
    if unit_type is None and raw_container in _PACK_CONTAINERS:
        unit_type = _UNIT_ALIASES.get(raw_container, raw_container)
    if unit_type is None and raw_unit:
        unit_type = raw_unit

    return qty, unit_type
