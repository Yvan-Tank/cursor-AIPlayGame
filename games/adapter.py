from __future__ import annotations

import importlib.util
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import yaml

from core.cognition.rule_engine import RuleEngine
from core.perception.scene_detector import SceneDetector
from core.types import GameAction, PerceptionResult


GAMES_DIR = Path(__file__).parent


class GameAdapter(ABC):
    """Plugin interface for per-game customization."""

    def __init__(self, profile: dict[str, Any]) -> None:
        self.profile = profile
        self.game_id = profile.get("id", "unknown")
        self.scene_detector = SceneDetector(profile)
        self.rule_engine = RuleEngine(profile.get("rules", {}))

    @abstractmethod
    def perceive(self, frame, base: PerceptionResult) -> PerceptionResult:
        ...

    def decide(self, state: PerceptionResult, goal: str = "") -> list[GameAction]:
        return self.rule_engine.decide(state)

    def on_start(self) -> None:
        pass

    def on_stop(self) -> None:
        pass


class GenericAdapter(GameAdapter):
    def perceive(self, frame, base: PerceptionResult) -> PerceptionResult:
        detected = self.scene_detector.detect(frame)
        base.scene = detected.scene
        base.confidence = detected.confidence
        base.raw_labels = detected.raw_labels
        return base


def load_profile(game_id: str) -> dict[str, Any]:
    game_dir = GAMES_DIR / game_id
    profile_path = game_dir / "profile.yaml"
    if not profile_path.exists():
        raise FileNotFoundError(f"Game profile not found: {game_id}")
    with profile_path.open(encoding="utf-8") as f:
        profile = yaml.safe_load(f) or {}
    profile["id"] = game_id
    profile["_game_dir"] = str(game_dir)
    return profile


def load_adapter(game_id: str) -> GameAdapter:
    profile = load_profile(game_id)
    game_dir = GAMES_DIR / game_id
    adapter_path = game_dir / "adapter.py"
    if adapter_path.exists():
        spec = importlib.util.spec_from_file_location(f"games.{game_id}.adapter", adapter_path)
        if spec and spec.loader:
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            adapter_cls = getattr(module, "Adapter", GenericAdapter)
            return adapter_cls(profile)
    return GenericAdapter(profile)


def list_games() -> list[dict[str, str]]:
    games: list[dict[str, str]] = []
    for path in sorted(GAMES_DIR.iterdir()):
        if not path.is_dir() or path.name.startswith("_"):
            continue
        profile_path = path / "profile.yaml"
        if profile_path.exists():
            with profile_path.open(encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
            games.append(
                {
                    "id": path.name,
                    "name": data.get("name", path.name),
                    "description": data.get("description", ""),
                }
            )
    return games
