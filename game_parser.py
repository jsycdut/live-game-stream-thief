import re
import requests
from bs4 import BeautifulSoup
from bs4.element import NavigableString
from game_meta_info import Game

GAME_RELEASE_PAGE = "https://istreameast.cx/"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}


def soup_for_url(url: str) -> BeautifulSoup:
    """获取BeautifulSoup，用于抓取页面信息"""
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
        status_tag = card.find("span", class_="event-status")

        if not (title_tag and league_tag and status_tag):
            continue

        # event-league 的直接文本（排除子 span）即为赛事类别，如 "MLB"
        category = "".join(
            t for t in league_tag.children if isinstance(t, NavigableString)
        ).strip()
        link = "https://istreameast.cx" + path_match.group(1)
        games.append(
            Game(category, title_tag.text.strip(), status_tag.text.strip(), link)
        )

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
