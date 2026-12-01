"""Upload file store with magic-byte validation, size limits, and UUID filenames."""

import hashlib
import uuid
from pathlib import Path

from app.config import settings

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


class UploadTooLargeError(ValueError):
    """Raised when an uploaded file exceeds MAX_UPLOAD_BYTES."""


class UnsupportedFileTypeError(ValueError):
    """Raised when an uploaded file's magic bytes are not JPEG, PNG, or PDF."""


def detect_extension_from_magic(data: bytes) -> str:
    """Validate file type from magic bytes and return canonical extension."""
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"%PDF-"):
        return ".pdf"
    raise UnsupportedFileTypeError("Only JPEG, PNG, and PDF files are supported.")


def compute_sha256(data: bytes) -> str:
    """Return hex SHA-256 digest of uploaded bytes."""
    return hashlib.sha256(data).hexdigest()


def _resolve_dir(upload_dir: Path | None = None) -> Path:
    base = upload_dir if upload_dir is not None else Path(settings.UPLOAD_DIR)
    base.mkdir(parents=True, exist_ok=True)
    return base


def save_upload(
    data: bytes,
    ext: str | None = None,
    upload_dir: Path | None = None,
) -> str:
    """Validate size & magic bytes, write to UPLOAD_DIR with UUID name, return file_key."""
    if len(data) > MAX_UPLOAD_BYTES:
        raise UploadTooLargeError(f"File size {len(data)} exceeds 10 MB limit.")
    detected_ext = detect_extension_from_magic(data)
    file_key = f"{uuid.uuid4().hex}{detected_ext}"
    dest = _resolve_dir(upload_dir) / file_key
    dest.write_bytes(data)
    return file_key


def get_upload_path(file_key: str, upload_dir: Path | None = None) -> Path:
    """Resolve the filesystem path for a stored file_key."""
    safe_name = Path(file_key).name
    return _resolve_dir(upload_dir) / safe_name


def load_upload(file_key: str, upload_dir: Path | None = None) -> bytes:
    """Read stored upload bytes by file_key."""
    return get_upload_path(file_key, upload_dir).read_bytes()


def delete_upload(file_key: str, upload_dir: Path | None = None) -> bool:
    """Delete a stored upload file if it exists; return True if deleted."""
    path = get_upload_path(file_key, upload_dir)
    if path.exists():
        path.unlink()
        return True
    return False
