"""FastAPI application entry point."""

from fastapi import FastAPI

from app.routers.bills import router as bills_router

app = FastAPI(title="BillGuard API", version="0.1.0")
app.include_router(bills_router)


@app.get("/health")
def health() -> dict[str, str]:
    """Return service liveness status."""
    return {"status": "ok"}
