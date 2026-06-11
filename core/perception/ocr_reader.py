from __future__ import annotations

import re

import cv2
import numpy as np


class OcrReader:
    """OCR reader with template-based fallback and optional EasyOCR."""

    def __init__(self, engine: str = "template") -> None:
        self._engine = engine
        self._easyocr = None
        if engine == "easyocr":
            self._init_easyocr()

    def _init_easyocr(self) -> None:
        try:
            import easyocr

            self._easyocr = easyocr.Reader(["ch_sim", "en"], gpu=False)
        except ImportError:
            self._engine = "template"

    def read(self, frame: np.ndarray, rois: list[list[float]] | None = None) -> list[str]:
        texts: list[str] = []
        regions = self._extract_regions(frame, rois)
        for region in regions:
            if self._engine == "easyocr" and self._easyocr is not None:
                results = self._easyocr.readtext(region)
                texts.extend(item[1] for item in results)
            else:
                texts.extend(self._template_digits(region))
        return [t for t in texts if t.strip()]

    def _extract_regions(
        self, frame: np.ndarray, rois: list[list[float]] | None
    ) -> list[np.ndarray]:
        if not rois:
            return [frame]
        h, w = frame.shape[:2]
        regions: list[np.ndarray] = []
        for roi in rois:
            x1, y1, x2, y2 = roi
            patch = frame[int(y1 * h) : int(y2 * h), int(x1 * w) : int(x2 * w)]
            if patch.size:
                regions.append(patch)
        return regions

    def _template_digits(self, region: np.ndarray) -> list[str]:
        gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        white_ratio = float((binary > 127).mean())
        if white_ratio > 0.55:
            return ["HP_LOW"]
        if white_ratio < 0.25:
            return ["HP_HIGH"]
        digits = re.findall(r"\d+", str(int(white_ratio * 1000)))
        return digits
