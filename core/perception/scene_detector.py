from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from core.types import PerceptionResult, Scene


class SceneDetector:
    """Detect game scene via color heuristics and optional template matching."""

    def __init__(self, profile: dict) -> None:
        self._profile = profile
        self._templates: dict[str, np.ndarray] = {}
        self._load_templates()

    def _load_templates(self) -> None:
        templates_cfg = self._profile.get("perception", {}).get("templates", {})
        game_dir = self._profile.get("_game_dir", "")
        for scene_name, rel_path in templates_cfg.items():
            path = Path(game_dir) / rel_path
            if path.exists():
                img = cv2.imread(str(path))
                if img is not None:
                    self._templates[scene_name] = img

    def detect(self, frame: np.ndarray) -> PerceptionResult:
        scores: dict[str, float] = {}

        if self._templates:
            for scene_name, template in self._templates.items():
                score = self._template_score(frame, template)
                scores[scene_name] = score
        else:
            scores = self._heuristic_scores(frame)

        if not scores:
            return PerceptionResult(scene=Scene.UNKNOWN, confidence=0.0)

        best_scene, best_score = max(scores.items(), key=lambda item: item[1])
        try:
            scene = Scene(best_scene)
        except ValueError:
            scene = Scene.UNKNOWN

        return PerceptionResult(
            scene=scene,
            confidence=best_score,
            raw_labels=scores,
        )

    def _template_score(self, frame: np.ndarray, template: np.ndarray) -> float:
        if frame.shape[0] < template.shape[0] or frame.shape[1] < template.shape[1]:
            return 0.0
        result = cv2.matchTemplate(frame, template, cv2.TM_CCOEFF_NORMED)
        return float(result.max())

    def _heuristic_scores(self, frame: np.ndarray) -> dict[str, float]:
        """Fallback heuristics based on average color in ROIs."""
        h, w = frame.shape[:2]
        rois = self._profile.get("perception", {}).get("scene_rois", {})
        if not rois:
            rois = {
                "main_menu": [0.4, 0.0, 0.6, 0.15],
                "battle": [0.0, 0.7, 0.3, 1.0],
                "settlement": [0.3, 0.3, 0.7, 0.7],
            }

        scores: dict[str, float] = {}
        for scene_name, roi in rois.items():
            x1 = int(roi[0] * w)
            y1 = int(roi[1] * h)
            x2 = int(roi[2] * w)
            y2 = int(roi[3] * h)
            patch = frame[y1:y2, x1:x2]
            if patch.size == 0:
                scores[scene_name] = 0.0
                continue
            mean = patch.mean(axis=(0, 1))
            brightness = float(mean.mean())
            redness = float(mean[2] - mean[0]) if len(mean) >= 3 else 0.0

            if scene_name == "main_menu":
                scores[scene_name] = min(1.0, brightness / 180.0)
            elif scene_name == "battle":
                scores[scene_name] = min(1.0, max(0.0, redness / 40.0 + 0.2))
            elif scene_name == "settlement":
                scores[scene_name] = min(1.0, abs(brightness - 140) / 80.0)
            else:
                scores[scene_name] = 0.3

        return scores
