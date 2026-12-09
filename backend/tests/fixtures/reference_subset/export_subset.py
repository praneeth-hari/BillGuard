"""Regenerate backend/tests/fixtures/reference_subset/{drugs,ceiling_prices}.json from dev.sqlite."""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from pipeline.matching.matcher import split_pack_marker


def export_reference_subset(
    db_path: Path,
    bills_dir: Path,
    out_dir: Path,
) -> tuple[int, int]:
    """Export only the drugs and matching NPPA ceiling_prices needed by synthetic bills."""
    item_names: set[str] = set()
    for json_path in sorted(bills_dir.glob("bill_*.json")):
        data = json.loads(json_path.read_text(encoding="utf-8"))
        for item in data.get("items", []):
            name = item.get("name")
            if name:
                # A printed pack size ("15's") is not part of the brand name in the dataset.
                item_names.add(split_pack_marker(str(name))[0])

    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    cur = con.cursor()

    placeholders = ",".join("?" for _ in item_names)
    drug_rows = cur.execute(
        f"""
        SELECT brand_name, composition, strength, form, pack_size,
               units_per_pack, unit_type, mrp, manufacturer, source_version
        FROM drugs
        WHERE brand_name IN ({placeholders})
        ORDER BY brand_name, id
        """,
        sorted(item_names),
    ).fetchall()

    drugs_out = [
        {
            "brand_name": r["brand_name"],
            "composition": r["composition"],
            "strength": r["strength"],
            "form": r["form"],
            "pack_size": r["pack_size"],
            "units_per_pack": r["units_per_pack"],
            "unit_type": r["unit_type"],
            "mrp": str(r["mrp"]) if r["mrp"] is not None else None,
            "manufacturer": r["manufacturer"],
            "source_version": r["source_version"],
        }
        for r in drug_rows
    ]

    comp_keys = {
        (r["composition"], r["strength"], r["form"])
        for r in drug_rows
        if r["composition"] and r["strength"] and r["form"]
    }

    ceiling_rows_seen: set[tuple[str, str, str, str, str]] = set()
    ceilings_out: list[dict[str, str | None]] = []
    for comp, strength, form in sorted(comp_keys):
        c_rows = cur.execute(
            """
            SELECT formulation, strength, form, unit, ceiling_price,
                   order_no, effective_date, source_version
            FROM ceiling_prices
            WHERE formulation = ? AND strength = ? AND form = ?
            ORDER BY effective_date DESC, id
            """,
            (comp, strength, form),
        ).fetchall()
        for cr in c_rows:
            dedup_key = (
                cr["formulation"],
                cr["strength"],
                cr["form"],
                cr["source_version"],
                str(cr["ceiling_price"]),  # keep every pack-wise price: lookup uses the highest
            )
            if dedup_key in ceiling_rows_seen:
                continue
            ceiling_rows_seen.add(dedup_key)
            ceilings_out.append(
                {
                    "formulation": cr["formulation"],
                    "strength": cr["strength"],
                    "form": cr["form"],
                    "unit": cr["unit"],
                    "ceiling_price": str(cr["ceiling_price"]),
                    "order_no": cr["order_no"],
                    "effective_date": str(cr["effective_date"]),
                    "source_version": cr["source_version"],
                }
            )

    comp_names = {r["composition"] for r in drug_rows if r["composition"]}
    generics_out: list[dict[str, str | int | None]] = []
    if comp_names:
        g_placeholders = ",".join("?" for _ in comp_names)
        g_rows = cur.execute(
            f"""
            SELECT drug_code, generic_name, strength, form, unit_size,
                   units_per_pack, unit_type, mrp, mrp_per_unit, source_version
            FROM generics
            WHERE generic_name IN ({g_placeholders})
            ORDER BY drug_code, id
            """,
            sorted(comp_names),
        ).fetchall()
        for gr in g_rows:
            generics_out.append(
                {
                    "drug_code": gr["drug_code"],
                    "generic_name": gr["generic_name"],
                    "strength": gr["strength"],
                    "form": gr["form"],
                    "unit_size": gr["unit_size"],
                    "units_per_pack": gr["units_per_pack"],
                    "unit_type": gr["unit_type"],
                    "mrp": str(gr["mrp"]) if gr["mrp"] is not None else None,
                    "mrp_per_unit": str(gr["mrp_per_unit"]) if gr["mrp_per_unit"] is not None else None,
                    "source_version": gr["source_version"],
                }
            )

    con.close()

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "drugs.json").write_text(
        json.dumps(drugs_out, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (out_dir / "ceiling_prices.json").write_text(
        json.dumps(ceilings_out, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (out_dir / "generics.json").write_text(
        json.dumps(generics_out, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return len(drugs_out), len(ceilings_out)


def main() -> None:
    parser = argparse.ArgumentParser(description="Export CI reference subset from dev.sqlite.")
    parser.add_argument("--db", type=Path, default=Path("backend/data/raw/dev.sqlite"))
    parser.add_argument("--bills", type=Path, default=Path("eval/sample_bills"))
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("backend/tests/fixtures/reference_subset"),
    )
    args = parser.parse_args()
    n_drugs, n_ceil = export_reference_subset(args.db, args.bills, args.out)
    print(f"Exported {n_drugs} drugs and {n_ceil} ceiling_prices to {args.out}")


if __name__ == "__main__":
    main()
