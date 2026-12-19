from __future__ import annotations

from live_stream_thief.providers.base import Provider
from live_stream_thief.providers.gostreameastlinks import GoStreamEastLinksProvider
from live_stream_thief.providers.soccerstreamlinks import SoccerStreamLinksProvider

PROVIDERS: dict[str, Provider] = {
    SoccerStreamLinksProvider.name: SoccerStreamLinksProvider(),
    GoStreamEastLinksProvider.name: GoStreamEastLinksProvider(),
}


def get_provider(name: str) -> Provider:
    return PROVIDERS[name]


def available_sites() -> list[str]:
    return sorted(PROVIDERS)
