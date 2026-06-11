from pathlib import Path

from fastapi.testclient import TestClient

from core.api_server import create_app

ROOT = Path(__file__).parent.parent


def test_health_and_games():
    client = TestClient(create_app(ROOT))
    health = client.get("/api/health").json()
    assert health["ok"] is True

    games = client.get("/api/games").json()
    ids = {g["id"] for g in games}
    assert "demo_idle" in ids

    repo = client.get("/api/repository").json()
    assert repo["version"] == 1
    assert len(repo["profiles"]) >= 2
