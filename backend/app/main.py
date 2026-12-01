"""FastAPI application entry point."""

from fastapi import FastAPI

app = FastAPI(title="BillGuard API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """Return service liveness status."""
    return {"status": "ok"}
