"""Tone options and language-aware evidence in complaint drafts."""

from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.complaints.service import build_complaint_context
from app.complaints.templates import ComplaintContext, OverchargeEntry, render_complaint_template


def _ctx(tone: str, with_overcharge: bool = True) -> ComplaintContext:
    entries = (
        [
            OverchargeEntry(
                item_name="Avomine 25mg",
                check="above_mrp",
                amount=Decimal("30.00"),
                label="Above MRP",
                summary="Charged above the printed MRP.",
            )
        ]
        if with_overcharge
        else []
    )
    return ComplaintContext(
        bill_id=1,
        total_billed=Decimal("250.00"),
        total_possible_overcharge=Decimal("30.00") if with_overcharge else None,
        overcharge_items=entries,
        unverified_items=[],
        tone=tone,
    )


@pytest.mark.parametrize("lang", ["en", "hi", "te"])
def test_firm_tone_changes_the_ask_and_escalation_but_keeps_every_fact(lang: str) -> None:
    polite = render_complaint_template(lang, _ctx("polite"))
    firm = render_complaint_template(lang, _ctx("firm"))
    assert polite != firm
    for text in (polite, firm):
        assert "Avomine 25mg" in text
        assert "₹30.00" in text
        assert "₹250.00" in text
        assert "[Your name]" in text and "[Bill number]" in text and "[Date]" in text
    assert "Consumer" in firm or "उपभोक्ता" in firm or "వినియోగదారుల" in firm


def test_firm_tone_does_not_change_a_clarification_only_draft() -> None:
    assert render_complaint_template("en", _ctx("polite", False)) == render_complaint_template(
        "en", _ctx("firm", False)
    )


def test_polite_is_the_default_tone() -> None:
    default_ctx = ComplaintContext(
        bill_id=1,
        total_billed=None,
        total_possible_overcharge=None,
        overcharge_items=[],
        unverified_items=[],
    )
    assert default_ctx.tone == "polite"


def _bill_with_above_mrp_flag() -> SimpleNamespace:
    item = SimpleNamespace(id=1, name="Avomine 25mg")
    flag = SimpleNamespace(
        check="above_mrp",
        severity="overcharge",
        line_item_id=1,
        amount=Decimal("30.00"),
        message="Charged above MRP.",
        evidence={
            "bill_line_text": "Avomine 25mg",
            "rule": "above_mrp",
            "values_compared": {"unit_price": "130.00", "mrp": "100.00", "qty": "1"},
            "formula": "billed_unit_price > mrp",
        },
    )
    return SimpleNamespace(
        id=1,
        line_items=[item],
        flags=[flag],
        total_billed=Decimal("130.00"),
        total_possible_overcharge=Decimal("30.00"),
    )


def test_evidence_text_follows_the_draft_language() -> None:
    bill = _bill_with_above_mrp_flag()
    english = build_complaint_context(bill, "en").overcharge_items[0]  # type: ignore[arg-type]
    hindi = build_complaint_context(bill, "hi").overcharge_items[0]  # type: ignore[arg-type]
    telugu = build_complaint_context(bill, "te").overcharge_items[0]  # type: ignore[arg-type]
    assert english.summary != hindi.summary
    assert english.summary != telugu.summary
    assert hindi.summary != telugu.summary
    assert any("ऀ" <= ch <= "ॿ" for ch in hindi.summary)
    assert any("ఀ" <= ch <= "౿" for ch in telugu.summary)
