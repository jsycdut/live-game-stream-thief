from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from live_stream_thief import cli
from live_stream_thief.models import Game, GameWithSources


def test_list_categories_cli(monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        cli.service, "list_categories", lambda: ["MLB", "NBA", "Soccer"]
    )
    assert cli.main(["--list-categories"]) == 0
    out = capsys.readouterr().out
    assert "NBA" in out
    assert "Soccer" in out


def test_json_output(monkeypatch, capsys) -> None:
    start = datetime(2026, 7, 15, 12, 0, tzinfo=ZoneInfo("UTC"))
    game = Game("NBA", "A vs B", "https://example/x", start)
    monkeypatch.setattr(cli.service, "list_games", lambda category=None: [game])
    monkeypatch.setattr(
        cli.service,
        "attach_sources",
        lambda games, **kwargs: [
            GameWithSources(game=game, sources=["https://embed.example/1"])
        ],
    )
    assert cli.main(["--json"]) == 0
    out = capsys.readouterr().out
    assert '"category": "NBA"' in out
    assert "https://embed.example/1" in out


def test_no_games_returns_1(monkeypatch, capsys) -> None:
    monkeypatch.setattr(cli.service, "list_games", lambda category=None: [])
    assert cli.main(["nba"]) == 1
