"""Second OCR reader: OCRia-nano (LlamaIndex), run locally through LiteParse.

OCRia-nano is licensed under its own model license (see docs/third-party-notices.md): free for
projects under US$2M revenue/funding that are not a competing document-parsing service, with
attribution to LlamaIndex. It is optional: if `liteparse` or the model files are missing, this
module returns no rows and BillGuard falls back to the first reader alone.

Set BILLGUARD_SECOND_READER=off to disable it.
"""

import dataclasses
import logging
import os
import tempfile
from pathlib import Path
from statistics import median
from typing import Any

import pypdfium2 as pdfium
from PIL import Image

from pipeline.ocr.engine import OcrBox, OcrRow, group_boxes_into_rows

log = logging.getLogger(__name__)

_parser: Any = None
_unavailable = False


def second_reader_enabled() -> bool:
    return os.environ.get("BILLGUARD_SECOND_READER", "on").strip().lower() not in {"0", "off", "false", "no"}


def _get_parser() -> Any | None:
    """Create the LiteParse reader once; None if it is not installed or the models are missing."""
    global _parser, _unavailable
    if _parser is not None or _unavailable:
        return _parser
    try:
        from liteparse import LiteParse, models

        if not any(m.name == "ocria-nano" and m.complete for m in models.list()):
            models.pull("ocria-nano", quiet=True)  # one-time download, sha256-verified
        _parser = LiteParse(ocr_backend="ocria-nano", output_format="json")
    except Exception as exc:  # noqa: BLE001 - optional dependency must never break the pipeline
        log.warning("Second OCR reader unavailable (%s); using the first reader only.", exc)
        _unavailable = True
    return _parser


def _pooled_slope(rows: list[OcrRow]) -> float:
    """Median text-line slope (dy/dx) over rows with several boxes; 0 if there is no evidence."""
    slopes: list[float] = []
    for row in rows:
        if len(row.boxes) < 4:
            continue
        xs = [(b.x_min + b.x_max) / 2.0 for b in row.boxes]
        ys = [b.y_center for b in row.boxes]
        mean_x, mean_y = sum(xs) / len(xs), sum(ys) / len(ys)
        var_x = sum((x - mean_x) ** 2 for x in xs)
        if var_x > 0:
            slopes.append(sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True)) / var_x)
    return float(median(slopes)) if slopes else 0.0


def _group_with_tilt_correction(boxes: list[OcrBox], page_no: int) -> list[OcrRow]:
    """Group boxes into rows; a slightly tilted scan is levelled first so a row stays one row."""
    rough = group_boxes_into_rows(boxes, page=page_no, tol_factor=0.9)
    slope = _pooled_slope(rough)
    if abs(slope) < 0.002:
        return group_boxes_into_rows(boxes, page=page_no)
    levelled = [
        dataclasses.replace(b, y_center=b.y_center - slope * (b.x_min + b.x_max) / 2.0)
        for b in boxes
    ]
    return group_boxes_into_rows(levelled, page=page_no)


def _rows_from_image(parser: Any, image_path: Path, page_no: int) -> list[OcrRow]:
    result = parser.parse(str(image_path))
    if not result.pages:
        return []
    page = result.pages[0]
    with Image.open(image_path) as img:
        scale = img.size[0] / page.width if page.width else 1.0
    boxes: list[OcrBox] = []
    for item in page.text_items:
        if not item.text.strip():
            continue
        x0, x1 = item.x * scale, (item.x + item.width) * scale
        y0, y1 = item.y * scale, (item.y + item.height) * scale
        conf = float(item.confidence) if item.confidence is not None else 0.9
        boxes.append(
            OcrBox(
                text=item.text,
                bbox=[[x0, y0], [x1, y0], [x1, y1], [x0, y1]],
                confidence=conf,
                x_min=x0,
                x_max=x1,
                y_center=(y0 + y1) / 2.0,
                height=y1 - y0,
            )
        )
    return _group_with_tilt_correction(boxes, page_no)


def run_ocria(file_path: Path) -> list[OcrRow]:
    """Read an image or PDF with OCRia-nano; [] when the second reader is off or unavailable."""
    if not second_reader_enabled():
        return []
    parser = _get_parser()
    if parser is None:
        return []
    try:
        if file_path.suffix.lower() != ".pdf":
            return _rows_from_image(parser, file_path, 1)
        rows: list[OcrRow] = []
        pdf = pdfium.PdfDocument(str(file_path))
        try:
            with tempfile.TemporaryDirectory(prefix="billguard_") as tmp:
                for idx in range(len(pdf)):
                    png = Path(tmp) / f"page_{idx + 1}.png"
                    pdf[idx].render(scale=200 / 72).to_pil().save(png)
                    rows.extend(_rows_from_image(parser, png, idx + 1))
                    png.unlink(missing_ok=True)
        finally:
            pdf.close()
        return rows
    except Exception as exc:  # noqa: BLE001 - second reader is best-effort
        log.warning("Second OCR reader failed on a bill (%s); using the first reader only.", exc)
        return []
