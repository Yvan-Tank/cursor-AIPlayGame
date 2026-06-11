from core.cognition.rule_engine import RuleEngine
from core.types import PerceptionResult, Scene


def test_default_battle_actions():
    engine = RuleEngine()
    state = PerceptionResult(scene=Scene.BATTLE, confidence=0.8, fused={})
    actions = engine.decide(state)
    assert len(actions) >= 1
    assert actions[0].key == "space"


def test_conditional_hp_rule():
    rules = {
        "battle": [
            {
                "when": {"hp_ratio": {"op": "lte", "value": 0.3}},
                "actions": [{"type": "key_press", "key": "1", "label": "potion"}],
            }
        ]
    }
    engine = RuleEngine(rules)
    state = PerceptionResult(
        scene=Scene.BATTLE,
        confidence=0.9,
        fused={"hp_ratio": 0.2},
    )
    actions = engine.decide(state)
    assert actions[0].key == "1"
