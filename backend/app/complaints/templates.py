"""Deterministic complaint and clarification templates in English, Hindi, and Telugu."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.display import get_check_label


@dataclass(frozen=True)
class OverchargeEntry:
    """Fact extracted strictly from a stored flag with severity == 'overcharge'."""

    item_name: str
    check: str
    amount: Decimal | None
    label: str = ""
    summary: str = ""
    reference: str = ""
    calculation: str = ""


@dataclass(frozen=True)
class ComplaintContext:
    """Verified facts passed to deterministic complaint templates."""

    bill_id: int
    total_billed: Decimal | None
    total_possible_overcharge: Decimal | None
    overcharge_items: list[OverchargeEntry]
    unverified_items: list[str]
    tone: str = "polite"


def _fmt_rs(value: Decimal | None) -> str | None:
    if value is None:
        return None
    return f"₹{value.quantize(Decimal('0.01'))}"


def _entry_label(entry: OverchargeEntry) -> str:
    return entry.label or get_check_label(entry.check)


def _ensure_period(text: str) -> str:
    stripped = text.strip()
    if not stripped:
        return ""
    return stripped if stripped.endswith((".", "!", "?")) else f"{stripped}."


def _format_overcharge_line_en(entry: OverchargeEntry) -> str:
    label = _entry_label(entry)
    amt = _fmt_rs(entry.amount)
    details: list[str] = []
    if entry.summary:
        details.append(_ensure_period(entry.summary))
    if entry.reference:
        details.append(_ensure_period(f"Reference: {entry.reference}"))
    if entry.calculation:
        details.append(_ensure_period(f"Calculation: {entry.calculation}"))
    elif amt is not None:
        details.append(_ensure_period(f"Excess amount: {amt}"))
    joined = (
        " ".join(details)
        if details
        else (_ensure_period(f"Excess amount: {amt}") if amt else "Possible billing discrepancy.")
    )
    return f"- {entry.item_name} — {label}: {joined}"


def _format_overcharge_line_hi(entry: OverchargeEntry) -> str:
    label = _entry_label(entry)
    amt = _fmt_rs(entry.amount)
    parts = [f"- {entry.item_name} ({label})"]
    if entry.summary:
        parts.append(entry.summary)
    if entry.reference:
        parts.append(f"संदर्भ: {entry.reference}")
    if entry.calculation:
        parts.append(f"गणना: {entry.calculation}")
    elif amt is not None:
        parts.append(f"अतिरिक्त राशि: {amt}")
    return ": ".join(parts[:2]) + (" | " + " | ".join(parts[2:]) if len(parts) > 2 else "")


def _format_overcharge_line_te(entry: OverchargeEntry) -> str:
    label = _entry_label(entry)
    amt = _fmt_rs(entry.amount)
    parts = [f"- {entry.item_name} ({label})"]
    if entry.summary:
        parts.append(entry.summary)
    if entry.reference:
        parts.append(f"ఆధారం: {entry.reference}")
    if entry.calculation:
        parts.append(f"లెక్క: {entry.calculation}")
    elif amt is not None:
        parts.append(f"అదనపు మొత్తం: {amt}")
    return ": ".join(parts[:2]) + (" | " + " | ".join(parts[2:]) if len(parts) > 2 else "")


def render_complaint_template(language: str, ctx: ComplaintContext) -> str:
    """Render a deterministic, respectful complaint or clarification draft."""
    if language == "en":
        return _render_en(ctx)
    if language == "hi":
        return _render_hi(ctx)
    if language == "te":
        return _render_te(ctx)
    raise ValueError(f"Unsupported complaint language: {language}")


def _render_en(ctx: ComplaintContext) -> str:
    lines: list[str] = [
        "Date: [Date]",
        "To: Billing Department / Medical Superintendent",
        "CC: [Hospital / Pharmacy Administrator]",
        "Bill Number: [Bill number]",
        "",
    ]

    if not ctx.overcharge_items:
        lines.extend(
            [
                "Subject: Polite request for itemised clarification on Bill [Bill number]",
                "",
                "Dear Sir/Madam,",
                "",
                "I am writing to respectfully request a clear, itemised breakdown and billing "
                "clarification for Bill [Bill number] dated [Date]"
                + (
                    f" (total billed: {_fmt_rs(ctx.total_billed)})"
                    if ctx.total_billed is not None
                    else ""
                )
                + ".",
                ("No confirmed overcharge was identified in the verified items, however I would "
                "appreciate confirmation of the unit rates, pack sizes, taxes, and discounts applied."),
            ]
        )
    else:
        lines.extend(
            [
                "Subject: Request for review and refund of possible billing discrepancy on Bill [Bill number]",
                "",
                "Dear Sir/Madam,",
                "",
                "I am writing to respectfully request a review of Bill [Bill number] dated [Date]"
                + (
                    f" (total billed: {_fmt_rs(ctx.total_billed)})"
                    if ctx.total_billed is not None
                    else ""
                )
                + ". Based on a check of the billed line items against printed/official reference "
                "prices and bill calculations, the following items show a possible overcharge"
                + (
                    f" (total possible overcharge: {_fmt_rs(ctx.total_possible_overcharge)})"
                    if ctx.total_possible_overcharge is not None
                    and ctx.total_possible_overcharge > Decimal("0.00")
                    else ""
                )
                + ":",
                "",
            ]
        )
        for item in ctx.overcharge_items:
            lines.append(_format_overcharge_line_en(item))
        lines.extend(
            [
                "",
                (
                    "I request that these items be corrected, the excess amount refunded, "
                    "and a written reply be sent to me."
                    if ctx.tone == "firm"
                    else "Kindly review these items and process an appropriate correction or refund "
                    "if confirmed."
                ),
            ]
        )

    if ctx.unverified_items:
        lines.extend(
            [
                "",
                "Items I could not verify (for your clarification only):",
            ]
        )
        for name in ctx.unverified_items:
            lines.append(f"- {name}")

    lines.extend(
        [
            "",
            (
                "If this is not resolved, I will take the matter to the NPPA consumer helpline, "
                "the Pharma Jan Samadhan portal and the District Consumer Commission."
                if ctx.tone == "firm" and ctx.overcharge_items
                else "If this matter is not resolved, I may seek assistance through the NPPA "
                "consumer helpline or Pharma Jan Samadhan."
            ),
            "",
            "Thank you for your time and assistance.",
            "",
            "Sincerely,",
            "[Your name]",
            "",
            "Attached: copy of the bill",
        ]
    )
    return "\n".join(lines)


def _render_hi(ctx: ComplaintContext) -> str:
    lines: list[str] = [
        "दिनांक: [Date]",
        "सेवा में: बिलिंग विभाग / चिकित्सा अधीक्षक",
        "CC: [अस्पताल / फार्मेसी प्रशासक]",
        "बिल संख्या: [Bill number]",
        "",
    ]

    if not ctx.overcharge_items:
        lines.extend(
            [
                "विषय: बिल [Bill number] के संबंध में आइटम-वार स्पष्टीकरण का विनम्र अनुरोध",
                "",
                "महोदय/महोदया,",
                "",
                "मैं दिनांक [Date] के बिल संख्या [Bill number]"
                + (
                    f" (कुल बिल राशि: {_fmt_rs(ctx.total_billed)})"
                    if ctx.total_billed is not None
                    else ""
                )
                + " के संबंध में विनम्रतापूर्वक आइटम-वार विवरण और स्पष्टीकरण का अनुरोध करता/करती हूँ।",
                ("जांचे गए आइटमों में कोई निश्चित अधिक शुल्क नहीं मिला, फिर भी कृपया लागू दरों, "
                "पैक आकार, कर और छूट का विवरण प्रदान करें।"),
            ]
        )
    else:
        lines.extend(
            [
                "विषय: बिल [Bill number] में संभावित अधिक शुल्क की समीक्षा एवं रिफंड का अनुरोध",
                "",
                "महोदय/महोदया,",
                "",
                "मैं दिनांक [Date] के बिल संख्या [Bill number]"
                + (
                    f" (कुल बिल राशि: {_fmt_rs(ctx.total_billed)})"
                    if ctx.total_billed is not None
                    else ""
                )
                + " की विनम्र समीक्षा का अनुरोध करता/करती हूँ। आधिकारिक संदर्भ मूल्यों और बिल गणना के "
                "अनुसार निम्नलिखित मदों में संभावित अधिक शुल्क पाया गया है"
                + (
                    f" (कुल संभावित अधिक शुल्क: {_fmt_rs(ctx.total_possible_overcharge)})"
                    if ctx.total_possible_overcharge is not None
                    and ctx.total_possible_overcharge > Decimal("0.00")
                    else ""
                )
                + ":",
                "",
            ]
        )
        for item in ctx.overcharge_items:
            lines.append(_format_overcharge_line_hi(item))
        lines.extend(
            [
                "",
                (
                    "मैं अनुरोध करता/करती हूँ कि इन मदों में सुधार कर अतिरिक्त राशि वापस की जाए "
                    "और मुझे लिखित उत्तर दिया जाए।"
                    if ctx.tone == "firm"
                    else "कृपया इन मदों की जांच कर आवश्यक सुधार या रिफंड करने की कृपा करें।"
                ),
            ]
        )

    if ctx.unverified_items:
        lines.extend(
            [
                "",
                "मदें जिन्हें मैं सत्यापित नहीं कर सका/सकी (केवल स्पष्टीकरण हेतु):",
            ]
        )
        for name in ctx.unverified_items:
            lines.append(f"- {name}")

    lines.extend(
        [
            "",
            (
                "यदि इसका समाधान नहीं होता है, तो मैं यह मामला NPPA उपभोक्ता हेल्पलाइन, "
                "Pharma Jan Samadhan पोर्टल और जिला उपभोक्ता आयोग के समक्ष ले जाऊंगा/जाऊंगी।"
                if ctx.tone == "firm" and ctx.overcharge_items
                else "यदि इस विषय का समाधान नहीं होता है, तो मैं NPPA उपभोक्ता हेल्पलाइन या "
                "Pharma Jan Samadhan के माध्यम से सहायता ले सकता/सकती हूँ।"
            ),
            "",
            "आपके सहयोग के लिए धन्यवाद।",
            "",
            "भवदीय,",
            "[Your name]",
            "",
            "संलग्न: बिल की प्रति",
        ]
    )
    return "\n".join(lines)


def _render_te(ctx: ComplaintContext) -> str:
    lines: list[str] = [
        "తేదీ: [Date]",
        "కు: బిల్లింగ్ విభాగం / మెడికల్ సూపరింటెండెంట్",
        "CC: [ఆసుపత్రి / ఫార్మసీ నిర్వాహకులు]",
        "బిల్లు నంబర్: [Bill number]",
        "",
    ]

    if not ctx.overcharge_items:
        lines.extend(
            [
                "విషయం: బిల్లు [Bill number] పై వివరమైన స్పష్టత కోసం వినయపూర్వక అభ్యర్థన",
                "",
                "గౌరవనీయులైన వారికి,",
                "",
                "తేదీ [Date] నాటి బిల్లు నంబర్ [Bill number]"
                + (
                    f" (మొత్తం బిల్లు: {_fmt_rs(ctx.total_billed)})"
                    if ctx.total_billed is not None
                    else ""
                )
                + " కు సంబంధించిన ఐటెమ్-వారీ వివరాలు మరియు స్పష్టతను దయచేసి అందించగలరని కోరుతున్నాను.",
                ("ధృవీకరించబడిన అంశాలలో అదనపు ఛార్జీలు కనిపించలేదు, అయినప్పటికీ యూనిట్ ధరలు, ప్యాక్ "
                "పరిమాణం, పన్నులు మరియు తగ్గింపుల వివరాలను తెలియజేయగలరు."),
            ]
        )
    else:
        lines.extend(
            [
                "విషయం: బిల్లు [Bill number] లో సంభావ్య అదనపు ఛార్జీల సమీక్ష మరియు రిఫండ్ అభ్యర్థన",
                "",
                "గౌరవనీయులైన వారికి,",
                "",
                "తేదీ [Date] నాటి బిల్లు నంబర్ [Bill number]"
                + (
                    f" (మొత్తం బిల్లు: {_fmt_rs(ctx.total_billed)})"
                    if ctx.total_billed is not None
                    else ""
                )
                + " ను దయచేసి సమీక్షించగలరని కోరుతున్నాను. అధికారిక ధరలు మరియు బిల్లు లెక్కింపు "
                "ప్రకారం ఈ క్రింది అంశాలలో అదనపు ఛార్జీ అవకాశం కనిపించింది"
                + (
                    f" (మొత్తం సంభావ్య అదనపు ఛార్జీ: {_fmt_rs(ctx.total_possible_overcharge)})"
                    if ctx.total_possible_overcharge is not None
                    and ctx.total_possible_overcharge > Decimal("0.00")
                    else ""
                )
                + ":",
                "",
            ]
        )
        for item in ctx.overcharge_items:
            lines.append(_format_overcharge_line_te(item))
        lines.extend(
            [
                "",
                (
                    "ఈ అంశాలను సరిచేసి, అదనంగా వసూలు చేసిన మొత్తాన్ని తిరిగి చెల్లించాలని, "
                    "మరియు నాకు లిఖితపూర్వక సమాధానం ఇవ్వాలని కోరుతున్నాను."
                    if ctx.tone == "firm"
                    else "దయచేసి ఈ అంశాలను పరిశీలించి తగిన సవరణ లేదా రిఫండ్ చేయగలరని "
                    "వినయపూర్వకంగా కోరుతున్నాను."
                ),
            ]
        )

    if ctx.unverified_items:
        lines.extend(
            [
                "",
                "నేను ధృవీకరించలేకపోయిన అంశాలు (స్పష్టత కోసం మాత్రమే):",
            ]
        )
        for name in ctx.unverified_items:
            lines.append(f"- {name}")

    lines.extend(
        [
            "",
            (
                "ఈ సమస్య పరిష్కారం కాకపోతే, నేను ఈ విషయాన్ని NPPA వినియోగదారుల హెల్ప్‌లైన్, "
                "Pharma Jan Samadhan పోర్టల్ మరియు జిల్లా వినియోగదారుల కమిషన్ వద్దకు "
                "తీసుకెళ్తాను."
                if ctx.tone == "firm" and ctx.overcharge_items
                else "ఈ సమస్య పరిష్కారం కాకపోతే, నేను NPPA వినియోగదారుల హెల్ప్‌లైన్ లేదా Pharma Jan "
                "Samadhan ద్వారా సహాయం తీసుకోవలసి ఉంటుంది."
            ),
            "",
            "మీ సహకారానికి ధన్యవాదాలు.",
            "",
            "ఇట్లు,",
            "[Your name]",
            "",
            "జతపరచబడినవి: బిల్లు కాపీ",
        ]
    )
    return "\n".join(lines)
