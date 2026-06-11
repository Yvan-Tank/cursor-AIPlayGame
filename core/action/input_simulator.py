from __future__ import annotations

import random
import time

import pydirectinput

from core.types import ActionType, GameAction, WindowInfo

pydirectinput.PAUSE = 0.02


class InputSimulator:
    def __init__(
        self,
        window: WindowInfo | None = None,
        dry_run: bool = False,
        humanize: bool = True,
    ) -> None:
        self._window = window
        self._dry_run = dry_run
        self._humanize = humanize

    def set_window(self, window: WindowInfo | None) -> None:
        self._window = window

    def set_dry_run(self, enabled: bool) -> None:
        self._dry_run = enabled

    def execute(self, action: GameAction) -> bool:
        if self._dry_run:
            time.sleep(min(action.duration_ms / 1000.0, 0.05))
            return True

        if action.type == ActionType.WAIT:
            delay = action.duration_ms / 1000.0
            if self._humanize:
                delay += random.uniform(0, 0.15)
            time.sleep(delay)
            return True

        if action.type == ActionType.CLICK:
            x, y = self._resolve_coords(action.x, action.y)
            if self._humanize:
                x += random.randint(-3, 3)
                y += random.randint(-3, 3)
            pydirectinput.click(x, y)
            return True

        if action.type == ActionType.MOVE_MOUSE:
            x, y = self._resolve_coords(action.x, action.y)
            pydirectinput.moveTo(x, y)
            return True

        if action.type == ActionType.KEY_PRESS and action.key:
            pydirectinput.press(action.key)
            return True

        if action.type == ActionType.KEY_HOLD and action.key:
            pydirectinput.keyDown(action.key)
            time.sleep(action.duration_ms / 1000.0)
            pydirectinput.keyUp(action.key)
            return True

        return False

    def _resolve_coords(self, x: int | float | None, y: int | float | None) -> tuple[int, int]:
        if self._window is None:
            return int(x or 0), int(y or 0)

        rel_x = float(x if x is not None else 0.5)
        rel_y = float(y if y is not None else 0.5)
        if 0 <= rel_x <= 1 and 0 <= rel_y <= 1:
            abs_x = self._window.left + int(rel_x * self._window.width)
            abs_y = self._window.top + int(rel_y * self._window.height)
            return abs_x, abs_y
        return int(rel_x), int(rel_y)
