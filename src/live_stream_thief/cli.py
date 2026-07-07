import sys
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

    target_category: str | None = sys.argv[1] if len(sys.argv) >= 2 else None
    for game in games:
        if target_category and target_category.lower() != game.category.lower():
            continue

        urls = game_parser.parse_livestream_sources(game.link)
        console.print(
            f"[bold yellow]{game.category}[/bold yellow] [bold cyan]{game.title}[/bold cyan] {game.status}"
        )
        for idx, url in enumerate(urls):
            console.print(f"[bold green]source{idx+1}[/bold green] ==> {url}")
        print("------------")


if __name__ == "__main__":
    main()
