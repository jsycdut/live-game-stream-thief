from __future__ import annotations

import locale
import os

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://istreameast.cx"
GAME_RELEASE_PAGE = f"{BASE_URL}/"

DEFAULT_TIMEOUT = 20


def _get_accept_language() -> str:
    code = os.environ.get("LANG") or os.environ.get("LC_ALL") or ""
    try:
        loc = locale.getlocale()[0]
        if loc:
            code = loc
    except Exception:
        pass
    if not code:
        return "en-US,en;q=0.9"
    parts = code.replace("-", "_").split("_")
    lang = parts[0]
    if len(parts) >= 2:
        region = parts[1].split(".")[0].upper()
    else:
        region = lang.upper()
    return f"{lang}-{region},{lang};q=0.9"


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept-Language": _get_accept_language(),
}


def fetch_html(url: str, *, session: requests.Session | None = None) -> str:
    client = session or requests.Session()
    response = client.get(url, headers=HEADERS, timeout=DEFAULT_TIMEOUT)
    response.raise_for_status()
    response.encoding = "utf-8"
    return response.text


def soup_for_url(url: str, *, session: requests.Session | None = None) -> BeautifulSoup:
    return BeautifulSoup(fetch_html(url, session=session), "html.parser")
