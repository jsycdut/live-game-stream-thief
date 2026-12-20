from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from live_stream_thief.models import Game, Phase


def test_phase_upcoming_live_ended() -> None:
    start = datetime(2026, 7, 15, 12, 0, tzinfo=ZoneInfo("UTC"))
    game = Game("NBA", "A vs B", "https://example/x", start)

    assert game.phase(start - timedelta(minutes=1)) is Phase.UPCOMING
    assert game.phase(start + timedelta(hours=1)) is Phase.LIVE
    assert game.phase(start + timedelta(hours=5)) is Phase.ENDED


def test_phase_unknown_without_start() -> None:
    game = Game("NBA", "A vs B", "https://example/x", None)
    assert game.phase() is Phase.UNKNOWN


def test_game_new_fields_default() -> None:
    g = Game("NBA", "A vs B", "https://example/x", None)
    assert g.site == ""
    assert g.live is False


def test_game_new_fields_set() -> None:
    start = datetime(2026, 7, 15, 12, 0, tzinfo=ZoneInfo("UTC"))
    g = Game(
        "NBA",
        "A vs B",
        "https://example/x",
        start,
        site="soccerstreamlinks",
        live=True,
    )
    assert g.site == "soccerstreamlinks"
    assert g.live is True
