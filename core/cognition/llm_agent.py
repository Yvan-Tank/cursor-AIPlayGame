from __future__ import annotations

import json
import os
from typing import Any

from core.types import ActionType, GameAction, PerceptionResult


class LlmAgent:
    """Optional LLM/VLM fallback for complex UI decisions."""

    def __init__(
        self,
        enabled: bool = False,
        model: str = "gpt-4o-mini",
        api_key_env: str = "OPENAI_API_KEY",
    ) -> None:
        self._enabled = enabled
        self._model = model
        self._api_key_env = api_key_env
        self._client = None

    def _get_client(self):
        if self._client is not None:
            return self._client
        api_key = os.getenv(self._api_key_env, "")
        if not api_key:
            return None
        try:
            from openai import OpenAI

            self._client = OpenAI(api_key=api_key)
            return self._client
        except Exception:
            return None

    def decide(
        self,
        state: PerceptionResult,
        goal: str,
        recent_failures: list[str],
    ) -> list[GameAction]:
        if not self._enabled:
            return []

        client = self._get_client()
        if client is None:
            return self._heuristic_fallback(state, goal)

        prompt = self._build_prompt(state, goal, recent_failures)
        try:
            response = client.chat.completions.create(
                model=self._model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a game automation agent. Return JSON only: "
                            '{"actions":[{"type":"click|key_press|wait","x":0.5,"y":0.5,'
                            '"key":"space","duration_ms":500,"label":"reason"}]}'
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            data = json.loads(content)
            return self._parse_actions(data.get("actions", []))
        except Exception:
            return self._heuristic_fallback(state, goal)

    def _build_prompt(
        self, state: PerceptionResult, goal: str, recent_failures: list[str]
    ) -> str:
        return json.dumps(
            {
                "goal": goal,
                "scene": state.scene.value,
                "fused_state": state.fused,
                "ocr": state.ocr_text,
                "recent_failures": recent_failures[-5:],
            },
            ensure_ascii=False,
        )

    def _parse_actions(self, actions: list[dict[str, Any]]) -> list[GameAction]:
        result: list[GameAction] = []
        for item in actions:
            try:
                result.append(
                    GameAction(
                        type=ActionType(item.get("type", "wait")),
                        x=item.get("x"),
                        y=item.get("y"),
                        key=item.get("key"),
                        duration_ms=int(item.get("duration_ms", 0)),
                        label=item.get("label", "llm_action"),
                    )
                )
            except Exception:
                continue
        return result

    def _heuristic_fallback(self, state: PerceptionResult, goal: str) -> list[GameAction]:
        if state.confidence < 0.3:
            return [
                GameAction(type=ActionType.WAIT, duration_ms=2000, label="llm_wait_reobserve")
            ]
        return [
            GameAction(
                type=ActionType.CLICK,
                x=0.5,
                y=0.5,
                label=f"llm_fallback_{goal[:20]}",
            )
        ]
