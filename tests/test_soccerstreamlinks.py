from __future__ import annotations

from pathlib import Path

import pytest

from live_stream_thief.providers.soccerstreamlinks import SoccerStreamLinksProvider

FIXTURES = Path(__file__).parent / "fixtures"


def _read(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


PROVIDER = SoccerStreamLinksProvider()


def test_parse_games() -> None:
    games = PROVIDER.parse_games(_read("soccerstreamlinks_list.html"))
    assert len(games) == 2

    assert games[0].category == "NBA"  # important block -> row data-match-league
    assert games[0].title == "Washington Wizards vs New York Knicks"
    assert (
        games[0].link
        == "https://soccerstreamlinks.link/nba/washington-wizards-vs-new-york-knicks/espn-401910135"
    )
    assert games[0].start_at is not None
    assert games[0].start_at.tzinfo is not None
    assert games[0].live is True  # data-current-state="live"
    assert games[0].site == "soccerstreamlinks"

    assert games[1].category == "Serie A"  # block data-league-name, title-cased
    assert games[1].title == "Frosinone vs Lazio"
    assert games[1].live is False  # data-current-state="upcoming"


def test_parse_games_missing_container_raises() -> None:
    with pytest.raises(ValueError):
        PROVIDER.parse_games("<html><body></body></html>")


def test_parse_games_empty_schedule() -> None:
    html = '<section class="matches-unified-card" id="matchesContainer"></section>'
    assert PROVIDER.parse_games(html) == []


def test_parse_sources() -> None:
    urls = PROVIDER.parse_sources(_read("soccerstreamlinks_detail.html"))
    assert urls == [
        "https://watchsports.online/17176/0/nba%20new/12",
        "https://premium-tv.lol/12219/0/nba/2",
    ]


def test_parse_sources_empty() -> None:
    assert PROVIDER.parse_sources("<html><body></body></html>") == []
