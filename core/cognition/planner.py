from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TaskStep:
    id: str
    description: str
    scene: str | None = None
    done: bool = False


@dataclass
class TaskPlan:
    goal: str
    steps: list[TaskStep] = field(default_factory=list)
    current_index: int = 0

    @property
    def current_step(self) -> TaskStep | None:
        if 0 <= self.current_index < len(self.steps):
            return self.steps[self.current_index]
        return None

    def advance(self) -> None:
        if self.current_step:
            self.current_step.done = True
        if self.current_index < len(self.steps):
            self.current_index += 1


class TaskPlanner:
    """Decompose user goals into executable task trees."""

    TEMPLATES: dict[str, list[tuple[str, str, str | None]]] = {
        "daily_routine": [
            ("enter_dungeon", "进入副本", "main_menu"),
            ("auto_battle", "自动战斗", "battle"),
            ("claim_reward", "领取奖励", "settlement"),
            ("repeat", "重复循环", None),
        ],
        "grind_hour": [
            ("enter_dungeon", "进入副本", "main_menu"),
            ("auto_battle", "持续战斗", "battle"),
            ("claim_reward", "领取奖励", "settlement"),
        ],
        "main_quest_ch3": [
            ("open_map", "打开地图", "main_menu"),
            ("navigate_quest", "前往任务点", "main_menu"),
            ("complete_battle", "完成战斗", "battle"),
            ("turn_in", "提交任务", "settlement"),
        ],
    }

    def plan(self, goal: str) -> TaskPlan:
        template_key = self._match_template(goal)
        steps = [
            TaskStep(id=step_id, description=desc, scene=scene)
            for step_id, desc, scene in self.TEMPLATES.get(template_key, [])
        ]
        if not steps:
            steps = [TaskStep(id="free_play", description=goal)]
        return TaskPlan(goal=goal, steps=steps)

    def _match_template(self, goal: str) -> str:
        goal_lower = goal.lower()
        if "日常" in goal or "daily" in goal_lower:
            return "daily_routine"
        if "小时" in goal or "hour" in goal_lower or "挂机" in goal:
            return "grind_hour"
        if "主线" in goal or "quest" in goal_lower:
            return "main_quest_ch3"
        return "daily_routine"

    def should_advance(self, plan: TaskPlan, current_scene: str) -> bool:
        step = plan.current_step
        if step is None:
            return False
        if step.scene is None:
            return False
        return step.scene == current_scene
