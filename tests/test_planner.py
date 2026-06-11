from core.cognition.planner import TaskPlanner


def test_daily_routine_plan():
    planner = TaskPlanner()
    plan = planner.plan("刷日常")
    assert len(plan.steps) >= 3
    assert plan.steps[0].description == "进入副本"


def test_should_advance_on_scene_match():
    planner = TaskPlanner()
    plan = planner.plan("刷日常")
    assert planner.should_advance(plan, "main_menu") is True
    assert planner.should_advance(plan, "unknown") is False
