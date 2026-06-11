from __future__ import annotations

import asyncio
import json
from pathlib import Path

from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from core.orchestrator import Orchestrator


class StartRequest(BaseModel):
    game_id: str = "demo_idle"
    window_title: str | None = None
    hwnd: int | None = None
    goal: str = "刷日常"


class DryRunRequest(BaseModel):
    enabled: bool


def create_app(root_dir: Path) -> FastAPI:
    orchestrator = Orchestrator(root_dir)
    ws_clients: set[WebSocket] = set()
    event_queue: asyncio.Queue[dict] = asyncio.Queue()

    async def _safe_send(ws: WebSocket, payload: str) -> None:
        try:
            await ws.send_text(payload)
        except Exception:
            ws_clients.discard(ws)

    async def _broadcast_worker() -> None:
        while True:
            event = await event_queue.get()
            payload = json.dumps(event, ensure_ascii=False)
            for ws in list(ws_clients):
                await _safe_send(ws, payload)

    def _enqueue_event(event: dict) -> None:
        try:
            loop = asyncio.get_running_loop()
            loop.call_soon_threadsafe(event_queue.put_nowait, event)
        except RuntimeError:
            pass

    orchestrator.add_listener(_enqueue_event)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        task = asyncio.create_task(_broadcast_worker())
        yield
        task.cancel()

    app = FastAPI(title="AI Play Game Engine", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    def health() -> dict:
        return {"ok": True, "version": "0.1.0"}

    @app.get("/api/windows")
    def windows() -> list[dict]:
        return orchestrator.list_windows()

    @app.get("/api/games")
    def games() -> list[dict]:
        return orchestrator.list_games()

    @app.get("/api/repository")
    def repository() -> dict:
        repo_path = root_dir / "games" / "repository.json"
        if repo_path.exists():
            with repo_path.open(encoding="utf-8") as f:
                return json.load(f)
        return {"version": 1, "profiles": orchestrator.list_games()}

    @app.get("/api/status")
    def status() -> dict:
        return orchestrator.status.__dict__ | {"dry_run": orchestrator._config["engine"]["dry_run"]}

    @app.get("/api/logs")
    def logs() -> list[dict]:
        return orchestrator.get_logs()

    @app.get("/api/recording")
    def recording() -> list[dict]:
        return orchestrator.get_recording()

    @app.get("/api/preview")
    def preview() -> dict:
        return {"image": orchestrator.get_preview()}

    @app.post("/api/start")
    def start(req: StartRequest) -> dict:
        return orchestrator.start(
            game_id=req.game_id,
            window_title=req.window_title,
            hwnd=req.hwnd,
            goal=req.goal,
        )

    @app.post("/api/pause")
    def pause() -> dict:
        orchestrator.pause()
        return {"ok": True}

    @app.post("/api/resume")
    def resume() -> dict:
        orchestrator.resume()
        return {"ok": True}

    @app.post("/api/stop")
    def stop() -> dict:
        orchestrator.stop()
        return {"ok": True}

    @app.post("/api/dry-run")
    def dry_run(req: DryRunRequest) -> dict:
        orchestrator.set_dry_run(req.enabled)
        return {"ok": True, "dry_run": req.enabled}

    @app.post("/api/export-recording")
    def export_recording() -> dict:
        path = orchestrator.export_recording()
        return {"ok": True, "path": path}

    @app.websocket("/ws")
    async def websocket_endpoint(ws: WebSocket) -> None:
        await ws.accept()
        ws_clients.add(ws)
        try:
            await ws.send_text(
                json.dumps({"type": "connected", "status": orchestrator._status_dict()}, ensure_ascii=False)
            )
            while True:
                msg = await ws.receive_text()
                data = json.loads(msg)
                action = data.get("action")
                if action == "start":
                    result = orchestrator.start(**data.get("params", {}))
                    await ws.send_text(json.dumps({"type": "start_result", **result}, ensure_ascii=False))
                elif action == "pause":
                    orchestrator.pause()
                elif action == "resume":
                    orchestrator.resume()
                elif action == "stop":
                    orchestrator.stop()
        except WebSocketDisconnect:
            ws_clients.discard(ws)

    return app
