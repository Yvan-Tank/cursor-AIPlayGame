from __future__ import annotations

from dataclasses import dataclass

import mss
import numpy as np
from PIL import Image

from core.types import WindowInfo


@dataclass
class CaptureFrame:
    image: np.ndarray
    width: int
    height: int
    offset_x: int = 0
    offset_y: int = 0


class ScreenCapture:
    def __init__(self, window: WindowInfo | None = None) -> None:
        self._window = window
        self._sct = mss.mss()

    def set_window(self, window: WindowInfo | None) -> None:
        self._window = window

    def capture(self) -> CaptureFrame | None:
        if self._window is None:
            monitor = self._sct.monitors[1]
            shot = self._sct.grab(monitor)
            image = np.array(shot)[:, :, :3]
            return CaptureFrame(image=image, width=shot.width, height=shot.height)

        left = max(0, self._window.left)
        top = max(0, self._window.top)
        width = max(1, self._window.width)
        height = max(1, self._window.height)
        region = {"left": left, "top": top, "width": width, "height": height}
        shot = self._sct.grab(region)
        image = np.array(shot)[:, :, :3]
        return CaptureFrame(
            image=image,
            width=width,
            height=height,
            offset_x=left,
            offset_y=top,
        )

    def capture_pil(self) -> Image.Image | None:
        frame = self.capture()
        if frame is None:
            return None
        return Image.fromarray(frame.image)
