from core.perception.state_fusion import StateFusion
from core.types import PerceptionResult, Scene


def test_fusion_merges_memory_and_ocr():
    fusion = StateFusion()
    vision = PerceptionResult(scene=Scene.BATTLE, confidence=0.7)
    result = fusion.fuse(vision, ["HP_LOW"], {"hp": 100, "hp_max": 400})
    assert result.fused["hp_ratio"] == 0.25
    assert result.fused["scene"] == "battle"


def test_fusion_memory_overrides_unknown_scene():
    fusion = StateFusion()
    vision = PerceptionResult(scene=Scene.UNKNOWN, confidence=0.1)
    result = fusion.fuse(vision, [], {"in_battle": True})
    assert result.scene == Scene.BATTLE
