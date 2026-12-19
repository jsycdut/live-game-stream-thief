from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from live_stream_thief import service
from live_stream_thief.client import BASE_URL, GAME_RELEASE_PAGE
from live_stream_thief.models import Phase

FIXTURES = Path(__file__).parent / "fixtures"


def _read(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_list_games_and_categories(monkeypatch) -> None:
    def fake_fetch(url: str, *, session=None) -> str:
        assert url == GAME_RELEASE_PAGE
        return _read("events_list.html")

    monkeypatch.setattr(service, "fetch_html", fake_fetch)

    games = service.list_games()
    assert len(games) == 3
    assert service.list_categories() == ["MLB", "NBA", "Soccer"]

    nba = service.list_games("nba")
    assert len(nba) == 1
    assert nba[0].category == "NBA"


def test_attach_sources_only_for_live_by_default(monkeypatch) -> None:
    now = datetime(2026, 7, 15, 12, 5, tzinfo=ZoneInfo("UTC"))
    # Make first fixture card "live" by rewriting start_at after parse.
    html = _read("events_list.html")

    def fake_fetch(url: str, *, session=None) -> str:
        if url == GAME_RELEASE_PAGE or url.rstrip("/") == BASE_URL:
            return html
        return _read("game_detail.html")

    monkeypatch.setattr(service, "fetch_html", fake_fetch)
    games = service.list_games()
    # Force phases: first live, others upcoming.
    live_start = now - timedelta(minutes=30)
    upcoming = now + timedelta(hours=2)
    games = [
        games[0].__class__(
            games[0].category, games[0].title, games[0].link, live_start
        ),
        games[1].__class__(
            games[1].category, games[1].title, games[1].link, upcoming
        ),
        games[2].__class__(
            games[2].category, games[2].title, games[2].link, upcoming
        ),
    ]

    fetched_urls: list[str] = []

    def tracking_fetch(url: str, *, session=None) -> str:
        fetched_urls.append(url)
        return fake_fetch(url, session=session)

    monkeypatch.setattr(service, "fetch_html", tracking_fetch)

    items = service.attach_sources(games, now=now)
    assert len(items) == 3
    assert games[0].phase(now) is Phase.LIVE
    assert len(items[0].sources) == 2
    assert items[1].sources == []
    assert items[2].sources == []
    # Only the live game detail was fetched (list page not called again).
    assert fetched_urls == [games[0].link]


def test_attach_sources_all_sources(monkeypatch) -> None:
    now = datetime(2026, 7, 15, 12, 0, tzinfo=ZoneInfo("UTC"))

    def fake_fetch(url: str, *, session=None) -> str:
        if "links" in url:
            return _read("game_detail.html")
        return _read("events_list.html")

    monkeypatch.setattr(service, "fetch_html", fake_fetch)
    games = service.list_games()
    items = service.attach_sources(games, all_sources=True, now=now)
    assert all(len(i.sources) == 2 for i in items)


def test_attach_sources_live_only_filters(monkeypatch) -> None:
    now = datetime(2026, 7, 15, 12, 0, tzinfo=ZoneInfo("UTC"))

    def fake_fetch(url: str, *, session=None) -> str:
        if "links" in url:
            return _read("game_detail.html")
        return _read("events_list.html")

    monkeypatch.setattr(service, "fetch_html", fake_fetch)
    games = service.list_games()
    live_start = now - timedelta(minutes=10)
    games = [
        games[0].__class__(
            games[0].category, games[0].title, games[0].link, live_start
        ),
        games[1].__class__(
            games[1].category,
            games[1].title,
            games[1].link,
            now + timedelta(hours=3),
        ),
    ]
    items = service.attach_sources(games, live_only=True, now=now)
    assert len(items) == 1
    assert items[0].game.title == games[0].title
