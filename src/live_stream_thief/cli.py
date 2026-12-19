from __future__ import annotations

import argparse
import sys

from rich.console import Console

from live_stream_thief import service
from live_stream_thief.client import GAME_RELEASE_PAGE
from live_stream_thief.render import render_categories, render_games


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="live-stream-thief",
        description="Extract clean livestream URLs from istreameast.cx",
    )
    parser.add_argument(
        "category",
        nargs="?",
        help="Filter by league/category (case-insensitive), e.g. nba, mlb, soccer",
    )
    parser.add_argument(
        "--list-categories",
        action="store_true",
        help="Print leagues present in today's schedule and exit",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Only show games in the live window",
    )
    parser.add_argument(
        "--all-sources",
        action="store_true",
        help="Fetch stream URLs for every game (including upcoming)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    console = Console(stderr=True)

    try:
        if args.list_categories:
            categories = service.list_categories()
            render_categories(categories, console=Console())
            return 0

        games = service.list_games(args.category)
        if not games:
            if args.category:
                console.print(f"没有找到类别为 {args.category!r} 的比赛")
            else:
                console.print(
                    f"在 {GAME_RELEASE_PAGE} 中没有解析到比赛信息，"
                    "今日大概率无比赛，打开网页核实下"
                )
            return 1

        items = service.attach_sources(
            games,
            live_only=args.live,
            all_sources=args.all_sources,
        )
        render_games(items, as_json=args.json)
        return 0
    except Exception as exc:
        console.print(f"[bold red]错误:[/bold red] {exc}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
