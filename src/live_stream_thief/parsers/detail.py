from __future__ import annotations

from bs4 import BeautifulSoup

# Selectors — update here when the site redesigns.
SERVERS_LIST_CLASS = "servers-list"
SERVER_BTN_CLASS = "server-btn"


def parse_livestream_sources(html: str | BeautifulSoup) -> list[str]:
    """Extract stream URLs from a game detail page. Pure function — no network I/O."""
    soup = (
        html
        if isinstance(html, BeautifulSoup)
        else BeautifulSoup(html, "html.parser")
    )
    servers_list = soup.find("div", class_=SERVERS_LIST_CLASS)
    if servers_list is None:
        return []
    return [
        str(btn.get("data-src"))
        for btn in servers_list.find_all("button", class_=SERVER_BTN_CLASS)
        if btn.get("data-src")
    ]
