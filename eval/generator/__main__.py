"""CLI entry point: python -m eval.generator --count 20 --seed 42 --out eval/sample_bills/."""

import argparse
from pathlib import Path

from eval.generator.generator import generate_bills


def main() -> None:
    """Generate synthetic pharmacy bills (JSON + PNG)."""
    parser = argparse.ArgumentParser(description="Generate synthetic BillGuard test bills.")
    parser.add_argument("--count", type=int, default=None, help="Number of bills to generate")
    parser.add_argument(
        "--set",
        dest="bill_set",
        choices=["ci", "full"],
        default="ci",
        help="Preset size: ci (54 bills) or full (108 bills)",
    )
    parser.add_argument("--seed", type=int, default=42, help="Random seed for determinism")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("eval/sample_bills"),
        help="Output directory",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=Path("backend/data/raw/dev.sqlite"),
        help="Path to reference SQLite database",
    )
    parser.add_argument(
        "--gst-rate",
        default="0.05",
        help="GST rate as decimal (default 0.05 for 5%)",
    )
    args = parser.parse_args()
    count = args.count if args.count is not None else (108 if args.bill_set == "full" else 54)
    paths = generate_bills(
        count=count,
        seed=args.seed,
        out_dir=args.out,
        db_path=args.db,
        gst_rate=args.gst_rate,
    )
    print(f"Generated {len(paths)} bills in {args.out}")


if __name__ == "__main__":
    main()
