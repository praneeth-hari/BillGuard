"""Shared text, money, and strength normalisation helpers for data ingestion."""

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
    r"(?:\s*[/+]\s*\d+(?:\.\d+)?\s*(?:mcg|µg|ug|mg|gms?|g|ml|l|iu|%))*)",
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
