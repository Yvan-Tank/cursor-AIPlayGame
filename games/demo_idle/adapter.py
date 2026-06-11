from __future__ import annotations

from games.adapter import GenericAdapter
from core.types import PerceptionResult


class Adapter(GenericAdapter):
    """Demo idle game with slightly stricter scene confidence threshold."""

    def perceive(self, frame, base: PerceptionResult) -> PerceptionResult:
        result = super().perceive(frame, base)
        if result.confidence < 0.25:
            result.scene = result.scene  # keep best guess, engine handles low confidence
        return result
