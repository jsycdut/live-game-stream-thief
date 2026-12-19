from __future__ import annotations

import logging
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from live_stream_thief import service
from live_stream_thief.models import Game

FIXTURES = Path(__file__).parent / "fixtures"

SS_URL = "https://soccerstreamlinks.link"
GS_URL = "https://gostreameastlinks.com"


def _read(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def _both_sites_fetch(url: str, *, session=None) -> str:
    if url == SS_URL:
        return _read("soccerstreamlinks_list.html")
    if url == GS_URL:
        return _read("gostreameastlinks_list.html")
    raise AssertionError(f"unexpected url {url}")


def test_list_games_and_categories(monkeypatch) -> None:
    monkeypatch.setattr(service, "fetch_html", _both_sites_fetch)

    games = service.list_games()
    assert len(games) == 4
    assert service.list_categories() == ["NBA", "Serie A", "Soccer"]

    soccer = service.list_games("soccer")
    assert len(soccer) == 2
    assert all(g.category == "Soccer" for g in soccer)


def test_list_games_site_filter(monkeypatch) -> None:
    requested: list[str] = []

    def tracking_fetch(url: str, *, session=None) -> str:
        requested.append(url)
        return _both_sites_fetch(url, session=session)

    monkeypatch.setattr(service, "fetch_html", tracking_fetch)

    games = service.list_games(site="soccerstreamlinks")
    assert len(games) == 2
    assert requested == [SS_URL]


def test_fetch_all_games_dedup_by_link(monkeypatch) -> None:
    g1 = Game("NBA", "x vs y", "https://same.link/1", None, site="soccerstreamlinks")
    g2 = Game("Soccer", "x vs y", "https://same.link/1", None, site="gostreameastlinks")

    def fake(provider, *, session=None):
        return [g1] if provider.name == "soccerstreamlinks" else [g2]

    monkeypatch.setattr(service, "fetch_games_for", fake)

    games = service.fetch_all_games()
    assert len(games) == 1
    assert games[0].link == "https://same.link/1"


def test_fetch_all_games_one_site_fails(monkeypatch, caplog) -> None:
    def fake(provider, *, session=None):
        if provider.name == "gostreameastlinks":
            raise ValueError("boom")
        return [Game("NBA", "a vs b", f"{SS_URL}/x", None, site="soccerstreamlinks")]

    monkeypatch.setattr(service, "fetch_games_for", fake)

    with caplog.at_level(logging.WARNING):
        games = service.fetch_all_games()

    assert len(games) == 1
    assert any("gostreameastlinks" in r.message for r in caplog.records)


def test_fetch_all_games_all_sites_fail_raises(monkeypatch) -> None:
    def fake(provider, *, session=None):
        raise ValueError("boom")

    monkeypatch.setattr(service, "fetch_games_for", fake)

    with pytest.raises(RuntimeError):
        service.fetch_all_games()


def test_attach_sources_live_flag(monkeypatch) -> None:
    game = Game(
        "Soccer",
        "a vs b",
        f"{GS_URL}/event/1",
        None,
        site="gostreameastlinks",
        live=True,
    )
    monkeypatch.setattr(
        service,
        "fetch_html",
        lambda url, session=None: _read("gostreameastlinks_detail.html"),
    )

    items = service.attach_sources([game])
    assert items[0].sources == [
        "https://sportsframe.me/football/nimes-vs-as-cannes-stream-1"
    ]


def test_attach_sources_routes_by_site(monkeypatch) -> None:
    now = datetime(2026, 7, 15, 12, 0, tzinfo=ZoneInfo("UTC"))
    ss = Game(
        "NBA",
        "a vs b",
        f"{SS_URL}/x",
        now - timedelta(minutes=30),
        site="soccerstreamlinks",
    )
    gs = Game(
        "Soccer",
        "c vs d",
        f"{GS_URL}/event/1",
        now - timedelta(minutes=30),
        site="gostreameastlinks",
    )

    def fake_fetch(url: str, *, session=None) -> str:
        if "soccerstreamlinks" in url:
            return _read("soccerstreamlinks_detail.html")
        return _read("gostreameastlinks_detail.html")

    monkeypatch.setattr(service, "fetch_html", fake_fetch)

    items = service.attach_sources([ss, gs], now=now)
    assert len(items[0].sources) == 2
    assert len(items[1].sources) == 1


def test_attach_sources_unknown_site_skips(monkeypatch) -> None:
    now = datetime(2026, 7, 15, 12, 0, tzinfo=ZoneInfo("UTC"))
    game = Game("NBA", "a vs b", "https://x", now, site="unknown", live=True)
    monkeypatch.setattr(
        service,
        "fetch_html",
        lambda url, session=None: _read("soccerstreamlinks_detail.html"),
    )

    items = service.attach_sources([game], now=now)
    assert items[0].sources == []


def test_attach_sources_all_sources(monkeypatch) -> None:
    now = datetime(2026, 7, 15, 12, 0, tzinfo=ZoneInfo("UTC"))
    game = Game(
        "NBA",
        "a vs b",
        f"{SS_URL}/x",
        now + timedelta(hours=2),
        site="soccerstreamlinks",
    )
    monkeypatch.setattr(
        service,
        "fetch_html",
        lambda url, session=None: _read("soccerstreamlinks_detail.html"),
    )

    items = service.attach_sources([game], all_sources=True, now=now)
    assert len(items[0].sources) == 2


def test_attach_sources_live_only_keeps_live_flag(monkeypatch) -> None:
    now = datetime(2026, 7, 15, 12, 0, tzinfo=ZoneInfo("UTC"))
    live = Game(
        "Soccer",
        "a vs b",
        f"{GS_URL}/event/1",
        None,
        site="gostreameastlinks",
        live=True,
    )
    upcoming = Game(
        "MLB",
        "c vs d",
        f"{SS_URL}/y",
        now + timedelta(hours=3),
        site="soccerstreamlinks",
    )
    monkeypatch.setattr(
        service,
        "fetch_html",
        lambda url, session=None: _read("gostreameastlinks_detail.html"),
    )

    items = service.attach_sources([live, upcoming], live_only=True, now=now)
    assert len(items) == 1
    assert items[0].game.title == live.title


def test_attach_sources_live_only_filters(monkeypatch) -> None:
    now = datetime(2026, 7, 15, 12, 0, tzinfo=ZoneInfo("UTC"))
    live = Game(
        "NBA",
        "a vs b",
        f"{SS_URL}/x",
        now - timedelta(minutes=10),
        site="soccerstreamlinks",
    )
    upcoming = Game(
        "MLB",
        "c vs d",
        f"{SS_URL}/y",
        now + timedelta(hours=3),
        site="soccerstreamlinks",
    )
    monkeypatch.setattr(
        service,
        "fetch_html",
        lambda url, session=None: _read("soccerstreamlinks_detail.html"),
    )

    items = service.attach_sources([live, upcoming], live_only=True, now=now)
    assert len(items) == 1
    assert items[0].game.title == live.title
