from __future__ import annotations

import json
from datetime import datetime

from bs4 import BeautifulSoup

from live_stream_thief.models import Game
from live_stream_thief.providers.base import Provider

# Selectors — update here when the site redesigns.
SCHEDULE_SECTION_ID = "schedule"
EVENT_CARD_CLASS = "event-card"
LEAGUE_NAME_CLASS = "league-name"
HOME_TEAM_CLASS = "team-home"
AWAY_TEAM_CLASS = "team-away"
LIVE_CARD_CLASS = "live-card"
PLAYER_ATTR = "data-player"
SOURCE_ATTR = "data-source"


class GoStreamEastLinksProvider(Provider):
    name = "gostreameastlinks"
    base_url = "https://gostreameastlinks.com"

    def parse_games(self, html: str | BeautifulSoup) -> list[Game]:
        soup = (
            html
            if isinstance(html, BeautifulSoup)
            else BeautifulSoup(html, "html.parser")
        )
        schedule = soup.find("section", id=SCHEDULE_SECTION_ID)
        if schedule is None:
            raise ValueError(f'missing <section id="{SCHEDULE_SECTION_ID}">')

        games: list[Game] = []
        for card in schedule.find_all("a", class_=EVENT_CARD_CLASS):
            game = self._parse_card(card)
            if game is not None:
                games.append(game)
        return games

    def _parse_card(self, card) -> Game | None:
        href = card.get("href")
        if not href:
            return None

        category = self._card_category(card)
        home = card.find("span", class_=HOME_TEAM_CLASS)
        away = card.find("span", class_=AWAY_TEAM_CLASS)
        if home is None or away is None:
            return None

        title = self._title(home, away)
        link = self.base_url.rstrip("/") + str(href)
        start_at = self._card_start_at(card)
        live = self._card_live(card)
        return Game(
            category=category,
            title=title,
            link=link,
            start_at=start_at,
            site=self.name,
            live=live,
        )

    def _card_category(self, card) -> str:
        league = card.find("div", class_=LEAGUE_NAME_CLASS)
        if league is None:
            return ""
        sport = league.find("span")
        return sport.get_text(strip=True) if sport is not None else ""

    def _title(self, home, away) -> str:
        home_name = home.find("strong")
        away_name = away.find("strong")
        return (
            f"{home_name.get_text(strip=True)} vs {away_name.get_text(strip=True)}"
            if home_name is not None and away_name is not None
            else ""
        )

    def _card_start_at(self, card) -> datetime | None:
        time_tag = card.find("time")
        if time_tag is None:
            return None
        raw = time_tag.get("datetime")
        if not isinstance(raw, str) or not raw:
            return None
        try:
            return datetime.fromisoformat(raw)
        except ValueError:
            return None

    def _card_live(self, card) -> bool:
        classes = card.get("class", [])
        return isinstance(classes, list) and LIVE_CARD_CLASS in classes

    def parse_sources(self, html: str | BeautifulSoup) -> list[str]:
        soup = (
            html
            if isinstance(html, BeautifulSoup)
            else BeautifulSoup(html, "html.parser")
        )
        player = soup.find("div", attrs={PLAYER_ATTR: True})
        if player is None:
            return []
        raw = player.get(SOURCE_ATTR)
        if not isinstance(raw, str) or not raw:
            return []
        try:
            data = json.loads(raw)
        except json.JSONDecodeError, TypeError:
            return []
        url = data.get("url")
        return [str(url)] if url else []
