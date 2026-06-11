from __future__ import annotations

import json
import time
from collections import deque
from dataclasses import asdict
from pathlib import Path

from core.types import GameAction, PerceptionResult


class SessionRecorder:
    """Record perception-decision-action chain for replay and debugging."""

    def __init__(self, enabled: bool = True, max_frames: int = 500) -> None:
        self._enabled = enabled
        self._frames: deque[dict] = deque(maxlen=max_frames)

    def record_tick(
        self,
        perception: PerceptionResult,
        actions: list[GameAction],
        executed: list[str],
    ) -> None:
        if not self._enabled:
            return
        self._frames.append(
            {
                "ts": time.time(),
                "scene": perception.scene.value,
                "confidence": perception.confidence,
                "fused": perception.fused,
                "planned": [asdict(a) for a in actions],
                "executed": executed,
            }
        )

    def export(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            json.dump(list(self._frames), f, ensure_ascii=False, indent=2)

    def get_recent(self, limit: int = 50) -> list[dict]:
        return list(self._frames)[-limit:]
