from __future__ import annotations

import pytest

from live_stream_thief.providers import PROVIDERS, available_sites, get_provider
from live_stream_thief.providers.gostreameastlinks import GoStreamEastLinksProvider
from live_stream_thief.providers.soccerstreamlinks import SoccerStreamLinksProvider


def test_available_sites_sorted() -> None:
    assert available_sites() == ["gostreameastlinks", "soccerstreamlinks"]


def test_get_provider() -> None:
    assert isinstance(get_provider("soccerstreamlinks"), SoccerStreamLinksProvider)
    assert isinstance(get_provider("gostreameastlinks"), GoStreamEastLinksProvider)
    assert PROVIDERS["soccerstreamlinks"] is get_provider("soccerstreamlinks")


def test_get_provider_unknown_raises() -> None:
    with pytest.raises(KeyError):
        get_provider("nope")
