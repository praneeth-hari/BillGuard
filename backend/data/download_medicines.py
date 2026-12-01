"""Download the Indian Medicine Dataset (MIT licence) into backend/data/raw/."""

import argparse
import urllib.request
from pathlib import Path

DEFAULT_URL = (
    "https://raw.githubusercontent.com/junioralive/Indian-Medicine-Dataset/"
    "main/DATA/updated_indian_medicine_data.csv"
)
RAW_DIR = Path(__file__).resolve().parent / "raw"


def download_medicines(
    url: str = DEFAULT_URL,
    dest_dir: Path = RAW_DIR,
    filename: str = "updated_indian_medicine_data.csv",
) -> Path:
    """Download the Indian medicine dataset CSV to dest_dir and return the file path."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_path = dest_dir / filename
    try:
        urllib.request.urlretrieve(url, dest_path)
    except Exception as exc:
        raise RuntimeError(f"Failed to download Indian medicine dataset from {url}: {exc}") from exc
    if not dest_path.exists() or dest_path.stat().st_size < 1024:
        raise RuntimeError(
            f"Downloaded Indian medicine dataset at {dest_path} is missing or unexpectedly small."
        )
    return dest_path


def main() -> None:
    """CLI entry point for downloading the Indian medicine dataset."""
    parser = argparse.ArgumentParser(description="Download Indian Medicine Dataset.")
    parser.add_argument("--url", default=DEFAULT_URL, help="Source CSV URL")
    parser.add_argument(
        "--output",
        type=Path,
        default=RAW_DIR / "updated_indian_medicine_data.csv",
        help="Destination file path",
    )
    args = parser.parse_args()
    path = download_medicines(
        url=args.url,
        dest_dir=args.output.parent,
        filename=args.output.name,
    )
    print(f"Downloaded to {path}")


if __name__ == "__main__":
    main()
