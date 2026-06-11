from __future__ import annotations

import re

import win32gui
import win32process

from core.types import WindowInfo


class WindowFinder:
    def list_windows(self) -> list[WindowInfo]:
        windows: list[WindowInfo] = []

        def callback(hwnd: int, _: object) -> bool:
            if not win32gui.IsWindowVisible(hwnd):
                return True
            title = win32gui.GetWindowText(hwnd)
            if not title.strip():
                return True
            rect = win32gui.GetWindowRect(hwnd)
            left, top, right, bottom = rect
            width = right - left
            height = bottom - top
            if width < 100 or height < 100:
                return True
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            windows.append(
                WindowInfo(
                    hwnd=hwnd,
                    title=title,
                    pid=pid,
                    left=left,
                    top=top,
                    width=width,
                    height=height,
                )
            )
            return True

        win32gui.EnumWindows(callback, None)
        return windows

    def find_by_title(self, pattern: str) -> WindowInfo | None:
        regex = re.compile(pattern, re.IGNORECASE)
        for window in self.list_windows():
            if regex.search(window.title):
                return window
        return None

    def get_window(self, hwnd: int) -> WindowInfo | None:
        if not win32gui.IsWindow(hwnd):
            return None
        title = win32gui.GetWindowText(hwnd)
        rect = win32gui.GetWindowRect(hwnd)
        left, top, right, bottom = rect
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        return WindowInfo(
            hwnd=hwnd,
            title=title,
            pid=pid,
            left=left,
            top=top,
            width=right - left,
            height=bottom - top,
        )
