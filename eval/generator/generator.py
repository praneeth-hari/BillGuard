"""Deterministic synthetic Indian pharmacy bill generator (JSON + PNG)."""

import json
import random
import sqlite3
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from pipeline.matching.matcher import _RELEASE_RE

_TWO_PLACES = Decimal("0.01")
_SHOPS = [
    ("SAMPLE - Sunrise Demo Pharmacy", "12 MG Road, Secunderabad, Telangana 500003"),
    ("SAMPLE - Lotus Care Chemists (Demo)", "45 Residency Road, Bengaluru, Karnataka 560025"),
    ("SAMPLE - Narmada Medicals (Demo)", "88 Anna Salai, Chennai, Tamil Nadu 600002"),
    ("SAMPLE - Banyan Health Store (Demo)", "19 FC Road, Pune, Maharashtra 411004"),
]
_DIFFICULTIES = ("clean", "phone_photo", "poor_scan")
_HOSPITAL_SERVICES = [
    ("Room Charges - General Ward", Decimal("1500.00")),
    ("Doctor Consultation Fee", Decimal("500.00")),
    ("Nursing Care Charges", Decimal("350.00")),
    ("Diagnostic Lab Panel", Decimal("850.00")),
]


@dataclass(frozen=True)
class SeedDrug:
    """Reference drug sampled from dev.sqlite."""

    name: str
    composition: str | None
    mrp: Decimal
    units_per_pack: int | None
    ceiling_per_pack: Decimal | None
    generic_per_pack: Decimal | None = None
    # The drug has some NPPA ceiling price, even if it cannot be used for a planted error
    # (a unit that differs from the pack unit, or a modified-release brand).
    has_ceiling: bool = False


def _round2(val: Decimal) -> Decimal:
    return val.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)


def load_seed_drugs(db_path: Path) -> list[SeedDrug]:
    """Load real drugs (and matching NPPA ceiling prices) from dev.sqlite."""
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    has_generics = (
        cur.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='generics'"
        ).fetchone()
        is not None
    )
    gen_select = (
        """(
                   SELECT MIN(g.mrp_per_unit)
                   FROM generics g
                   WHERE g.generic_name = d.composition
                     AND g.strength = d.strength
                     AND g.unit_type = d.unit_type
                     AND g.mrp_per_unit IS NOT NULL
               )"""
        if has_generics
        else "NULL"
    )
    rows = cur.execute(
        f"""
        SELECT d.brand_name, d.composition, d.mrp, d.units_per_pack, c.ceiling_price,
               {gen_select} AS gen_unit_mrp, d.unit_type, c.unit
        FROM drugs d
        LEFT JOIN (
            -- One row per formulation: the highest price, as the product's lookup uses.
            SELECT formulation, strength, form, unit, MAX(ceiling_price) AS ceiling_price
            FROM ceiling_prices
            GROUP BY formulation, strength, form
        ) c
          ON d.composition = c.formulation
         AND d.strength = c.strength
         AND d.form = c.form
        WHERE d.mrp IS NOT NULL
          AND d.mrp >= 10
          AND d.mrp <= 500
          AND d.units_per_pack IS NOT NULL
          AND d.units_per_pack >= 1
        LIMIT 300
        """
    ).fetchall()
    con.close()

    drugs: list[SeedDrug] = []
    for name, comp, mrp, upp, ceil, gen_unit_mrp, unit_type, ceil_unit in rows:
        mrp_dec = _round2(Decimal(str(mrp)))
        # A planted ceiling error needs a per-unit ceiling in the same unit as the pack, and a
        # brand the product would compare with it (not modified release).
        usable = (
            ceil is not None
            and upp
            and unit_type in ("tablet", "capsule")
            and (ceil_unit or "").strip().lower() == f"1 {unit_type}"
            and not _RELEASE_RE.search(name)
        )
        ceil_pack = _round2(Decimal(str(ceil)) * Decimal(int(upp))) if usable else None
        gen_pack = (
            _round2(Decimal(str(gen_unit_mrp)) * Decimal(int(upp)))
            if gen_unit_mrp is not None and upp
            else None
        )
        drugs.append(
            SeedDrug(
                name=name,
                composition=comp,
                mrp=mrp_dec,
                units_per_pack=int(upp) if upp else None,
                ceiling_per_pack=ceil_pack,
                generic_per_pack=gen_pack,
                has_ceiling=ceil is not None,
            )
        )
    return drugs


# (x, align) per column of the MRP table: left-aligned text, right-aligned numbers.
_MRP_TABLE_COLUMNS: tuple[tuple[int, str], ...] = (
    (32, "left"), (80, "left"), (330, "left"), (430, "left"),
    (560, "right"), (660, "right"), (760, "right"), (880, "right"),
)
_MRP_TABLE_HEADINGS = ("S.No", "Item", "Batch", "Exp", "Qty", "MRP", "Rate", "Amount")


def _draw_table_row(
    draw: ImageDraw.ImageDraw, font: ImageFont.ImageFont, y: int, cells: tuple[str, ...]
) -> None:
    for (x, align), text in zip(_MRP_TABLE_COLUMNS, cells, strict=True):
        if align == "right":
            x = int(x - draw.textlength(text, font=font))
        draw.text((x, y), text, fill="black", font=font)


def _render_bill_image(bill: dict[str, Any], out_path: Path, rng: random.Random) -> None:
    width, height = 1020, 380 + 46 * len(bill["items"])
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=15)

    y = 24
    draw.text((32, y), bill["shop_name"], fill="black", font=font)
    y += 24
    draw.text((32, y), bill["shop_address"], fill="black", font=font)
    y += 28
    draw.text(
        (32, y),
        f"Bill No: {bill['bill_no']}   Date: {bill['bill_date']}   [SYNTHETIC SAMPLE]",
        fill="black",
        font=font,
    )
    y += 32
    draw.line([(32, y), (width - 32, y)], fill="black", width=2)
    y += 12
    # Bills with an "mrp" on every item print an MRP column before Rate (like most real
    # pharmacy bills), drawn as a table with each cell at a fixed position so values sit
    # under their headings. The evaluation set has no MRP, so its images are unchanged.
    print_mrp = all(item.get("mrp") for item in bill["items"])
    if print_mrp:
        _draw_table_row(draw, font, y, _MRP_TABLE_HEADINGS)
    else:
        draw.text(
            (32, y),
            f"{'S.No':<5} {'Item':<34} {'Batch':<10} {'Exp':<9} {'Qty':>5} {'Rate':>10} "
            f"{'Amount':>11}",
            fill="black",
            font=font,
        )
    y += 24
    draw.line([(32, y), (width - 32, y)], fill="black", width=1)
    y += 12

    for idx, item in enumerate(bill["items"], start=1):
        if print_mrp:
            cells = (
                str(idx), item["name"][:32], item["batch"], item["expiry"], str(item["qty"]),
                str(item["mrp"]), str(item["unit_price"]), str(item["amount"]),
            )
            _draw_table_row(draw, font, y, cells)
        else:
            line = (
                f"{idx:<5} {item['name'][:32]:<34} {item['batch']:<10} "
                f"{item['expiry']:<9} {item['qty']:>5} {item['unit_price']:>10} "
                f"{item['amount']:>11}"
            )
            draw.text((32, y), line, fill="black", font=font)
        y += 36

    y += 12
    draw.line([(32, y), (width - 32, y)], fill="black", width=1)
    y += 16
    draw.text((620, y), f"Subtotal:    Rs. {bill['subtotal']}", fill="black", font=font)
    y += 24
    gst_pct = (Decimal(bill["gst_rate"]) * Decimal(100)).quantize(Decimal(1))
    draw.text((620, y), f"GST ({gst_pct}%):    Rs. {bill['tax_total']}", fill="black", font=font)
    y += 24
    draw.text((620, y), f"Discount:    Rs. {bill['discount_total']}", fill="black", font=font)
    y += 24
    draw.text((620, y), f"Grand Total: Rs. {bill['bill_total']}", fill="black", font=font)

    difficulty = bill["difficulty"]
    if difficulty in ("phone_photo", "poor_scan"):
        angle = rng.uniform(-1.5, 1.5) if difficulty == "phone_photo" else rng.uniform(-3.0, 3.0)
        img = img.rotate(angle, fillcolor="white", expand=False)
        brightness = rng.uniform(0.85, 1.05) if difficulty == "phone_photo" else rng.uniform(0.75, 0.95)
        img = ImageEnhance.Brightness(img).enhance(brightness)
        if difficulty == "poor_scan":
            img = img.filter(ImageFilter.GaussianBlur(radius=0.8))
            pixels = img.load()
            for _ in range(1500):
                px = rng.randrange(0, width)
                py = rng.randrange(0, height)
                delta = rng.randint(-35, 35)
                r, g, b = pixels[px, py]
                pixels[px, py] = (
                    max(0, min(255, r + delta)),
                    max(0, min(255, g + delta)),
                    max(0, min(255, b + delta)),
                )

    img.save(out_path)


def generate_bills(
    count: int,
    seed: int,
    out_dir: Path,
    db_path: Path,
    gst_rate: str = "0.05",
) -> list[Path]:
    """Generate `count` deterministic synthetic bills (JSON + PNG) in `out_dir`."""
    rng = random.Random(seed)
    out_dir.mkdir(parents=True, exist_ok=True)
    gst_dec = Decimal(gst_rate)
    all_drugs = load_seed_drugs(db_path)
    no_ceil_drugs = [d for d in all_drugs if not d.has_ceiling]
    gen_drugs = [
        d
        for d in all_drugs
        if d.generic_per_pack is not None and _round2(d.mrp * Decimal("0.90")) > d.generic_per_pack
    ]
    ceil_drugs = [
        d
        for d in all_drugs
        if d.ceiling_per_pack is not None
        and (d.units_per_pack or 0) > 1
        and (d.ceiling_per_pack * (Decimal(1) + gst_dec)) < d.mrp
    ]

    scenarios = ["clean", "above_mrp", "arithmetic_line", "arithmetic_total", "duplicate"]
    if ceil_drugs:
        scenarios.append("ceiling_price")

    pairs = [(s, d) for s in scenarios for d in _DIFFICULTIES]

    generated: list[Path] = []
    for i in range(1, count + 1):
        scenario, difficulty = pairs[(i - 1) % len(pairs)]
        shop_name, shop_address = _SHOPS[(i - 1) % len(_SHOPS)]
        bill_date = f"2026-11-{(i % 28) + 1:02d}"

        # Extra scenarios in the extended (55..108) half of the full set
        effective_scenario = scenario
        if i > 54 and scenario == "clean":
            if i <= 72:
                effective_scenario = "clean_long"
            elif i <= 90:
                effective_scenario = "mixed_services"
            elif gen_drugs:
                effective_scenario = "generic_saving"

        sample_k = 10 if effective_scenario == "clean_long" else (2 if effective_scenario == "mixed_services" else 3)
        chosen_no_ceil = rng.sample(no_ceil_drugs, k=sample_k)
        items: list[dict[str, Any]] = []
        planted: list[dict[str, Any]] = []

        for idx, drug in enumerate(chosen_no_ceil, start=1):
            # Keep rate slightly below MRP (and below ceiling if any) for clean baseline
            rate = _round2(drug.mrp * Decimal("0.90"))
            qty = rng.randint(1, 3)
            amount = _round2(rate * Decimal(qty))
            items.append(
                {
                    "name": drug.name,
                    "qty": qty,
                    "unit_price": str(rate),
                    "amount": str(amount),
                    "batch": f"B{seed}{i:02d}{idx}",
                    "expiry": "12/2027",
                    "date": bill_date,
                }
            )

        if effective_scenario == "mixed_services":
            for s_idx, (svc_name, svc_rate) in enumerate(_HOSPITAL_SERVICES[:2], start=len(items) + 1):
                items.append(
                    {
                        "name": svc_name,
                        "qty": 1,
                        "unit_price": str(svc_rate),
                        "amount": str(svc_rate),
                        "batch": f"SVC{i:02d}{s_idx}",
                        "expiry": "12/2027",
                        "date": bill_date,
                    }
                )

        if scenario == "above_mrp":
            target = chosen_no_ceil[0]
            over_rate = _round2(target.mrp + Decimal("15.00"))
            qty = items[0]["qty"]
            items[0]["unit_price"] = str(over_rate)
            items[0]["amount"] = str(_round2(over_rate * Decimal(qty)))
            planted.append(
                {
                    "check": "above_mrp",
                    "line_no": 1,
                    "expected_overcharge": str(_round2((over_rate - target.mrp) * Decimal(qty))),
                }
            )
        elif scenario == "arithmetic_line":
            orig_amt = Decimal(items[0]["amount"])
            items[0]["amount"] = str(_round2(orig_amt + Decimal("20.00")))
            planted.append(
                {
                    "check": "arithmetic",
                    "line_no": 1,
                    "expected_overcharge": "20.00",
                }
            )
        elif scenario == "duplicate":
            dup = dict(items[0])
            items.append(dup)
            planted.append(
                {
                    "check": "duplicate",
                    "line_no": len(items),
                    "expected_overcharge": "0.00",
                }
            )
        elif effective_scenario == "generic_saving" and gen_drugs:
            gdrug = rng.choice(gen_drugs)
            assert gdrug.generic_per_pack is not None
            billed_rate = _round2(gdrug.mrp * Decimal("0.90"))
            qty = 1
            items[0] = {
                "name": gdrug.name,
                "qty": qty,
                "unit_price": str(billed_rate),
                "amount": str(billed_rate),
                "batch": f"G{seed}{i:02d}1",
                "expiry": "12/2027",
                "date": bill_date,
            }
            planted.append(
                {
                    "check": "generic_saving",
                    "line_no": 1,
                    "expected_overcharge": str(_round2(billed_rate - gdrug.generic_per_pack)),
                }
            )
        elif scenario == "ceiling_price" and ceil_drugs:
            cdrug = rng.choice(ceil_drugs)
            assert cdrug.ceiling_per_pack is not None
            allowed = _round2(cdrug.ceiling_per_pack * (Decimal(1) + gst_dec))
            # Bill between allowed ceiling and MRP (or slightly above allowed)
            billed_rate = _round2(min(cdrug.mrp - Decimal("0.50"), allowed + Decimal("3.00")))
            if billed_rate <= allowed:
                billed_rate = _round2(allowed + Decimal("2.00"))
            qty = 1
            # Many medicines are sold in several pack sizes, so the bill prints the size the
            # way pharmacies do ("10's") and the checker never has to guess it.
            pack_note = f"{cdrug.units_per_pack}'s"
            items[0] = {
                "name": f"{cdrug.name[: 31 - len(pack_note)].rstrip()} {pack_note}",
                "qty": qty,
                "unit_price": str(billed_rate),
                "amount": str(billed_rate),
                "batch": f"C{seed}{i:02d}1",
                "expiry": "12/2027",
                "date": bill_date,
            }
            exact_allowed = cdrug.ceiling_per_pack * (Decimal(1) + gst_dec)
            planted.append(
                {
                    "check": "ceiling_price",
                    "line_no": 1,
                    "expected_overcharge": str(_round2((billed_rate - exact_allowed) * Decimal(qty))),
                }
            )

        subtotal = sum((Decimal(it["amount"]) for it in items), start=Decimal(0))
        tax_total = _round2(subtotal * gst_dec)
        discount_total = Decimal("0.00")
        bill_total = _round2(subtotal + tax_total - discount_total)

        if scenario == "arithmetic_total":
            bill_total = _round2(bill_total + Decimal("25.00"))
            planted.append(
                {
                    "check": "arithmetic",
                    "line_no": None,
                    "expected_overcharge": "25.00",
                }
            )

        bill_obj: dict[str, Any] = {
            "bill_no": f"BG-{seed}-{i:03d}",
            "bill_date": bill_date,
            "shop_name": shop_name,
            "shop_address": shop_address,
            "difficulty": difficulty,
            "scenario": effective_scenario,
            "gst_rate": gst_rate,
            "subtotal": str(_round2(subtotal)),
            "tax_total": str(tax_total),
            "discount_total": str(discount_total),
            "bill_total": str(bill_total),
            "items": items,
            "planted_errors": planted,
        }

        json_path = out_dir / f"bill_{i:03d}.json"
        png_path = out_dir / f"bill_{i:03d}.png"
        json_path.write_text(json.dumps(bill_obj, indent=2), encoding="utf-8")
        _render_bill_image(bill_obj, png_path, rng)
        generated.append(json_path)

    return generated


def render_bill_from_json(json_path: Path, out_path: Path, seed: int = 0) -> None:
    """Render one bill JSON (for example the web app's demo sample) to a PNG."""
    import json

    bill = json.loads(json_path.read_text(encoding="utf-8"))
    _render_bill_image(bill, out_path, random.Random(seed))
