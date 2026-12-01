"""Global pytest fixtures ensuring tests never write uploads to the repo tree."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
from unittest.mock import patch

import pytest

from app.config import settings


@pytest.fixture(autouse=True)
def _isolated_upload_dir(tmp_path: Path) -> Generator[None, None, None]:
    """Ensure every test uses a temporary UPLOAD_DIR instead of backend/uploads/."""
    with patch.object(settings, "UPLOAD_DIR", str(tmp_path / "uploads")):
        yield
