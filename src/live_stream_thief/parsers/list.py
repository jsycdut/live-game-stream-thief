from __future__ import annotations

import re
from datetime import datetime
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
from bs4.element import NavigableString, Tag

from live_stream_thief.client import BASE_URL
from live_stream_thief.models import Game

# Selectors — update here when the site redesigns.
EVENTS_LIST_CLASS = "events-list"
EVENT_CARD_CLASS = "event-card"
EVENT_TITLE_CLASS = "event-title"
EVENT_LEAGUE_CLASS = "event-league"
EVENT_DATETIME_CLASS = "event-datetime"
ONCLICK_HREF_RE = re.compile(r"href='(/[^']+)'")


def parse_game_list(
    html: str | BeautifulSoup,
    *,
    base_url: str = BASE_URL,
    source_url: str | None = None,
) -> list[Game]:
    """Parse the homepage HTML into games. Pure function — no network I/O."""
    soup = (
        html
        if isinstance(html, BeautifulSoup)
        else BeautifulSoup(html, "html.parser")
    )
    events_list = soup.find("div", class_=EVENTS_LIST_CLASS)
    if events_list is None:
        where = source_url or "homepage HTML"
        raise ValueError(f'{where} is missing <div class="{EVENTS_LIST_CLASS}">')

    games: list[Game] = []
    for card in events_list.find_all("div", class_=EVENT_CARD_CLASS):
        if not isinstance(card, Tag):
            continue
        game = _parse_card(card, base_url=base_url)
        if game is not None:
            games.append(game)
    return games


def _parse_card(card: Tag, *, base_url: str) -> Game | None:
    onclick = str(card.get("onclick", ""))
    path_match = ONCLICK_HREF_RE.search(onclick)
    if not path_match:
        return None

    title_tag = card.find("div", class_=EVENT_TITLE_CLASS)
    league_tag = card.find("div", class_=EVENT_LEAGUE_CLASS)
    datetime_tag = card.find("div", class_=EVENT_DATETIME_CLASS)
    if not (title_tag and league_tag and datetime_tag):
        return None

    category = "".join(
        t for t in league_tag.children if isinstance(t, NavigableString)
    ).strip()
    if not category:
        category = league_tag.get_text(strip=True)

    start_at = _parse_start_at(card, datetime_tag)
    link = base_url.rstrip("/") + path_match.group(1)
    return Game(
        category=category,
        title=title_tag.get_text(strip=True),
        link=link,
        start_at=start_at,
    )


def _parse_start_at(card: Tag, datetime_tag: Tag) -> datetime | None:
    start_ts = card.get("data-start-ts")
    if isinstance(start_ts, str) and start_ts.isdigit():
        return datetime.fromtimestamp(int(start_ts)).astimezone()

    raw = datetime_tag.get_text(strip=True)
    if not raw:
        return None
    try:
        after_weekday = raw.split(", ", 1)[1]
        dt_str = after_weekday.rsplit(" ", 1)[0]
        dt_et = datetime.strptime(dt_str, "%b %d, %Y, %I:%M %p").replace(
            tzinfo=ZoneInfo("America/New_York")
        )
        return dt_et.astimezone()
    except (IndexError, ValueError):
        return None
