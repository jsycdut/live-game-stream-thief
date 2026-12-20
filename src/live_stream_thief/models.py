from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum


LIVE_WINDOW = timedelta(hours=4)


class Phase(Enum):
    UPCOMING = "upcoming"
    LIVE = "live"
    ENDED = "ended"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Game:
    category: str
    title: str
    link: str
    start_at: datetime | None
    site: str = ""
    live: bool = False

    def phase(self, now: datetime | None = None) -> Phase:
        if self.start_at is None:
            return Phase.UNKNOWN
        current = now if now is not None else datetime.now().astimezone()
        start = self.start_at
        if start.tzinfo is None:
            start = start.replace(tzinfo=current.tzinfo)
        if current.tzinfo is None:
            current = current.replace(tzinfo=start.tzinfo)
        if current < start:
            return Phase.UPCOMING
        if current < start + LIVE_WINDOW:
            return Phase.LIVE
        return Phase.ENDED

    def status_label(self, now: datetime | None = None) -> str:
        phase = self.phase(now)
        if self.start_at is None:
            return phase.value
        local = self.start_at.astimezone() if self.start_at.tzinfo else self.start_at
        when = local.strftime("%Y/%m/%d, %I:%M %p")
        if phase is Phase.LIVE:
            return f"LIVE · {when}"
        if phase is Phase.ENDED:
            return f"ended · {when}"
        return when


@dataclass
class GameWithSources:
    game: Game
    sources: list[str] = field(default_factory=list)
