from __future__ import annotations

import json
from datetime import datetime

from rich.console import Console

from live_stream_thief.models import GameWithSources


def render_categories(categories: list[str], console: Console | None = None) -> None:
    out = console or Console()
    if not categories:
        out.print("今日赛程中没有可用联赛")
        return
    for name in categories:
        out.print(name)


def render_games(
    items: list[GameWithSources],
    *,
    as_json: bool = False,
    now: datetime | None = None,
    console: Console | None = None,
) -> None:
    if as_json:
        print(json.dumps(_to_json(items, now=now), ensure_ascii=False, indent=2))
        return

    out = console or Console()
    if not items:
        out.print("没有匹配的比赛")
        return

    separator = "------------"
    for item in items:
        game = item.game
        site = f" [dim]{game.site}[/dim]" if game.site else ""
        out.print(
            f"[bold yellow]{game.category}[/bold yellow]"
            f"{site} "
            f"[bold cyan]{game.title}[/bold cyan] "
            f"[bold white]{game.status_label(now)}[/bold white]"
        )
        # Upcoming games have empty sources unless --all-sources was used.
        for idx, url in enumerate(item.sources, start=1):
            out.print(f"[bold green]source{idx}[/bold green] ==> {url}")
        out.print(separator)


def _to_json(
    items: list[GameWithSources], *, now: datetime | None
) -> list[dict[str, object]]:
    payload: list[dict[str, object]] = []
    for item in items:
        game = item.game
        payload.append(
            {
                "category": game.category,
                "title": game.title,
                "link": game.link,
                "site": game.site,
                "live": game.live,
                "start_at": game.start_at.isoformat() if game.start_at else None,
                "phase": game.phase(now).value,
                "sources": item.sources,
            }
        )
    return payload
