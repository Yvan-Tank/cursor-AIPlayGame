from games.adapter import list_games, load_adapter, load_profile


def test_list_builtin_games():
    games = list_games()
    ids = {g["id"] for g in games}
    assert "demo_idle" in ids
    assert "card_battle" in ids


def test_load_demo_idle_profile():
    profile = load_profile("demo_idle")
    assert profile["id"] == "demo_idle"
    assert "rules" in profile


def test_load_demo_idle_adapter():
    adapter = load_adapter("demo_idle")
    assert adapter.game_id == "demo_idle"
    assert adapter.rule_engine is not None
