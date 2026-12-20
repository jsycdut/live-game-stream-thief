from __future__ import annotations

from abc import ABC, abstractmethod

from bs4 import BeautifulSoup

from live_stream_thief.models import Game


class Provider(ABC):
    """A strategy for one upstream stream-listing site.

    Subclasses set `name` (registry key) and `base_url`, and implement the
    two pure HTML parsers. Swapping a site for a new domain means editing a
    subclass or adding a new one — core scraping/rendering logic is untouched.
    """

    name: str
    base_url: str

    @abstractmethod
    def parse_games(self, html: str | BeautifulSoup) -> list[Game]:
        """Parse a schedule/listing page into games. Raises ValueError when the
        schedule container is missing; returns [] for an empty schedule."""

    @abstractmethod
    def parse_sources(self, html: str | BeautifulSoup) -> list[str]:
        """Parse a game detail page into stream URLs. Returns [] when absent."""
