"""Unified CLI entry point for reference-data ingestion."""

import argparse
from collections.abc import Callable
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.db import Base
from data.common import IngestSummary
from data.ingest_ceiling import ingest_ceiling
from data.ingest_generics import ingest_generics
from data.ingest_medicines import ingest_medicines

IngestorFn = Callable[[Session, Path, str], IngestSummary]

SOURCES: dict[str, IngestorFn] = {
    "medicines": ingest_medicines,
    "generics": ingest_generics,
    "ceiling": ingest_ceiling,
}


def run_ingest(
    source: str,
    file_path: Path,
    version: str,
    database_url: str | None = None,
) -> IngestSummary:
    """Run an idempotent ingestion for a given source, file, and version."""
    ingestor = SOURCES[source]
    url = database_url or settings.DATABASE_URL
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with session_factory() as session:
        summary = ingestor(session, file_path, version)

    engine.dispose()
    return summary


def main() -> None:
    """CLI entry point: python -m data.ingest <source> --file <path> --version <label>."""
    parser = argparse.ArgumentParser(description="Ingest BillGuard reference data.")
    parser.add_argument("source", choices=sorted(SOURCES), help="Reference data source")
    parser.add_argument("--file", type=Path, required=True, help="Path to source file")
    parser.add_argument("--version", required=True, help="Dataset version label")
    parser.add_argument(
        "--database-url",
        default=None,
        help="Optional SQLAlchemy database URL (defaults to settings.DATABASE_URL)",
    )
    args = parser.parse_args()

    summary = run_ingest(
        source=args.source,
        file_path=args.file,
        version=args.version,
        database_url=args.database_url,
    )
    print(summary.format_summary())


if __name__ == "__main__":
    main()
