import sys
import re
from live_stream_thief import game_parser
from live_stream_thief.game_meta_info import Game
from rich.console import Console


def main() -> None:
    games: list[Game] = game_parser.parse_game_list()
    console = Console()
    if len(games) == 0:
        console.print(
            f"在{game_parser.GAME_RELEASE_PAGE}中没有解析到比赛信息，今日大概率无比赛，打开网页核实下"
        )
        return

    games.sort(key=lambda x: x.category)

    line_separator = "------------"
    target_category: str | None = sys.argv[1] if len(sys.argv) >= 2 else None
    for game in games:
        if target_category and target_category.lower() != game.category.lower():
            continue
        urls = game_parser.parse_livestream_sources(game.link)

        status = game.status.lower()
        live = r".*live.*"
        # 有比赛直播，但是没播放地址的，跳过
        if re.search(live, status) and not urls:
            continue

        # 打印比赛标题
        console.print(
            f"[bold yellow]{game.category}[/bold yellow] [bold cyan]{game.title}[/bold cyan] [bold white]{game.status}[/bold white]"
        )

        # TODO: 这里需要优化输出逻辑，将没开始的比赛进行区分一下
        # 或者将比赛区分为直播中，未来[无链接、暂定直播链接]等
        # 没开始的比赛就不要打印播放链接，即使有播放链接，点进去也是空白，没有意义
        not_started = r".*from.*"
        if re.search(not_started, status):
            print(line_separator)
            continue

        # 打印比赛播放链接
        for idx, url in enumerate(urls):
            console.print(f"[bold green]source{idx+1}[/bold green] ==> {url}")
        print(line_separator)


if __name__ == "__main__":
    main()
