"""Threshold and tolerance constants for the BillGuard rules engine."""

from decimal import Decimal

OCR_CONFIDENCE_THRESHOLD: float = 0.80
DRUG_MATCH_THRESHOLD: float = 0.85
FUZZY_MRP_THRESHOLD: float = 0.95
ARITHMETIC_TOLERANCE: Decimal = Decimal(1)
MAX_REFERENCE_AGE_DAYS: int = 400
