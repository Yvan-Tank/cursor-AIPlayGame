from __future__ import annotations

from core.types import PerceptionResult, Scene


class StateFusion:
    """Merge vision, OCR, and memory signals into a unified game state."""

    def fuse(self, vision: PerceptionResult, ocr_text: list[str], memory: dict) -> PerceptionResult:
        fused: dict = {
            "scene": vision.scene.value,
            "confidence": vision.confidence,
            "labels": vision.raw_labels,
            "ocr": ocr_text,
            "memory": memory,
        }

        hp = memory.get("hp")
        hp_max = memory.get("hp_max")
        if hp is not None and hp_max:
            fused["hp_ratio"] = hp / hp_max
        elif "HP_LOW" in ocr_text:
            fused["hp_ratio"] = 0.25
        elif "HP_HIGH" in ocr_text:
            fused["hp_ratio"] = 0.9

        stamina = memory.get("stamina")
        if stamina is not None:
            fused["stamina"] = stamina
        else:
            for text in ocr_text:
                if text.isdigit():
                    fused.setdefault("stamina", int(text))
                    break

        scene = vision.scene
        if scene == Scene.UNKNOWN and memory.get("in_battle"):
            scene = Scene.BATTLE
            fused["scene"] = scene.value

        return PerceptionResult(
            scene=scene,
            confidence=vision.confidence,
            raw_labels=vision.raw_labels,
            ocr_text=ocr_text,
            memory_data=memory,
            fused=fused,
        )
