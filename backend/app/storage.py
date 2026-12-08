"""Upload file store with magic-byte validation, size limits, and UUID filenames."""

import hashlib
import io
import uuid
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, UnidentifiedImageError

from app.config import settings

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_PDF_PAGES = 5
# Largest picture OCR will be asked to read (a 200-dpi A3 page is about 11 million pixels).
MAX_IMAGE_PIXELS = 40_000_000
PDF_RENDER_DPI = 200

# Pillow refuses to decode anything larger, as a second guard behind the upload check.
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS


class UploadTooLargeError(ValueError):
    """Raised when an uploaded file exceeds MAX_UPLOAD_BYTES."""


class UnsupportedFileTypeError(ValueError):
    """Raised when an uploaded file's magic bytes are not JPEG, PNG, or PDF."""


class UnreadableUploadError(ValueError):
    """Raised when a file cannot be opened, has too many pages, or is too large to read."""


def detect_extension_from_magic(data: bytes) -> str:
    """Validate file type from magic bytes and return canonical extension."""
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"%PDF-"):
        return ".pdf"
    raise UnsupportedFileTypeError("Only JPEG, PNG, and PDF files are supported.")


def check_upload_content(data: bytes, ext: str) -> None:
    """Reject files that would exhaust memory during OCR: too many pages or too many pixels.

    Only headers are read here; nothing is decoded or rendered.
    """
    if ext == ".pdf":
        try:
            pdf = pdfium.PdfDocument(data)
        except pdfium.PdfiumError as exc:
            raise UnreadableUploadError("The PDF could not be opened.") from exc
        try:
            if len(pdf) == 0:
                raise UnreadableUploadError("The PDF has no pages.")
            if len(pdf) > MAX_PDF_PAGES:
                raise UnreadableUploadError(
                    f"The PDF has {len(pdf)} pages; at most {MAX_PDF_PAGES} are accepted."
                )
            scale = PDF_RENDER_DPI / 72
            for idx in range(len(pdf)):
                width, height = pdf[idx].get_size()
                if width * scale * height * scale > MAX_IMAGE_PIXELS:
                    raise UnreadableUploadError(f"PDF page {idx + 1} is too large to read.")
        finally:
            pdf.close()
        return

    try:
        with Image.open(io.BytesIO(data)) as img:
            width, height = img.size
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise UnreadableUploadError("The image could not be opened.") from exc
    if width * height > MAX_IMAGE_PIXELS:
        raise UnreadableUploadError("The image is too large to read.")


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
    check_upload_content(data, detected_ext)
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
