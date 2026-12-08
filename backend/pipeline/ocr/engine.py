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


def _det_limit_side_len() -> int:
    """Detector input size; OCR_DET_LIMIT_SIDE_LEN lowers it on small hosts."""
    raw = os.environ.get("OCR_DET_LIMIT_SIDE_LEN", "").strip()
    if raw.isdigit() and 256 <= int(raw) <= 1280:
        return int(raw)
    return 960


def _get_ocr() -> RapidOCR:
    global _ocr_instance
    if _ocr_instance is None:
        with _OCR_INIT_LOCK:
            if _ocr_instance is None:
                _ocr_instance = RapidOCR(
                    intra_op_num_threads=1,
                    inter_op_num_threads=1,
                    rec_batch_num=1,
                    det_limit_side_len=_det_limit_side_len(),
                )
    return _ocr_instance


def _reset_ocr() -> None:
    global _ocr_instance
    with _OCR_INIT_LOCK:
        _ocr_instance = None


def _tile_pixels() -> int:
    """Max pixels per OCR strip; OCR_TILE_PIXELS caps detector memory on small hosts (0 = off)."""
    raw = os.environ.get("OCR_TILE_PIXELS", "").strip()
    if raw.isdigit() and int(raw) >= 400_000:
        return int(raw)
    return 0


_TILE_OVERLAP_PX = 100


def _ocr_single(arr: np.ndarray) -> Any:
    try:
        raw, _ = _get_ocr()(arr)
        return raw
    except (MemoryError, RuntimeError, OSError, ValueError):
        _reset_ocr()
        gc.collect()
        raw, _ = _get_ocr()(arr)
        return raw


def _call_ocr_with_retry(arr: np.ndarray) -> Any:
    """Run OCR, in overlapping horizontal strips when OCR_TILE_PIXELS is set.

    Strips keep the full resolution (so accuracy is unchanged) but bound the detector's
    peak memory. A box belongs to the strip that contains its vertical centre, so boxes
    near a strip edge are never duplicated or cut.
    """
    height, width = arr.shape[:2]
    tile_px = _tile_pixels()
    if not tile_px or height * width <= tile_px:
        return _ocr_single(arr)

    n_strips = -(-(height * width) // tile_px)
    step = height / n_strips
    merged: list[Any] = []
    for i in range(n_strips):
        own_top = i * step
        own_bottom = height if i == n_strips - 1 else (i + 1) * step
        top = max(0, int(own_top - _TILE_OVERLAP_PX))
        bottom = min(height, int(own_bottom + _TILE_OVERLAP_PX))
        strip = np.ascontiguousarray(arr[top:bottom])
        raw = _ocr_single(strip)
        del strip
        for entry in raw or []:
            ys = [float(pt[1]) + top for pt in entry[0]]
            centre = (min(ys) + max(ys)) / 2.0
            if own_top <= centre < own_bottom or (i == n_strips - 1 and centre >= own_top):
                shifted = [[float(pt[0]), float(pt[1]) + top] for pt in entry[0]]
                merged.append([shifted, entry[1], entry[2]])
        gc.collect()
    return merged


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


def group_boxes_into_rows(
    boxes: list[OcrBox], page: int = 1, tol_factor: float = 0.55
) -> list[OcrRow]:
    """Group OCR boxes into horizontal rows sorted top-to-bottom, left-to-right."""
    if not boxes:
        return []

    med_h = float(median(b.height for b in boxes))
    tol = max(6.0, med_h * tol_factor)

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


def _max_image_long_side() -> int:
    """Longest image side sent to OCR; OCR_MAX_IMAGE_SIDE lowers it on small hosts."""
    raw = os.environ.get("OCR_MAX_IMAGE_SIDE", "").strip()
    if raw.isdigit() and int(raw) >= 800:
        return int(raw)
    return MAX_IMAGE_LONG_SIDE


def _max_image_pixels() -> int:
    """Pixel budget for the OCR input; OCR_MAX_PIXELS bounds peak memory on small hosts."""
    raw = os.environ.get("OCR_MAX_PIXELS", "").strip()
    if raw.isdigit() and int(raw) >= 500_000:
        return int(raw)
    return 0


def _cap_longest_side(img: Image.Image, max_side: int | None = None) -> Image.Image:
    if max_side is None:
        max_side = _max_image_long_side()
    w, h = img.size
    if max(w, h) > max_side:
        capped = img.copy()
        capped.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        img = capped
        w, h = img.size
    max_pixels = _max_image_pixels()
    if max_pixels and w * h > max_pixels:
        scale = (max_pixels / float(w * h)) ** 0.5
        img = img.resize(
            (max(1, int(w * scale)), max(1, int(h * scale))), Image.Resampling.LANCZOS
        )
    return img


def upscale_image(img: Image.Image) -> Image.Image:
    """Upscale image 2x (Lanczos) if shorter side < 1500px, capped at 2000px longest side."""
    w, h = img.size
    if os.environ.get("OCR_UPSCALE", "true").strip().lower() in {"0", "false", "no"}:
        return _cap_longest_side(img)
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
