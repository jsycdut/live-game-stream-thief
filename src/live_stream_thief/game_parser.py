import locale
import os
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup
from bs4.element import NavigableString
from live_stream_thief.game_meta_info import Game

GAME_RELEASE_PAGE = "https://istreameast.cx/"

def _get_accept_language() -> str:
    """检测系统 locale 并生成对应的 Accept-Language 头"""
    try:
        code, _ = locale.getdefaultlocale()
    except Exception:
        code = os.environ.get("LANG", "")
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
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Accept-Language": _get_accept_language(),
}


def soup_for_url(url: str) -> BeautifulSoup:
    response = requests.get(url, headers=HEADERS)
    response.encoding = "utf8"
    return BeautifulSoup(response.content, "html.parser")


def parse_game_list() -> list[Game]:
    """从streameast主站，获取到当日比赛列表信息"""
    soup = soup_for_url(GAME_RELEASE_PAGE)
    events_list = soup.find("div", class_="events-list")
    if events_list is None:
        raise ValueError(
            f'比赛发布页 {GAME_RELEASE_PAGE} 中没有 <div class="events-list">'
        )

    games = []
    for card in events_list.find_all("div", class_="event-card"):
        onclick = str(card.get("onclick", ""))
        path_match = re.search(r"href='(/[^']+)'", onclick)
        if not path_match:
            continue

        title_tag = card.find("div", class_="event-title")
        league_tag = card.find("div", class_="event-league")
        datetime_tag = card.find("div", class_="event-datetime")

        if not (title_tag and league_tag and datetime_tag):
            continue

        category = "".join(
            t for t in league_tag.children if isinstance(t, NavigableString)
        ).strip()

        # 从 data-start-ts（Unix 时间戳）或 event-datetime 文本中获取时间
        start_ts = card.get("data-start-ts")
        if start_ts is not None and isinstance(start_ts, str):
            dt = datetime.fromtimestamp(int(start_ts))
            status = dt.strftime("%Y/%m/%d, %I:%M %p")
        else:
            raw = datetime_tag.text.strip()
            after_weekday = raw.split(", ", 1)[1]  # remove "Tuesday, " prefix
            dt_str = after_weekday.rsplit(" ", 1)[0]  # remove " ET" suffix
            dt_et = datetime.strptime(dt_str, "%b %d, %Y, %I:%M %p").replace(
                tzinfo=ZoneInfo("America/New_York")
            )
            status = dt_et.astimezone().strftime("%Y/%m/%d, %I:%M %p")

        link = "https://istreameast.cx" + path_match.group(1)
        games.append(Game(category, title_tag.text.strip(), status, link))

    return games


def parse_livestream_sources(game_play_url: str) -> list[str]:
    """从比赛播放页中，提取出直播源列表url信息，一场比赛一般有好几个可替换直播源"""
    soup = soup_for_url(game_play_url)
    servers_list = soup.find("div", class_="servers-list")
    if servers_list is None:
        return []
    return [
        str(btn.get("data-src"))
        for btn in servers_list.find_all("button", class_="server-btn")
        if btn.get("data-src")
    ]
