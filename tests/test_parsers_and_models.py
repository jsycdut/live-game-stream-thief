from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from live_stream_thief.models import Game, Phase
from live_stream_thief.parsers.detail import parse_livestream_sources
from live_stream_thief.parsers.list import parse_game_list

FIXTURES = Path(__file__).parent / "fixtures"


def _read(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_parse_game_list_extracts_cards() -> None:
    games = parse_game_list(_read("events_list.html"))
    assert len(games) == 3
    assert games[0].category == "NBA"
    assert games[0].title == "Lakers vs Celtics"
    assert games[0].link.endswith("/links/nba-lakers-vs-celtics")
    assert games[0].start_at is not None

    mlb = games[1]
    assert mlb.category == "MLB"
    assert mlb.start_at is not None
    # Fallback datetime text is ET → converted to local/aware.
    assert mlb.start_at.tzinfo is not None


def test_parse_game_list_missing_raises() -> None:
    with pytest.raises(ValueError, match="events-list"):
        parse_game_list(_read("events_list_missing.html"), source_url="https://example.test/")


def test_parse_livestream_sources() -> None:
    urls = parse_livestream_sources(_read("game_detail.html"))
    assert urls == [
        "https://embed.st/embed/admin/ppv-lakers-vs-celtics/1",
        "https://embed.st/embed/admin/ppv-lakers-vs-celtics/3",
    ]


def test_parse_livestream_sources_empty() -> None:
    assert parse_livestream_sources(_read("game_detail_empty.html")) == []


def test_phase_upcoming_live_ended() -> None:
    start = datetime(2026, 7, 15, 12, 0, tzinfo=ZoneInfo("UTC"))
    game = Game("NBA", "A vs B", "https://example/x", start)

    assert game.phase(start - timedelta(minutes=1)) is Phase.UPCOMING
    assert game.phase(start + timedelta(hours=1)) is Phase.LIVE
    assert game.phase(start + timedelta(hours=5)) is Phase.ENDED


def test_phase_unknown_without_start() -> None:
    game = Game("NBA", "A vs B", "https://example/x", None)
    assert game.phase() is Phase.UNKNOWN
