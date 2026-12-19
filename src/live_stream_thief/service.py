from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

import requests

from live_stream_thief.client import GAME_RELEASE_PAGE, fetch_html
from live_stream_thief.models import Game, GameWithSources, Phase
from live_stream_thief.parsers.detail import parse_livestream_sources
from live_stream_thief.parsers.list import parse_game_list as parse_game_list_html

DEFAULT_WORKERS = 8


def fetch_games(*, session: requests.Session | None = None) -> list[Game]:
    html = fetch_html(GAME_RELEASE_PAGE, session=session)
    return parse_game_list_html(html, source_url=GAME_RELEASE_PAGE)


# re-export for tests / callers that patch fetch_html on this module
__all__ = [
    "attach_sources",
    "fetch_games",
    "list_categories",
    "list_games",
]


def list_games(
    category: str | None = None,
    *,
    session: requests.Session | None = None,
) -> list[Game]:
    games = fetch_games(session=session)
    if category:
        needle = category.lower()
        games = [g for g in games if g.category.lower() == needle]
    return sorted(
        games,
        key=lambda g: (
            g.category.lower(),
            g.start_at.timestamp() if g.start_at is not None else 0.0,
        ),
    )


def list_categories(*, session: requests.Session | None = None) -> list[str]:
    return sorted({g.category for g in fetch_games(session=session)}, key=str.lower)


def _should_fetch_sources(
    game: Game,
    *,
    all_sources: bool,
    now: datetime | None,
) -> bool:
    if all_sources:
        return True
    return game.phase(now) is Phase.LIVE


def attach_sources(
    games: list[Game],
    *,
    live_only: bool = False,
    all_sources: bool = False,
    now: datetime | None = None,
    workers: int = DEFAULT_WORKERS,
    session: requests.Session | None = None,
) -> list[GameWithSources]:
    """Return games with sources filled for those that should be fetched."""
    to_fetch = [
        g
        for g in games
        if _should_fetch_sources(g, all_sources=all_sources, now=now)
    ]
    sources_by_link: dict[str, list[str]] = {}

    def _load(game: Game) -> tuple[str, list[str]]:
        html = fetch_html(game.link, session=session)
        return game.link, parse_livestream_sources(html)

    if to_fetch:
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futures = [pool.submit(_load, g) for g in to_fetch]
            for fut in as_completed(futures):
                link, urls = fut.result()
                sources_by_link[link] = urls

    results: list[GameWithSources] = []
    for game in games:
        if live_only and game.phase(now) is not Phase.LIVE:
            continue
        results.append(
            GameWithSources(game=game, sources=sources_by_link.get(game.link, []))
        )
    return results
