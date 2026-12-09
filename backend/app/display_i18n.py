"""Translation tables for flag display labels, summaries, and references (en, hi, te)."""

from __future__ import annotations

from typing import Literal

SupportedLang = Literal["en", "hi", "te"]

CHECK_LABELS_I18N: dict[SupportedLang, dict[str, str]] = {
    "en": {
        "arithmetic": "Calculation error",
        "above_mrp": "Charged above MRP",
        "ceiling_price": "Above government ceiling price",
        "duplicate": "Possible duplicate item",
        "generic_saving": "Cheaper generic available",
        "expiry": "Check expiry date",
    },
    "hi": {
        "arithmetic": "गणना में त्रुटि",
        "above_mrp": "MRP से अधिक शुल्क",
        "ceiling_price": "सरकारी अधिकतम मूल्य से अधिक",
        "duplicate": "संभावित दोहरी प्रविष्टि",
        "generic_saving": "सस्ता जेनेरिक विकल्प उपलब्ध",
        "expiry": "समाप्ति तिथि जांचें",
    },
    "te": {
        "arithmetic": "లెక్కలో లోపం",
        "above_mrp": "MRP కంటే ఎక్కువ వసూలు",
        "ceiling_price": "ప్రభుత్వ గరిష్ట ధర కంటే ఎక్కువ",
        "duplicate": "నకిలీ అంశం కావచ్చు",
        "generic_saving": "తక్కువ ధర జనరిక్ అందుబాటులో ఉంది",
        "expiry": "గడువు తేదీ తనిఖీ చేయండి",
    },
}

DISPLAY_STRINGS: dict[SupportedLang, dict[str, str]] = {
    "en": {
        "not_counted": "Not counted",
        "not_calculated_unverified": "Not calculated (could not verify)",
        "not_calculated_review": "Not counted (needs manual review)",
        "not_calculated_stale": "Not counted (reference price list is outdated)",
        "not_counted_tax_missing": "Not counted (tax not printed on bill; needs review)",
        "informational_only": "Informational only",
        "above_mrp_review_summary": (
            "Unit price {unit_price} is higher than matched MRP {mrp}, "
            "but medicine match confidence is below 95%."
        ),
        "above_mrp_dataset_review_summary": (
            "Unit price {unit_price} is higher than the MRP {mrp} in our medicine database. "
            "The bill prints no MRP and the database price may be out of date, "
            "so check the MRP on the pack."
        ),
        "above_mrp_summary": "Unit price {unit_price} is higher than MRP {mrp}.",
        "ceiling_stale_summary": (
            "NPPA ceiling price list is {age_days} days old "
            "(older than {max_age_days} days); please verify."
        ),
        "ceiling_summary": (
            "Unit price {unit_price} exceeds allowed NPPA price {allowed} "
            "(ceiling {ceiling} plus GST)."
        ),
        "arith_line_summary": "Line total {billed} is higher than {qty} × {unit_price} ({expected}).",
        "arith_bill_summary": "Bill total {bill_total} is higher than expected total {expected_total}.",
        "arith_fallback_summary": "Bill arithmetic mismatch.",
        "duplicate_summary": "Matches line {first_line} on {item_date} (batch {batch}).",
        "duplicate_fallback_summary": "Possible duplicate billing line.",
        "generic_saving_summary": (
            "Jan Aushadhi has a medicine with the same listed ingredient and strength for "
            "{diff_text} less {unit_phrase}. Salt and formulation can differ — ask your pharmacist "
            "or doctor before switching."
        ),
        "generic_saving_fallback": (
            "Jan Aushadhi has a lower-priced option with the same listed ingredient."
        ),
        "generic_less_word": "less",
        "ref_mrp_bill": "MRP printed on bill",
        "ref_imd": "Indian medicine dataset ({sv})",
        "ref_jan_aushadhi": "Jan Aushadhi (PMBJP) generic list ({sv})",
        "ref_jan_aushadhi_default": "Jan Aushadhi (PMBJP) price list",
        "ref_nppa": "NPPA ceiling price list",
        "ref_nppa_order": "order {order_no}",
        "ref_nppa_effective": "effective {eff_date}",
        "ref_line_arith": "Bill line calculation",
        "ref_bill_arith": "Bill summary calculation",
        "ref_arith": "Bill calculation",
        "ref_same_bill": "Same-bill line comparison",
        "ref_expiry": "Expiry date printed on bill",
        "expiry_expired_summary": "Printed expiry {expiry} is before the bill date {bill_date}. Check the pack before using it.",
        "expiry_near_summary": "Printed expiry {expiry} is only {days_left} days after the bill date. Check the pack and use it soon.",
        "expiry_fallback_summary": "Check the expiry date printed on the pack.",
        "ref_mrp": "MRP reference",
        "ref_check": "Reference check",
        "unverified_ocr": "Bill text was not clear enough to verify reliably.",
        "unverified_match": "Could not match this medicine reliably to a reference price.",
        "unverified_pack": "The pack size is not clear, so the price could not be compared.",
        "unverified_subtotal": "Extracted line totals did not match the printed subtotal.",
        "unverified_unparsed": (
            "Some table rows could not be read, so the bill total was not verified."
        ),
        "unverified_fallback": "Could not verify this item.",
    },
    "hi": {
        "not_counted": "शामिल नहीं",
        "not_calculated_unverified": "गणना नहीं की गई (सत्यापित नहीं हो सका)",
        "not_calculated_review": "शामिल नहीं (मैनुअल जांच आवश्यक)",
        "not_calculated_stale": "शामिल नहीं (संदर्भ मूल्य सूची पुरानी है)",
        "not_counted_tax_missing": "शामिल नहीं (बिल पर कर दर्ज नहीं है; जांच आवश्यक)",
        "informational_only": "केवल जानकारी के लिए",
        "above_mrp_review_summary": (
            "प्रति इकाई मूल्य {unit_price} मिलान किए गए MRP {mrp} से अधिक है, "
            "लेकिन दवा मिलान का विश्वास स्तर 95% से कम है।"
        ),
        "above_mrp_dataset_review_summary": (
            "प्रति इकाई मूल्य {unit_price} हमारे दवा डेटाबेस के MRP {mrp} से अधिक है। "
            "बिल पर MRP छपा नहीं है और डेटाबेस का मूल्य पुराना हो सकता है, "
            "इसलिए पैक पर छपा MRP जांचें।"
        ),
        "above_mrp_summary": "प्रति इकाई मूल्य {unit_price}, MRP {mrp} से अधिक है।",
        "ceiling_stale_summary": (
            "NPPA अधिकतम मूल्य सूची {age_days} दिन पुरानी है "
            "({max_age_days} दिनों से अधिक); कृपया स्वयं जांचें।"
        ),
        "ceiling_summary": (
            "प्रति इकाई मूल्य {unit_price} अनुमत NPPA मूल्य {allowed} से अधिक है "
            "(अधिकतम मूल्य {ceiling} + GST)।"
        ),
        "arith_line_summary": "पंक्ति का कुल {billed}, {qty} × {unit_price} ({expected}) से अधिक है।",
        "arith_bill_summary": "बिल का कुल योग {bill_total}, अपेक्षित कुल {expected_total} से अधिक है।",
        "arith_fallback_summary": "बिल की गणना में अंतर है।",
        "duplicate_summary": "पंक्ति {first_line} ({item_date}, बैच {batch}) से मेल खाता है।",
        "duplicate_fallback_summary": "संभावित दोहरी बिलिंग प्रविष्टि।",
        "generic_saving_summary": (
            "जन औषधि में इसी सूचीबद्ध घटक और क्षमता की दवा {unit_phrase} {diff_text} कम कीमत पर उपलब्ध है। "
            "सॉल्ट और फ़ॉर्मूलेशन अलग हो सकते हैं — बदलने से पहले अपने फ़ार्मासिस्ट या डॉक्टर से पूछें।"
        ),
        "generic_saving_fallback": (
            "जन औषधि में इसी सूचीबद्ध घटक का कम कीमत वाला विकल्प उपलब्ध है।"
        ),
        "generic_less_word": "कम",
        "ref_mrp_bill": "बिल पर छपा MRP",
        "ref_imd": "भारतीय दवा डेटासेट ({sv})",
        "ref_jan_aushadhi": "जन औषधि (PMBJP) जेनेरिक सूची ({sv})",
        "ref_jan_aushadhi_default": "जन औषधि (PMBJP) मूल्य सूची",
        "ref_nppa": "NPPA अधिकतम मूल्य सूची",
        "ref_nppa_order": "आदेश {order_no}",
        "ref_nppa_effective": "प्रभावी {eff_date}",
        "ref_line_arith": "बिल पंक्ति गणना",
        "ref_bill_arith": "बिल सारांश गणना",
        "ref_arith": "बिल गणना",
        "ref_same_bill": "एक ही बिल की पंक्तियों की तुलना",
        "ref_expiry": "बिल पर छपी समाप्ति तिथि",
        "expiry_expired_summary": "छपी समाप्ति तिथि {expiry} बिल की तिथि {bill_date} से पहले है। उपयोग से पहले पैकेट जांचें।",
        "expiry_near_summary": "छपी समाप्ति तिथि {expiry} बिल की तिथि के केवल {days_left} दिन बाद है। पैकेट जांचें और जल्दी उपयोग करें।",
        "expiry_fallback_summary": "पैकेट पर छपी समाप्ति तिथि जांचें।",
        "ref_mrp": "MRP संदर्भ",
        "ref_check": "संदर्भ जांच",
        "unverified_ocr": "बिल का पाठ इतना स्पष्ट नहीं था कि भरोसे के साथ सत्यापित किया जा सके।",
        "unverified_match": "इस दवा का संदर्भ मूल्य से भरोसेमंद मिलान नहीं हो सका।",
        "unverified_pack": "पैक का आकार साफ़ नहीं है, इसलिए कीमत की तुलना नहीं हो सकी।",
        "unverified_subtotal": "निकाली गई पंक्तियों का योग छपे उप-योग से मेल नहीं खाता।",
        "unverified_unparsed": "तालिका की कुछ पंक्तियाँ पढ़ी नहीं जा सकीं, इसलिए बिल का कुल योग सत्यापित नहीं हुआ।",
        "unverified_fallback": "इस मद को सत्यापित नहीं किया जा सका।",
    },
    "te": {
        "not_counted": "లెక్కించబడలేదు",
        "not_calculated_unverified": "లెక్కించబడలేదు (ధృవీకరించలేకపోయాము)",
        "not_calculated_review": "లెక్కించబడలేదు (పరిశీలన అవసరం)",
        "not_calculated_stale": "లెక్కించబడలేదు (సూచన ధరల పట్టిక పాతది)",
        "not_counted_tax_missing": "లెక్కించబడలేదు (బిల్లులో పన్ను ముద్రించలేదు; పరిశీలన అవసరం)",
        "informational_only": "సమాచారం కోసం మాత్రమే",
        "above_mrp_review_summary": (
            "యూనిట్ ధర {unit_price} సరిపోలిన MRP {mrp} కంటే ఎక్కువగా ఉంది, "
            "కానీ మందు సరిపోలిక నమ్మకం 95% కంటే తక్కువగా ఉంది."
        ),
        "above_mrp_dataset_review_summary": (
            "యూనిట్ ధర {unit_price} మా మందుల డేటాబేస్‌లోని MRP {mrp} కంటే ఎక్కువగా ఉంది. "
            "బిల్లుపై MRP ముద్రించలేదు, డేటాబేస్ ధర పాతది కావచ్చు, "
            "కాబట్టి ప్యాక్‌పై ఉన్న MRPని చూడండి."
        ),
        "above_mrp_summary": "యూనిట్ ధర {unit_price}, MRP {mrp} కంటే ఎక్కువగా ఉంది.",
        "ceiling_stale_summary": (
            "NPPA గరిష్ట ధరల పట్టిక {age_days} రోజుల పాతది "
            "({max_age_days} రోజుల కంటే ఎక్కువ); దయచేసి సరిచూసుకోండి."
        ),
        "ceiling_summary": (
            "యూనిట్ ధర {unit_price} అనుమతించిన NPPA ధర {allowed} కంటే ఎక్కువగా ఉంది "
            "(గరిష్ట ధర {ceiling} + GST)."
        ),
        "arith_line_summary": "వరుస మొత్తం {billed}, {qty} × {unit_price} ({expected}) కంటే ఎక్కువగా ఉంది.",
        "arith_bill_summary": "బిల్లు మొత్తం {bill_total}, అంచనా మొత్తం {expected_total} కంటే ఎక్కువగా ఉంది.",
        "arith_fallback_summary": "బిల్లు లెక్కలో తేడా ఉంది.",
        "duplicate_summary": "వరుస {first_line} ({item_date}, బ్యాచ్ {batch}) తో సరిపోలుతోంది.",
        "duplicate_fallback_summary": "నకిలీ బిల్లింగ్ వరుస కావచ్చు.",
        "generic_saving_summary": (
            "జన ఔషధిలో ఇదే నమోదైన మూలపదార్థం మరియు శక్తి గల మందు {unit_phrase} {diff_text} తక్కువ ధరకు అందుబాటులో ఉంది. "
            "సాల్ట్ మరియు ఫార్ములేషన్ మారవచ్చు — మార్చే ముందు మీ ఫార్మసిస్ట్ లేదా డాక్టర్‌ను అడగండి."
        ),
        "generic_saving_fallback": (
            "జన ఔషధిలో ఇదే నమోదైన మూలపదార్థంతో తక్కువ ధర ఎంపిక ఉంది."
        ),
        "generic_less_word": "తక్కువ",
        "ref_mrp_bill": "బిల్లుపై ముద్రించిన MRP",
        "ref_imd": "భారతీయ మందుల డేటాసెట్ ({sv})",
        "ref_jan_aushadhi": "జన ఔషధి (PMBJP) జనరిక్ జాబితా ({sv})",
        "ref_jan_aushadhi_default": "జన ఔషధి (PMBJP) ధరల జాబితా",
        "ref_nppa": "NPPA గరిష్ట ధరల జాబితా",
        "ref_nppa_order": "ఉత్తర్వు {order_no}",
        "ref_nppa_effective": "అమలు {eff_date}",
        "ref_line_arith": "బిల్లు వరుస లెక్క",
        "ref_bill_arith": "బిల్లు సారాంశం లెక్క",
        "ref_arith": "బిల్లు లెక్క",
        "ref_same_bill": "అదే బిల్లులోని వరుసల పోలిక",
        "ref_expiry": "బిల్లుపై ముద్రించిన గడువు తేదీ",
        "expiry_expired_summary": "ముద్రించిన గడువు తేదీ {expiry} బిల్లు తేదీ {bill_date} కంటే ముందు ఉంది. వాడే ముందు ప్యాక్‌ను తనిఖీ చేయండి.",
        "expiry_near_summary": "ముద్రించిన గడువు తేదీ {expiry} బిల్లు తేదీ తర్వాత కేవలం {days_left} రోజులే ఉంది. ప్యాక్‌ను తనిఖీ చేసి త్వరగా వాడండి.",
        "expiry_fallback_summary": "ప్యాక్‌పై ముద్రించిన గడువు తేదీని తనిఖీ చేయండి.",
        "ref_mrp": "MRP సూచన",
        "ref_check": "సూచన తనిఖీ",
        "unverified_ocr": "బిల్లులోని అక్షరాలు స్పష్టంగా లేనందున నమ్మకంగా ధృవీకరించలేకపోయాము.",
        "unverified_match": "ఈ మందును సూచన ధరతో నమ్మకంగా సరిపోల్చలేకపోయాము.",
        "unverified_pack": "ప్యాక్ పరిమాణం స్పష్టంగా లేనందున ధరను పోల్చలేకపోయాము.",
        "unverified_subtotal": "తీసిన వరుసల మొత్తం ముద్రించిన ఉప-మొత్తంతో సరిపోలలేదు.",
        "unverified_unparsed": "పట్టికలోని కొన్ని వరుసలు చదవలేకపోయాము, అందువల్ల బిల్లు మొత్తం ధృవీకరించబడలేదు.",
        "unverified_fallback": "ఈ అంశాన్ని ధృవీకరించలేకపోయాము.",
    },
}


UNIT_PHRASES_I18N: dict[SupportedLang, dict[str, str]] = {
    "en": {
        "tablet": "per tablet",
        "capsule": "per capsule",
        "strip": "per strip",
        "pack": "per pack",
        "ml": "per ml",
        "g": "per g",
        "vial": "per vial",
        "bottle": "per bottle",
        "default": "per unit",
    },
    "hi": {
        "tablet": "प्रति टैबलेट",
        "capsule": "प्रति कैप्सूल",
        "strip": "प्रति स्ट्रिप",
        "pack": "प्रति पैक",
        "ml": "प्रति ml",
        "g": "प्रति g",
        "vial": "प्रति वायल",
        "bottle": "प्रति बोतल",
        "default": "प्रति इकाई",
    },
    "te": {
        "tablet": "టాబ్లెట్‌కు",
        "capsule": "క్యాప్సూల్‌కు",
        "strip": "స్ట్రిప్‌కు",
        "pack": "ప్యాక్‌కు",
        "ml": "mlకు",
        "g": "gకు",
        "vial": "వయల్‌కు",
        "bottle": "బాటిల్‌కు",
        "default": "యూనిట్‌కు",
    },
}


def format_unit_phrase(unit_type: str | None, lang: SupportedLang = "en") -> str:
    """Return localized 'per <unit>' phrase for generic-saving messages."""
    table = UNIT_PHRASES_I18N[lang]
    if not unit_type:
        return table["default"]
    key = unit_type.strip().lower()
    if key in table:
        return table[key]
    return f"per {key}" if lang == "en" else table["default"]


def normalize_lang(lang: str | None) -> SupportedLang:
    """Return a supported language code, defaulting to 'en'."""
    if lang in ("en", "hi", "te"):
        return lang
    return "en"
