from core.cognition.recovery import FailureRecovery
from core.types import PerceptionResult, Scene


def test_trip_after_max_failures():
    recovery = FailureRecovery(max_failures=3)
    for _ in range(3):
        recovery.record_failure("test")
    assert recovery.should_trip is True


def test_recovery_actions_for_unknown():
    recovery = FailureRecovery()
    state = PerceptionResult(scene=Scene.UNKNOWN, confidence=0.0)
    actions = recovery.get_recovery_actions(state)
    assert len(actions) >= 1
