from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Scene(str, Enum):
    UNKNOWN = "unknown"
    MAIN_MENU = "main_menu"
    BATTLE = "battle"
    SETTLEMENT = "settlement"
    LOADING = "loading"
    DIALOG = "dialog"
    SHOP = "shop"


class ActionType(str, Enum):
    CLICK = "click"
    KEY_PRESS = "key_press"
    KEY_HOLD = "key_hold"
    WAIT = "wait"
    MOVE_MOUSE = "move_mouse"


@dataclass
class WindowInfo:
    hwnd: int
    title: str
    pid: int
    left: int
    top: int
    width: int
    height: int


@dataclass
class GameAction:
    type: ActionType
    x: int | None = None
    y: int | None = None
    key: str | None = None
    duration_ms: int = 0
    label: str = ""


@dataclass
class PerceptionResult:
    scene: Scene = Scene.UNKNOWN
    confidence: float = 0.0
    raw_labels: dict[str, float] = field(default_factory=dict)
    ocr_text: list[str] = field(default_factory=list)
    memory_data: dict[str, Any] = field(default_factory=dict)
    fused: dict[str, Any] = field(default_factory=dict)


@dataclass
class EngineStatus:
    running: bool = False
    paused: bool = False
    game_id: str = ""
    scene: str = "unknown"
    task: str = ""
    failures: int = 0
    actions_executed: int = 0
    last_error: str = ""
