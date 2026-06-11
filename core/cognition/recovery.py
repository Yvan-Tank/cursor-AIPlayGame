from __future__ import annotations

from dataclasses import dataclass, field

from core.types import ActionType, GameAction, PerceptionResult, Scene


@dataclass
class RecoveryState:
    failure_count: int = 0
    last_scene: str = ""
    stuck_ticks: int = 0
    history: list[str] = field(default_factory=list)


class FailureRecovery:
    """Detect stuck states and produce recovery actions."""

    def __init__(self, max_failures: int = 3) -> None:
        self._max_failures = max_failures
        self._state = RecoveryState()

    @property
    def failure_count(self) -> int:
        return self._state.failure_count

    @property
    def should_trip(self) -> bool:
        return self._state.failure_count >= self._max_failures

    def record_success(self, scene: str) -> None:
        if scene == self._state.last_scene:
            self._state.stuck_ticks += 1
        else:
            self._state.stuck_ticks = 0
        self._state.last_scene = scene
        self._state.failure_count = max(0, self._state.failure_count - 1)

    def record_failure(self, reason: str) -> None:
        self._state.failure_count += 1
        self._state.history.append(reason)

    def get_recovery_actions(self, perception: PerceptionResult) -> list[GameAction]:
        if self._state.stuck_ticks >= 5:
            return [
                GameAction(type=ActionType.KEY_PRESS, key="esc", label="recovery_esc"),
                GameAction(type=ActionType.WAIT, duration_ms=1500, label="recovery_wait"),
            ]
        if perception.scene == Scene.UNKNOWN:
            return [
                GameAction(type=ActionType.CLICK, x=0.5, y=0.5, label="recovery_center_click"),
                GameAction(type=ActionType.WAIT, duration_ms=1000, label="recovery_wait"),
            ]
        if perception.scene == Scene.LOADING:
            return [GameAction(type=ActionType.WAIT, duration_ms=3000, label="recovery_loading")]
        return []

    def recent_failures(self) -> list[str]:
        return list(self._state.history[-10:])

    def reset(self) -> None:
        self._state = RecoveryState()
