# Load reference datasets from backend/data/raw (mounted read-only at /data/raw) into PostgreSQL
param(
    [string]$ComposeFile = "deploy/docker-compose.yml",
    [string]$EnvFile = ".env.example",
    [string]$MedicinesFile = "/data/raw/updated_indian_medicine_data.csv",
    [string]$MedicinesVersion = "imd-2026-12",
    [string]$CeilingFile = "data/reference/nppa_ceiling_2026-04.csv",
    [string]$CeilingVersion = "nppa-wpi-2026-04",
    [string]$GenericsFile = "data/reference/janaushadhi_2026-12.csv",
    [string]$GenericsVersion = "pmbjp-2026-12-01"
)

$ErrorActionPreference = "Stop"

Write-Host "Loading Indian Medicine Dataset ($MedicinesFile)..."
docker compose --env-file $EnvFile -f $ComposeFile exec -T api `
    python -m data.ingest medicines --file $MedicinesFile --version $MedicinesVersion

Write-Host "Loading NPPA Ceiling Prices ($CeilingFile)..."
docker compose --env-file $EnvFile -f $ComposeFile exec -T api `
    python -m data.ingest ceiling --file $CeilingFile --version $CeilingVersion

Write-Host "Loading Jan Aushadhi Generics ($GenericsFile)..."
docker compose --env-file $EnvFile -f $ComposeFile exec -T api `
    python -m data.ingest generics --file $GenericsFile --version $GenericsVersion

Write-Host "Reference data ingestion complete."
