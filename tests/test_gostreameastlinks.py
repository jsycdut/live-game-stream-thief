from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from live_stream_thief.providers.gostreameastlinks import GoStreamEastLinksProvider

FIXTURES = Path(__file__).parent / "fixtures"


def _read(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


PROVIDER = GoStreamEastLinksProvider()


def test_parse_games() -> None:
    games = PROVIDER.parse_games(_read("gostreameastlinks_list.html"))
    assert len(games) == 2

    assert games[0].category == "Soccer"
    assert games[0].title == "Nîmes Olympique vs Cannes"
    assert (
        games[0].link
        == "https://gostreameastlinks.com/event/2635024-n-mes-olympique-vs-cannes"
    )
    assert games[0].live is True  # live-card
    assert games[0].start_at is None  # live card has no <time>
    assert games[0].site == "gostreameastlinks"

    assert games[1].live is False
    assert games[1].start_at == datetime.fromisoformat("2026-12-18T07:00:00-05:00")


def test_parse_games_missing_container_raises() -> None:
    with pytest.raises(ValueError):
        PROVIDER.parse_games("<html><body></body></html>")


def test_parse_games_empty_schedule() -> None:
    html = '<section id="schedule" class="schedule"></section>'
    assert PROVIDER.parse_games(html) == []


def test_parse_sources() -> None:
    urls = PROVIDER.parse_sources(_read("gostreameastlinks_detail.html"))
    assert urls == ["https://sportsframe.me/football/nimes-vs-as-cannes-stream-1"]


def test_parse_sources_empty() -> None:
    assert PROVIDER.parse_sources("<html><body></body></html>") == []


def test_parse_sources_invalid_json() -> None:
    html = '<div data-player data-source="not-json"></div>'
    assert PROVIDER.parse_sources(html) == []
