from __future__ import annotations

import ctypes


class SafetyGuard:
    """Circuit breaker and user takeover detection."""

    def __init__(self, pause_on_user_mouse: bool = True) -> None:
        self._pause_on_user_mouse = pause_on_user_mouse
        self._last_mouse = self._get_cursor_pos()
        self._tripped = False
        self._trip_reason = ""

    @property
    def tripped(self) -> bool:
        return self._tripped

    @property
    def trip_reason(self) -> str:
        return self._trip_reason

    def trip(self, reason: str) -> None:
        self._tripped = True
        self._trip_reason = reason

    def reset(self) -> None:
        self._tripped = False
        self._trip_reason = ""
        self._last_mouse = self._get_cursor_pos()

    def user_takeover_detected(self) -> bool:
        if not self._pause_on_user_mouse:
            return False
        current = self._get_cursor_pos()
        moved = abs(current[0] - self._last_mouse[0]) > 25 or abs(
            current[1] - self._last_mouse[1]
        ) > 25
        self._last_mouse = current
        return moved

    def _get_cursor_pos(self) -> tuple[int, int]:
        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

        point = POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(point))
        return point.x, point.y
