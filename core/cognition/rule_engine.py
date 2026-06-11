from __future__ import annotations

from core.types import ActionType, GameAction, PerceptionResult, Scene


class RuleEngine:
    """Scene-driven rule engine for predictable game loops."""

    def __init__(self, rules: dict | None = None) -> None:
        self._rules = rules or {}

    def decide(self, state: PerceptionResult) -> list[GameAction]:
        scene_rules = self._rules.get(state.scene.value, [])
        if scene_rules:
            return self._apply_rules(scene_rules, state)

        return self._default_policy(state)

    def _apply_rules(self, rules: list[dict], state: PerceptionResult) -> list[GameAction]:
        actions: list[GameAction] = []
        for rule in rules:
            condition = rule.get("when", {})
            if not self._match_condition(condition, state):
                continue
            for action_def in rule.get("actions", []):
                actions.append(self._parse_action(action_def))
        return actions

    def _match_condition(self, condition: dict, state: PerceptionResult) -> bool:
        if not condition:
            return True
        fused = state.fused
        for key, expected in condition.items():
            actual = fused.get(key)
            if isinstance(expected, dict):
                op = expected.get("op", "eq")
                value = expected.get("value")
                if op == "gte" and not (actual is not None and actual >= value):
                    return False
                if op == "lte" and not (actual is not None and actual <= value):
                    return False
                if op == "eq" and actual != value:
                    return False
            elif actual != expected:
                return False
        return True

    def _parse_action(self, action_def: dict) -> GameAction:
        action_type = ActionType(action_def.get("type", "click"))
        return GameAction(
            type=action_type,
            x=action_def.get("x"),
            y=action_def.get("y"),
            key=action_def.get("key"),
            duration_ms=action_def.get("duration_ms", 0),
            label=action_def.get("label", ""),
        )

    def _default_policy(self, state: PerceptionResult) -> list[GameAction]:
        if state.scene == Scene.MAIN_MENU:
            return [
                GameAction(
                    type=ActionType.CLICK,
                    x=0.5,
                    y=0.6,
                    label="start_dungeon",
                ),
                GameAction(type=ActionType.WAIT, duration_ms=1500, label="wait_load"),
            ]
        if state.scene == Scene.BATTLE:
            return [
                GameAction(type=ActionType.KEY_PRESS, key="space", label="attack"),
                GameAction(type=ActionType.WAIT, duration_ms=800, label="attack_cooldown"),
            ]
        if state.scene == Scene.SETTLEMENT:
            return [
                GameAction(
                    type=ActionType.CLICK,
                    x=0.5,
                    y=0.75,
                    label="claim_reward",
                ),
                GameAction(type=ActionType.WAIT, duration_ms=1000, label="wait_return"),
            ]
        return [GameAction(type=ActionType.WAIT, duration_ms=1000, label="idle_wait")]
