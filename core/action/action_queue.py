from __future__ import annotations

from collections import deque

from core.types import GameAction


class ActionQueue:
    def __init__(self) -> None:
        self._queue: deque[GameAction] = deque()

    def enqueue_many(self, actions: list[GameAction]) -> None:
        self._queue.extend(actions)

    def enqueue(self, action: GameAction) -> None:
        self._queue.append(action)

    def pop(self) -> GameAction | None:
        if not self._queue:
            return None
        return self._queue.popleft()

    def clear(self) -> None:
        self._queue.clear()

    def __len__(self) -> int:
        return len(self._queue)
