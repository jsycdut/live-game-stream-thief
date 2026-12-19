from __future__ import annotations

from datetime import datetime

from bs4 import BeautifulSoup

from live_stream_thief.models import Game
from live_stream_thief.providers.base import Provider

# Selectors — update here when the site redesigns.
SCHEDULE_CONTAINER_ID = "matchesContainer"
MATCH_ROW_CLASS = "match-row"
HOME_NAME_CLASS = "home-name"
AWAY_NAME_CLASS = "away-name"
TIME_CELL_CLASS = "match-cell-time"
WATCH_LINK_CLASS = "btn-watch-stream"
STREAMERS_TABLE_CLASS = "streamers-data-table"
STREAM_ROW_CLASS = "stream-data-row"

# Sport slugs that are acronyms and should stay uppercase.
KNOWN_SPORT_SLUGS = {
    "nba",
    "nfl",
    "nhl",
    "mls",
    "ufc",
    "f1",
    "ncaaf",
    "ncaab",
    "wwe",
    "mma",
}


def _normalize_category(slug: str) -> str:
    if slug.lower() in KNOWN_SPORT_SLUGS:
        return slug.upper()
    return slug.title()


class SoccerStreamLinksProvider(Provider):
    name = "soccerstreamlinks"
    base_url = "https://soccerstreamlinks.link"

    def parse_games(self, html: str | BeautifulSoup) -> list[Game]:
        soup = (
            html
            if isinstance(html, BeautifulSoup)
            else BeautifulSoup(html, "html.parser")
        )
        container = soup.find(id=SCHEDULE_CONTAINER_ID)
        if container is None:
            raise ValueError(f'missing <section id="{SCHEDULE_CONTAINER_ID}">')

        games: list[Game] = []
        for row in container.find_all("div", class_=MATCH_ROW_CLASS):
            game = self._parse_row(row)
            if game is not None:
                games.append(game)
        return games

    def _parse_row(self, row) -> Game | None:
        watch = row.find("a", class_=WATCH_LINK_CLASS)
        if watch is None or not watch.get("href"):
            return None

        home = row.find("span", class_=HOME_NAME_CLASS)
        away = row.find("span", class_=AWAY_NAME_CLASS)
        if home is None or away is None:
            return None

        category = self._row_category(row)
        title = f"{home.get_text(strip=True)} vs {away.get_text(strip=True)}"
        link = self.base_url.rstrip("/") + str(watch.get("href"))
        start_at = self._row_start_at(row)
        live = self._row_live(row)
        return Game(
            category=category,
            title=title,
            link=link,
            start_at=start_at,
            site=self.name,
            live=live,
        )

    def _row_category(self, row) -> str:
        match_league = row.get("data-match-league")
        if isinstance(match_league, str) and match_league:
            return _normalize_category(match_league)
        block = row.find_parent("div", class_="league-block")
        if block is not None:
            league_name = block.get("data-league-name")
            if isinstance(league_name, str) and league_name:
                return _normalize_category(league_name)
        return ""

    def _row_start_at(self, row) -> datetime | None:
        cell = row.find("div", class_=TIME_CELL_CLASS)
        if cell is None:
            return None
        ts = cell.get("data-kickoff-utc")
        if isinstance(ts, str) and ts.isdigit():
            return datetime.fromtimestamp(int(ts) / 1000).astimezone()
        return None

    def _row_live(self, row) -> bool:
        cell = row.find("div", class_=TIME_CELL_CLASS)
        return cell is not None and cell.get("data-current-state") == "live"

    def parse_sources(self, html: str | BeautifulSoup) -> list[str]:
        soup = (
            html
            if isinstance(html, BeautifulSoup)
            else BeautifulSoup(html, "html.parser")
        )
        table = soup.find("table", class_=STREAMERS_TABLE_CLASS)
        if table is None:
            return []
        return [
            str(row.get("data-href"))
            for row in table.find_all("tr", class_=STREAM_ROW_CLASS)
            if row.get("data-href")
        ]
