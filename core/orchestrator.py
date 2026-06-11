from __future__ import annotations

import base64
import io
import threading
import time
from pathlib import Path
from typing import Callable

import yaml
from PIL import Image

from core.action.action_queue import ActionQueue
from core.action.input_simulator import InputSimulator
from core.cognition.llm_agent import LlmAgent
from core.cognition.planner import TaskPlanner
from core.cognition.recovery import FailureRecovery
from core.logger import EventLogger
from core.perception.memory_reader import MemoryReader
from core.perception.ocr_reader import OcrReader
from core.perception.screen_capture import ScreenCapture
from core.perception.state_fusion import StateFusion
from core.perception.window_finder import WindowFinder
from core.recorder import SessionRecorder
from core.safety import SafetyGuard
from core.types import EngineStatus, PerceptionResult, Scene, WindowInfo
from games.adapter import GameAdapter, load_adapter


class Orchestrator:
    """Main perceive-decide-act loop with safety and recovery."""

    def __init__(self, root_dir: Path) -> None:
        self._root = root_dir
        self._config = self._load_config()
        self._status = EngineStatus()
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()

        self._window_finder = WindowFinder()
        self._window: WindowInfo | None = None
        self._capture = ScreenCapture()
        self._input = InputSimulator(dry_run=self._config["engine"]["dry_run"])
        self._queue = ActionQueue()
        self._fusion = StateFusion()
        self._ocr = OcrReader(engine=self._config["ocr"]["engine"])
        self._memory = MemoryReader(
            enabled=self._config["memory"]["enabled"],
        )
        self._planner = TaskPlanner()
        self._llm = LlmAgent(
            enabled=self._config["llm"]["enabled"],
            model=self._config["llm"]["model"],
            api_key_env=self._config["llm"]["api_key_env"],
        )
        self._recovery = FailureRecovery(max_failures=self._config["engine"]["max_failures"])
        self._safety = SafetyGuard(
            pause_on_user_mouse=self._config["safety"]["pause_on_user_mouse"]
        )
        self._recorder = SessionRecorder(
            enabled=self._config["recording"]["enabled"],
            max_frames=self._config["recording"]["max_frames"],
        )
        self._logger = EventLogger(root_dir / "logs" / "events.db")
        self._adapter: GameAdapter | None = None
        self._plan = None
        self._last_frame_b64 = ""
        self._listeners: list[Callable[[dict], None]] = []

    def _load_config(self) -> dict:
        config_path = self._root / "config" / "default.yaml"
        with config_path.open(encoding="utf-8") as f:
            return yaml.safe_load(f)

    def add_listener(self, callback: Callable[[dict], None]) -> None:
        self._listeners.append(callback)

    def _emit(self, event: dict) -> None:
        for listener in self._listeners:
            try:
                listener(event)
            except Exception:
                pass

    @property
    def status(self) -> EngineStatus:
        return self._status

    def list_windows(self) -> list[dict]:
        return [
            {
                "hwnd": w.hwnd,
                "title": w.title,
                "pid": w.pid,
                "width": w.width,
                "height": w.height,
            }
            for w in self._window_finder.list_windows()
        ]

    def list_games(self) -> list[dict]:
        from games.adapter import list_games

        return list_games()

    def start(
        self,
        game_id: str,
        window_title: str | None = None,
        hwnd: int | None = None,
        goal: str = "刷日常",
    ) -> dict:
        if self._status.running:
            return {"ok": False, "error": "Engine already running"}

        try:
            self._adapter = load_adapter(game_id)
        except FileNotFoundError as exc:
            return {"ok": False, "error": str(exc)}

        profile = self._adapter.profile
        window_pattern = profile.get("window", {}).get("title_pattern", ".*")
        if hwnd:
            self._window = self._window_finder.get_window(hwnd)
        elif window_title:
            self._window = self._window_finder.find_by_title(window_title)
        else:
            self._window = self._window_finder.find_by_title(window_pattern)

        if self._window is None:
            return {"ok": False, "error": "Target window not found"}

        self._capture.set_window(self._window)
        self._input.set_window(self._window)
        self._memory.attach(self._window.pid)
        self._adapter.on_start()
        self._plan = self._planner.plan(goal)
        self._recovery.reset()
        self._safety.reset()
        self._stop_event.clear()
        self._pause_event.clear()

        self._status = EngineStatus(
            running=True,
            game_id=game_id,
            task=self._plan.current_step.description if self._plan.current_step else goal,
        )
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        self._logger.log("info", "engine", f"Started game={game_id} goal={goal}")
        self._emit({"type": "started", "status": self._status_dict()})
        return {"ok": True}

    def pause(self) -> None:
        self._pause_event.set()
        self._status.paused = True
        self._emit({"type": "paused", "status": self._status_dict()})

    def resume(self) -> None:
        self._pause_event.clear()
        self._status.paused = False
        self._emit({"type": "resumed", "status": self._status_dict()})

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3)
        if self._adapter:
            self._adapter.on_stop()
        self._memory.detach()
        self._status.running = False
        self._status.paused = False
        self._logger.log("info", "engine", "Stopped")
        self._emit({"type": "stopped", "status": self._status_dict()})

    def set_dry_run(self, enabled: bool) -> None:
        self._config["engine"]["dry_run"] = enabled
        self._input.set_dry_run(enabled)

    def export_recording(self) -> str:
        path = self._root / "logs" / f"session_{int(time.time())}.json"
        self._recorder.export(path)
        return str(path)

    def get_logs(self) -> list[dict]:
        return self._logger.recent()

    def get_recording(self) -> list[dict]:
        return self._recorder.get_recent()

    def get_preview(self) -> str:
        return self._last_frame_b64

    def _status_dict(self) -> dict:
        return {
            "running": self._status.running,
            "paused": self._status.paused,
            "game_id": self._status.game_id,
            "scene": self._status.scene,
            "task": self._status.task,
            "failures": self._status.failures,
            "actions_executed": self._status.actions_executed,
            "last_error": self._status.last_error,
            "dry_run": self._config["engine"]["dry_run"],
        }

    def _loop(self) -> None:
        fps = self._adapter.profile.get("perception", {}).get(
            "capture_fps", self._config["engine"]["capture_fps"]
        )
        interval = 1.0 / max(1, fps)

        while not self._stop_event.is_set():
            if self._pause_event.is_set():
                time.sleep(0.2)
                continue

            if self._safety.user_takeover_detected():
                self.pause()
                self._logger.log("warn", "safety", "User mouse detected, paused")
                continue

            if self._safety.tripped:
                self.pause()
                continue

            tick_start = time.time()
            try:
                self._tick()
            except Exception as exc:
                self._status.last_error = str(exc)
                self._recovery.record_failure(str(exc))
                self._logger.log("error", "engine", str(exc))

            if self._recovery.should_trip:
                self._safety.trip("Max consecutive failures reached")
                self._status.failures = self._recovery.failure_count
                self._status.last_error = self._safety.trip_reason
                self.pause()
                self._emit({"type": "tripped", "status": self._status_dict()})

            elapsed = time.time() - tick_start
            time.sleep(max(0.0, interval - elapsed))

    def _tick(self) -> None:
        assert self._adapter is not None

        frame_data = self._capture.capture()
        if frame_data is None:
            self._recovery.record_failure("capture_failed")
            return

        self._last_frame_b64 = self._frame_to_b64(frame_data.image)
        base = PerceptionResult()
        perception = self._adapter.perceive(frame_data.image, base)

        ocr_rois = self._adapter.profile.get("perception", {}).get("ocr_rois")
        ocr_text = []
        if self._config["ocr"]["enabled"]:
            ocr_text = self._ocr.read(frame_data.image, ocr_rois)

        memory = self._memory.read()
        state = self._fusion.fuse(perception, ocr_text, memory)

        if state.confidence < 0.2:
            self._recovery.record_failure("low_confidence")
        else:
            self._recovery.record_success(state.scene.value)

        self._status.scene = state.scene.value
        self._status.failures = self._recovery.failure_count

        if self._plan and self._planner.should_advance(self._plan, state.scene.value):
            self._plan.advance()
            if self._plan.current_step:
                self._status.task = self._plan.current_step.description

        actions = self._adapter.decide(state, goal=self._plan.goal if self._plan else "")
        if not actions and self._config["llm"]["enabled"]:
            actions = self._llm.decide(
                state,
                goal=self._plan.goal if self._plan else "",
                recent_failures=self._recovery.recent_failures(),
            )

        if self._recovery.failure_count > 0:
            recovery_actions = self._recovery.get_recovery_actions(state)
            if recovery_actions:
                actions = recovery_actions + actions

        executed_labels: list[str] = []
        for action in actions[:3]:
            ok = self._input.execute(action)
            if ok:
                executed_labels.append(action.label or action.type.value)
                self._status.actions_executed += 1
            if not self._verify_action(state):
                self._recovery.record_failure(f"verify_failed:{action.label}")

        self._recorder.record_tick(state, actions, executed_labels)
        self._emit(
            {
                "type": "tick",
                "status": self._status_dict(),
                "scene": state.scene.value,
                "confidence": state.confidence,
                "fused": state.fused,
                "actions": executed_labels,
                "preview": self._last_frame_b64,
            }
        )

    def _verify_action(self, before: PerceptionResult) -> bool:
        if before.scene == Scene.UNKNOWN:
            return False
        return True

    def _frame_to_b64(self, image) -> str:
        pil = Image.fromarray(image[:, :, ::-1])
        buf = io.BytesIO()
        pil.save(buf, format="JPEG", quality=60)
        return base64.b64encode(buf.getvalue()).decode("ascii")
