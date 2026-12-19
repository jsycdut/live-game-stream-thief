from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

import requests

from live_stream_thief.client import fetch_html
from live_stream_thief.models import Game, GameWithSources, Phase
from live_stream_thief.providers import PROVIDERS, get_provider
from live_stream_thief.providers.base import Provider

DEFAULT_WORKERS = 8

logger = logging.getLogger(__name__)


def _select_providers(site: str | None) -> list[Provider]:
    if site is not None:
        return [get_provider(site)]
    return list(PROVIDERS.values())


def fetch_games_for(
    provider: Provider, *, session: requests.Session | None = None
) -> list[Game]:
    html = fetch_html(provider.base_url, session=session)
    return provider.parse_games(html)


def fetch_all_games(
    *, site: str | None = None, session: requests.Session | None = None
) -> list[Game]:
    providers = _select_providers(site)
    games: list[Game] = []
    seen: set[str] = set()
    failures: list[Exception] = []
    for provider in providers:
        try:
            for game in fetch_games_for(provider, session=session):
                if game.link not in seen:
                    seen.add(game.link)
                    games.append(game)
        except Exception as exc:
            logger.warning("site %s failed: %s", provider.name, exc)
            failures.append(exc)
    if providers and len(failures) == len(providers):
        raise RuntimeError(f"all sites failed: {failures}")
    return games


def list_games(
    category: str | None = None,
    *,
    site: str | None = None,
    session: requests.Session | None = None,
) -> list[Game]:
    games = fetch_all_games(site=site, session=session)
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


def list_categories(
    *, site: str | None = None, session: requests.Session | None = None
) -> list[str]:
    return sorted(
        {g.category for g in fetch_all_games(site=site, session=session)},
        key=str.lower,
    )


def _should_fetch_sources(
    game: Game,
    *,
    all_sources: bool,
    now: datetime | None,
) -> bool:
    if all_sources:
        return True
    if game.live:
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
        g for g in games if _should_fetch_sources(g, all_sources=all_sources, now=now)
    ]
    sources_by_link: dict[str, list[str]] = {}

    def _load(game: Game) -> tuple[str, list[str]]:
        provider = PROVIDERS.get(game.site)
        if provider is None:
            return game.link, []
        html = fetch_html(game.link, session=session)
        return game.link, provider.parse_sources(html)

    if to_fetch:
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futures = [pool.submit(_load, g) for g in to_fetch]
            for fut in as_completed(futures):
                link, urls = fut.result()
                sources_by_link[link] = urls

    results: list[GameWithSources] = []
    for game in games:
        if live_only and not game.live and game.phase(now) is not Phase.LIVE:
            continue
        results.append(
            GameWithSources(game=game, sources=sources_by_link.get(game.link, []))
        )
    return results
