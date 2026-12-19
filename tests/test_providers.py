from __future__ import annotations

import pytest

from live_stream_thief.providers.base import Provider


def test_provider_is_abstract() -> None:
    with pytest.raises(TypeError):
        Provider()


class _Concrete(Provider):
    name = "x"
    base_url = "https://x"

    def parse_games(self, html):
        return []

    def parse_sources(self, html):
        return []


def test_concrete_provider_instantiates() -> None:
    p = _Concrete()
    assert p.name == "x"
    assert p.base_url == "https://x"
