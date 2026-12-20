from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from live_stream_thief import cli
from live_stream_thief.models import Game, GameWithSources


def test_list_sites(monkeypatch, capsys) -> None:
    assert cli.main(["--list-sites"]) == 0
    out = capsys.readouterr().out
    assert "soccerstreamlinks" in out
    assert "gostreameastlinks" in out


def test_site_invalid_choice() -> None:
    with pytest.raises(SystemExit):
        cli.main(["--site", "nope"])


def test_site_forwarded(monkeypatch) -> None:
    seen: dict[str, object] = {}

    def fake_list_games(category=None, site=None):
        seen["site"] = site
        return []

    monkeypatch.setattr(cli.service, "list_games", fake_list_games)
    monkeypatch.setattr(cli.service, "attach_sources", lambda games, **kwargs: [])

    cli.main(["--site", "soccerstreamlinks"])
    assert seen["site"] == "soccerstreamlinks"


def test_list_categories_cli(monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        cli.service, "list_categories", lambda site=None: ["MLB", "NBA", "Soccer"]
    )
    assert cli.main(["--list-categories"]) == 0
    out = capsys.readouterr().out
    assert "NBA" in out
    assert "Soccer" in out


def test_json_output(monkeypatch, capsys) -> None:
    start = datetime(2026, 7, 15, 12, 0, tzinfo=ZoneInfo("UTC"))
    game = Game(
        "NBA",
        "A vs B",
        "https://example/x",
        start,
        site="soccerstreamlinks",
        live=True,
    )
    monkeypatch.setattr(
        cli.service, "list_games", lambda category=None, site=None: [game]
    )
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
    assert '"site": "soccerstreamlinks"' in out
    assert '"live": true' in out
    assert "https://embed.example/1" in out


def test_no_games_returns_1(monkeypatch, capsys) -> None:
    monkeypatch.setattr(cli.service, "list_games", lambda category=None, site=None: [])
    assert cli.main(["nba"]) == 1
