"""RapidOCR wrapper with deskewing and vertical row grouping."""

import gc
import math
import os
import threading

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

from dataclasses import dataclass
from pathlib import Path
from statistics import median
from typing import Any, Literal

import numpy as np
import pypdfium2 as pdfium
from PIL import Image, ImageOps
from rapidocr_onnxruntime import RapidOCR


@dataclass(frozen=True)
class OcrBox:
    """Single detected text box from OCR."""

    text: str
    bbox: list[list[float]]
    confidence: float
    x_min: float
    x_max: float
    y_center: float
    height: float


@dataclass(frozen=True)
class OcrRow:
    """Horizontal row of OCR boxes grouped by vertical position."""

    page: int
    y_center: float
    boxes: list[OcrBox]
    text: str
    confidence: float


_OCR_INIT_LOCK = threading.Lock()
_ocr_instance: RapidOCR | None = None


def _get_ocr() -> RapidOCR:
    global _ocr_instance
    if _ocr_instance is None:
        with _OCR_INIT_LOCK:
            if _ocr_instance is None:
                _ocr_instance = RapidOCR(
                    intra_op_num_threads=1,
                    inter_op_num_threads=1,
                    rec_batch_num=1,
                    det_limit_side_len=960,
                )
    return _ocr_instance


def _reset_ocr() -> None:
    global _ocr_instance
    with _OCR_INIT_LOCK:
        _ocr_instance = None


def _call_ocr_with_retry(arr: np.ndarray) -> Any:
    try:
        raw, _ = _get_ocr()(arr)
        return raw
    except (MemoryError, RuntimeError, OSError, ValueError):
        _reset_ocr()
        gc.collect()
        raw, _ = _get_ocr()(arr)
        return raw


def warmup_ocr() -> None:
    """Initialise and warm up the RapidOCR engine once at startup."""
    dummy = np.full((64, 64, 3), 255, dtype=np.uint8)
    _call_ocr_with_retry(dummy)


def _to_ocr_boxes(raw_result: list[Any] | None) -> list[OcrBox]:
    if not raw_result:
        return []
    boxes: list[OcrBox] = []
    for entry in raw_result:
        bbox, text, conf = entry[0], str(entry[1]), float(entry[2])
        xs = [float(pt[0]) for pt in bbox]
        ys = [float(pt[1]) for pt in bbox]
        boxes.append(
            OcrBox(
                text=text,
                bbox=[[float(pt[0]), float(pt[1])] for pt in bbox],
                confidence=conf,
                x_min=min(xs),
                x_max=max(xs),
                y_center=(min(ys) + max(ys)) / 2.0,
                height=max(1.0, max(ys) - min(ys)),
            )
        )
    return boxes


def estimate_skew_angle(boxes: list[OcrBox]) -> float:
    """Estimate median text skew angle in degrees from wide OCR boxes."""
    angles: list[float] = []
    for box in boxes:
        if len(box.bbox) < 2:
            continue
        dx = box.bbox[1][0] - box.bbox[0][0]
        dy = box.bbox[1][1] - box.bbox[0][1]
        if dx > 20.0:
            angles.append(math.degrees(math.atan2(dy, dx)))
    if not angles:
        return 0.0
    return float(median(angles))


def deskew_image(image: Image.Image, boxes: list[OcrBox]) -> tuple[Image.Image, bool]:
    """Rotate image to correct detected text skew when angle is between 0.3 and 15 deg."""
    angle = estimate_skew_angle(boxes)
    if 0.3 < abs(angle) <= 15.0:
        rotated = image.rotate(angle, fillcolor="white", expand=True)
        return rotated, True
    return image, False


def group_boxes_into_rows(boxes: list[OcrBox], page: int = 1) -> list[OcrRow]:
    """Group OCR boxes into horizontal rows sorted top-to-bottom, left-to-right."""
    if not boxes:
        return []

    med_h = float(median(b.height for b in boxes))
    tol = max(6.0, med_h * 0.55)

    sorted_boxes = sorted(boxes, key=lambda b: b.y_center)
    groups: list[list[OcrBox]] = []

    for box in sorted_boxes:
        if not groups:
            groups.append([box])
            continue
        current_y = sum(b.y_center for b in groups[-1]) / len(groups[-1])
        if abs(box.y_center - current_y) <= tol:
            groups[-1].append(box)
        else:
            groups.append([box])

    rows: list[OcrRow] = []
    for grp in groups:
        grp.sort(key=lambda b: b.x_min)
        row_y = sum(b.y_center for b in grp) / len(grp)
        row_text = " ".join(b.text.strip() for b in grp if b.text.strip())
        row_conf = min(b.confidence for b in grp)
        rows.append(
            OcrRow(
                page=page,
                y_center=row_y,
                boxes=grp,
                text=row_text,
                confidence=row_conf,
            )
        )
    return rows


PreprocessMode = Literal["off", "upscale", "autocontrast", "adaptive"]


MAX_IMAGE_LONG_SIDE = 2400


def _cap_longest_side(img: Image.Image, max_side: int = MAX_IMAGE_LONG_SIDE) -> Image.Image:
    w, h = img.size
    if max(w, h) > max_side:
        capped = img.copy()
        capped.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        return capped
    return img


def upscale_image(img: Image.Image) -> Image.Image:
    """Upscale image 2x (Lanczos) if shorter side < 1500px, capped at 2000px longest side."""
    w, h = img.size
    if min(w, h) < 1500:
        img = img.resize((w * 2, h * 2), Image.Resampling.LANCZOS)
    return _cap_longest_side(img)


def preprocess_image(img: Image.Image, autocontrast: bool = True) -> Image.Image:
    """Upscale 2x (Lanczos) if shorter side < 1500px (capped at 2000px), grayscale, autocontrast."""
    out = upscale_image(img)
    gray = out.convert("L")
    if autocontrast:
        return ImageOps.autocontrast(gray, cutoff=1)
    return gray


def _run_ocr_on_prepared(prepared: Image.Image, page: int = 1) -> list[OcrRow]:
    rgb = prepared.convert("RGB")
    arr = np.array(rgb)
    raw = _call_ocr_with_retry(arr)
    del arr
    boxes = _to_ocr_boxes(raw)
    deskewed, changed = deskew_image(rgb, boxes)
    rgb.close()
    if changed:
        arr2 = np.array(deskewed)
        raw2 = _call_ocr_with_retry(arr2)
        del arr2
        boxes2 = _to_ocr_boxes(raw2)
        if boxes2:
            boxes = boxes2
        deskewed.close()
    gc.collect()
    return group_boxes_into_rows(boxes, page=page)


def _mean_confidence(rows: list[OcrRow]) -> float:
    if not rows:
        return 0.0
    return sum(r.confidence for r in rows) / len(rows)


def _ocr_pil_image(
    image: Image.Image,
    page: int = 1,
    preprocess: bool = True,
    preprocess_mode: PreprocessMode | None = None,
) -> list[OcrRow]:
    mode: PreprocessMode = (
        preprocess_mode
        if preprocess_mode is not None
        else ("autocontrast" if preprocess else "off")
    )
    if mode == "off":
        return _run_ocr_on_prepared(image, page=page)
    if mode == "upscale":
        return _run_ocr_on_prepared(upscale_image(image), page=page)
    if mode == "autocontrast":
        return _run_ocr_on_prepared(preprocess_image(image, autocontrast=True), page=page)

    # adaptive: run upscale-only first; if mean row confidence < 0.85, try autocontrast too
    rows_up = _run_ocr_on_prepared(upscale_image(image), page=page)
    if _mean_confidence(rows_up) >= 0.85:
        return rows_up
    rows_ac = _run_ocr_on_prepared(preprocess_image(image, autocontrast=True), page=page)
    return rows_ac if _mean_confidence(rows_ac) > _mean_confidence(rows_up) else rows_up


def run_ocr(
    file_path: Path,
    preprocess: bool = True,
    preprocess_mode: PreprocessMode | None = None,
) -> list[OcrRow]:
    """Run RapidOCR on an image (PNG/JPG) or PDF and return grouped OcrRows."""
    if file_path.suffix.lower() == ".pdf":
        all_rows: list[OcrRow] = []
        pdf = pdfium.PdfDocument(str(file_path))
        try:
            for idx in range(len(pdf)):
                page = pdf[idx]
                pil_img = page.render(scale=200 / 72).to_pil()
                all_rows.extend(
                    _ocr_pil_image(
                        pil_img,
                        page=idx + 1,
                        preprocess=preprocess,
                        preprocess_mode=preprocess_mode,
                    )
                )
        finally:
            pdf.close()
        return all_rows

    with Image.open(file_path) as img:
        return _ocr_pil_image(
            img,
            page=1,
            preprocess=preprocess,
            preprocess_mode=preprocess_mode,
        )
