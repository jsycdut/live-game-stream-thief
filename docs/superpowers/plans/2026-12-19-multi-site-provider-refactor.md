# Multi-Site Provider Refactor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the dead istreameast.cx scraper with a strategy-pattern `Provider` layer that scrapes `soccerstreamlinks.link` and `gostreameastlinks.com`, aggregated by default with `--site` to pick one.

**Architecture:** A `providers/` package holds a `Provider` ABC (`parse_games` / `parse_sources`) and one strategy per site. `service.py` routes list-fetch and detail-parse by `game.site`, aggregates with exact-`link` dedup, and degrades gracefully when one site is down. `models.py` gains `site` and `live` fields (non-breaking defaults).

**Tech Stack:** Python ≥ 3.14, `requests`, `beautifulsoup4`, `rich`, `pytest`.

**Spec:** `docs/superpowers/specs/2026-12-19-multi-site-provider-refactor-design.md`

## Global Constraints

- Python `>=3.14` (`pyproject.toml`); runtime deps unchanged: `beautifulsoup4`, `requests`, `rich`.
- `Game` is a frozen dataclass constructed positionally in tests — new fields must carry defaults.
- `Phase` is derived from `start_at` vs now; do NOT parse display strings for status. (The new `live` flag comes from semantic HTML attrs/classes, not display text.)
- `parse_games` raises `ValueError` when the schedule container is missing; `parse_sources` returns `[]` when its container is missing.
- Offline tests only (HTML fixtures, no live network); live smoke tests gated behind `@pytest.mark.live`.
- Category is site-native (no cross-site normalization): soccerstreamlinks → league, gostreameastlinks → sport.
- Aggregation dedups by absolute `link` only; no cross-site merging.

## Review Focus

1. **One site down must not kill the run** — `fetch_all_games` skips a failed site with a warning and returns the other. Test: Task 6 `test_fetch_all_games_one_site_fails`.
2. **Both sites down → error exit** — `fetch_all_games` raises when every selected provider fails; CLI exits 2. Test: Task 6 `test_fetch_all_games_all_sites_fail_raises`.
3. **Live game with no published kickoff time still gets sources** — gostreameastlinks live cards have `start_at=None` + `live=True`, and `_should_fetch_sources` treats `live=True` as fetch-worthy. Test: Task 6 `test_attach_sources_live_flag`.
4. **Empty schedule (site up, no rows) yields `[]`, not a crash** — container present but zero match rows. Test: Task 3/4 `test_parse_games_empty_schedule`.
5. **Unknown `--site` value is rejected** — argparse `choices` rejects before any network call. Test: Task 7 `test_site_invalid_choice`.

---

### Task 1: Model — add `site` and `live` to `Game`, relocate Phase tests

**Files:**
- Modify: `src/live_stream_thief/models.py`
- Create: `tests/test_models.py`

**Interfaces:**
- Consumes: nothing new.
- Produces: `Game(category, title, link, start_at, site="", live=False)` with two new keyword-default fields; `Phase`, `Phase.UNKNOWN`, `LIVE_WINDOW`, `GameWithSources` unchanged.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_models.py` with the `Phase` cases moved verbatim from `tests/test_parsers_and_models.py` (`test_phase_upcoming_live_ended`, `test_phase_unknown_without_start`), plus:

```python
def test_game_new_fields_default():
    g = Game("NBA", "A vs B", "https://example/x", None)
    assert g.site == ""
    assert g.live is False

def test_game_new_fields_set():
    start = datetime(2026, 7, 15, 12, 0, tzinfo=ZoneInfo("UTC"))
    g = Game("NBA", "A vs B", "https://example/x", start, site="soccerstreamlinks", live=True)
    assert g.site == "soccerstreamlinks"
    assert g.live is True
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_models.py -v`
Expected: FAIL — `TypeError: Game.__init__() got an unexpected keyword argument 'site'` (the moved Phase tests pass, the two new ones fail).

- [ ] **Step 3: Add `site: str = ""` and `live: bool = False` to `Game` in `models.py`**

Append the two fields after `start_at` in the frozen dataclass; leave `Phase`, `phase()`, `status_label()`, `GameWithSources` untouched.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_models.py -v`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add src/live_stream_thief/models.py tests/test_models.py
git commit -m "add site and live fields to Game; relocate Phase tests"
```

---

### Task 2: Provider ABC

**Files:**
- Create: `src/live_stream_thief/providers/base.py`
- Create: `src/live_stream_thief/providers/__init__.py` (empty placeholder — registry lands in Task 5)
- Test: `tests/test_providers.py`

**Interfaces:**
- Consumes: `Game` from Task 1.
- Produces: `Provider` ABC with class attrs `name: str`, `base_url: str` and abstract methods `parse_games(self, html: str | BeautifulSoup) -> list[Game]` and `parse_sources(self, html: str | BeautifulSoup) -> list[str]`.

- [ ] **Step 1: Write the failing test**

```python
import pytest
from bs4 import BeautifulSoup
from live_stream_thief.models import Game
from live_stream_thief.providers.base import Provider

def test_provider_is_abstract():
    with pytest.raises(TypeError):
        Provider()  # cannot instantiate abstract

class _Concrete(Provider):
    name = "x"
    base_url = "https://x"
    def parse_games(self, html): return []
    def parse_sources(self, html): return []

def test_concrete_provider_instantiates():
    p = _Concrete()
    assert p.name == "x"
    assert p.base_url == "https://x"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_providers.py -v`
Expected: FAIL — `ModuleNotFoundError: live_stream_thief.providers`.

- [ ] **Step 3: Implement `Provider` in `src/live_stream_thief/providers/base.py`**

`Provider(ABC)` with `name: str` / `base_url: str` class attributes and two `@abstractmethod`s. `parse_games` accepts `str | BeautifulSoup` and returns `list[Game]`; `parse_sources` accepts `str | BeautifulSoup` and returns `list[str]`. Create an empty `providers/__init__.py`.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_providers.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/live_stream_thief/providers/base.py src/live_stream_thief/providers/__init__.py tests/test_providers.py
git commit -m "add Provider abstract base class"
```

---

### Task 3: soccerstreamlinks provider

**Files:**
- Create: `src/live_stream_thief/providers/soccerstreamlinks.py`
- Create: `tests/fixtures/soccerstreamlinks_list.html`
- Create: `tests/fixtures/soccerstreamlinks_detail.html`
- Test: `tests/test_soccerstreamlinks.py`

**Interfaces:**
- Consumes: `Provider` (Task 2), `Game` (Task 1).
- Produces: `SoccerStreamLinksProvider` with `name="soccerstreamlinks"`, `base_url="https://soccerstreamlinks.link"`, implementing both methods. Later tasks use `parse_games` output (games with `site="soccerstreamlinks"`) and `parse_sources`.

Selectors (pinned from live HTML): schedule container `section.matches-unified-card` (id `matchesContainer`); rows `div.match-row`; home `.team-label.home-name`, away `.team-label.away-name`; time cell `div.match-cell-time[data-kickoff-utc]` (Unix ms) and `data-current-state` (`live`/`upcoming`); watch link `a.btn-watch-stream[href]`; optional per-row `data-match-league`, else enclosing `div.league-block[data-league-name]`.

- [ ] **Step 1: Write the fixtures**

`tests/fixtures/soccerstreamlinks_list.html` — two league blocks inside one `#matchesContainer`: an "important" block (title `Important Games`) containing one `div.match-row[data-match-league="nba"]` with `data-kickoff-utc="1797638400000"` and `data-current-state="live"`, teams `Washington Wizards` / `New York Knicks`, watch href `/nba/washington-wizards-vs-new-york-knicks/espn-401910135`; and a `div.league-block[data-league-name="serie a"]` (title `Serie A`) containing one row with no `data-match-league`, `data-kickoff-utc="1797615000000"`, `data-current-state="upcoming"`, teams `Frosinone` / `Lazio`, href `/serie-a/frosinone-vs-lazio/espn-401875016`.

`tests/fixtures/soccerstreamlinks_detail.html` — `table.streamers-data-table` with two `tr.stream-data-row` rows carrying `data-href="https://watchsports.online/17176/0/nba%20new/12"` and `data-href="https://premium-tv.lol/12219/0/nba/2"`.

- [ ] **Step 2: Write the failing tests**

```python
from datetime import datetime
from pathlib import Path
import pytest
from live_stream_thief.providers.soccerstreamlinks import SoccerStreamLinksProvider

FIXTURES = Path(__file__).parent / "fixtures"
def _read(n): return (FIXTURES / n).read_text(encoding="utf-8")

PROVIDER = SoccerStreamLinksProvider()

def test_parse_games():
    games = PROVIDER.parse_games(_read("soccerstreamlinks_list.html"))
    assert len(games) == 2
    assert games[0].category == "NBA"                 # important block → row data-match-league
    assert games[0].title == "Washington Wizards vs New York Knicks"
    assert games[0].link == "https://soccerstreamlinks.link/nba/washington-wizards-vs-new-york-knicks/espn-401910135"
    assert games[0].start_at is not None and games[0].start_at.tzinfo is not None
    assert games[0].live is True                      # data-current-state="live"
    assert games[0].site == "soccerstreamlinks"
    assert games[1].category == "Serie A"             # block data-league-name, title-cased
    assert games[1].live is False                     # data-current-state="upcoming"

def test_parse_games_missing_container_raises():
    with pytest.raises(ValueError):
        PROVIDER.parse_games("<html><body></body></html>")

def test_parse_games_empty_schedule():
    html = '<section class="matches-unified-card" id="matchesContainer"></section>'
    assert PROVIDER.parse_games(html) == []

def test_parse_sources():
    urls = PROVIDER.parse_sources(_read("soccerstreamlinks_detail.html"))
    assert urls == [
        "https://watchsports.online/17176/0/nba%20new/12",
        "https://premium-tv.lol/12219/0/nba/2",
    ]

def test_parse_sources_empty():
    assert PROVIDER.parse_sources("<html><body></body></html>") == []
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `uv run pytest tests/test_soccerstreamlinks.py -v`
Expected: FAIL — `ModuleNotFoundError: live_stream_thief.providers.soccerstreamlinks`.

- [ ] **Step 4: Implement `SoccerStreamLinksProvider` in `src/live_stream_thief/providers/soccerstreamlinks.py`**

Selectors as module-level constants (follow `parsers/list.py`'s habit). `parse_games`: find `#matchesContainer`, raise `ValueError` if absent; iterate `div.match-row`; build title as `f"{home} vs {away}"`; category = normalized `data-match-league` if present else normalized enclosing `div.league-block`'s `data-league-name`; `_normalize_category(slug)` uppercases `{nba,nfl,nhl,mls,ufc,f1,ncaaf,ncaab,wwe,mma}` and title-cases otherwise; link = `base_url.rstrip("/") + href`; start_at from `data-kickoff-utc` ms via `datetime.fromtimestamp(int(ms)/1000).astimezone()`; `live = data-current-state == "live"`. `parse_sources`: return every `tr.stream-data-row[data-href]`'s `data-href`; `[]` when no table.

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_soccerstreamlinks.py -v`
Expected: PASS (5 tests).

- [ ] **Step 6: Commit**

```bash
git add src/live_stream_thief/providers/soccerstreamlinks.py tests/fixtures/soccerstreamlinks_list.html tests/fixtures/soccerstreamlinks_detail.html tests/test_soccerstreamlinks.py
git commit -m "add soccerstreamlinks provider"
```

---

### Task 4: gostreameastlinks provider

**Files:**
- Create: `src/live_stream_thief/providers/gostreameastlinks.py`
- Create: `tests/fixtures/gostreameastlinks_list.html`
- Create: `tests/fixtures/gostreameastlinks_detail.html`
- Test: `tests/test_gostreameastlinks.py`

**Interfaces:**
- Consumes: `Provider` (Task 2), `Game` (Task 1).
- Produces: `GoStreamEastLinksProvider` with `name="gostreameastlinks"`, `base_url="https://gostreameastlinks.com"`. Games carry `site="gostreameastlinks"`.

Selectors (from live HTML): schedule container `section#schedule`; cards `a.event-card`; category `.league-name > span` (sport); title `.team-home > strong` + `.team-away > strong`; link `a.event-card[href]`; kickoff `time[datetime]` (ISO with offset); live = card has class `live-card`.

- [ ] **Step 1: Write the fixtures**

`tests/fixtures/gostreameastlinks_list.html` — one `section#schedule` containing one `section.event-group#sport-soccer` with an `ul.event-list` holding two `li`/`a.event-card`: card 1 `class="event-card live-card"` href `/event/2635024-n-mes-olympique-vs-cannes`, `.league-name > strong`=`Coupe de France`, `.league-name > span`=`Soccer`, teams `Nîmes Olympique` / `Cannes`, `event-meta` containing `<span class="match-live">LIVE</span>` and **no** `<time>`; card 2 `class="event-card"` href `/event/2653231-abc-vs-retr`, teams `ABC` / `Retrô`, `event-meta` containing `<time datetime="2026-12-18T07:00:00-05:00">`.

`tests/fixtures/gostreameastlinks_detail.html` — `div.player[data-player]` with `data-source='{"kind":"live","format":"embed","url":"https://sportsframe.me/football/nimes-vs-as-cannes-stream-1"}'`.

- [ ] **Step 2: Write the failing tests**

```python
from datetime import datetime
from pathlib import Path
import pytest
from live_stream_thief.providers.gostreameastlinks import GoStreamEastLinksProvider

FIXTURES = Path(__file__).parent / "fixtures"
def _read(n): return (FIXTURES / n).read_text(encoding="utf-8")

PROVIDER = GoStreamEastLinksProvider()

def test_parse_games():
    games = PROVIDER.parse_games(_read("gostreameastlinks_list.html"))
    assert len(games) == 2
    assert games[0].category == "Soccer"
    assert games[0].title == "Nîmes Olympique vs Cannes"
    assert games[0].link == "https://gostreameastlinks.com/event/2635024-n-mes-olympique-vs-cannes"
    assert games[0].live is True                      # live-card
    assert games[0].start_at is None                  # live card has no <time>
    assert games[0].site == "gostreameastlinks"
    assert games[1].live is False
    assert games[1].start_at == datetime.fromisoformat("2026-12-18T07:00:00-05:00")

def test_parse_games_missing_container_raises():
    with pytest.raises(ValueError):
        PROVIDER.parse_games("<html><body></body></html>")

def test_parse_games_empty_schedule():
    html = '<section id="schedule" class="schedule"></section>'
    assert PROVIDER.parse_games(html) == []

def test_parse_sources():
    urls = PROVIDER.parse_sources(_read("gostreameastlinks_detail.html"))
    assert urls == ["https://sportsframe.me/football/nimes-vs-as-cannes-stream-1"]

def test_parse_sources_empty():
    assert PROVIDER.parse_sources("<html><body></body></html>") == []
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `uv run pytest tests/test_gostreameastlinks.py -v`
Expected: FAIL — `ModuleNotFoundError: live_stream_thief.providers.gostreameastlinks`.

- [ ] **Step 4: Implement `GoStreamEastLinksProvider` in `src/live_stream_thief/providers/gostreameastlinks.py`**

`parse_games`: find `section#schedule`, raise `ValueError` if absent; iterate `a.event-card`; category from `.league-name > span`; title `f"{home} vs {away}"` from `.team-home > strong` / `.team-away > strong`; link absolute from `href`; start_at from `time[datetime]` via `datetime.fromisoformat(...)` when present else `None`; `live = "live-card" in card["class"]`. `parse_sources`: find `div[data-player][data-source]`, `json.loads(data-source)["url"]`; `[]` when absent or no `url`.

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_gostreameastlinks.py -v`
Expected: PASS (5 tests).

- [ ] **Step 6: Commit**

```bash
git add src/live_stream_thief/providers/gostreameastlinks.py tests/fixtures/gostreameastlinks_list.html tests/fixtures/gostreameastlinks_detail.html tests/test_gostreameastlinks.py
git commit -m "add gostreameastlinks provider"
```

---

### Task 5: Provider registry

**Files:**
- Modify: `src/live_stream_thief/providers/__init__.py`
- Test: `tests/test_providers_registry.py`

**Interfaces:**
- Consumes: `SoccerStreamLinksProvider`, `GoStreamEastLinksProvider` (Tasks 3/4).
- Produces: `PROVIDERS: dict[str, Provider]`, `get_provider(name: str) -> Provider` (raises `KeyError` for unknown), `available_sites() -> list[str]` (sorted).

- [ ] **Step 1: Write the failing tests**

```python
import pytest
from live_stream_thief.providers import PROVIDERS, available_sites, get_provider
from live_stream_thief.providers.soccerstreamlinks import SoccerStreamLinksProvider
from live_stream_thief.providers.gostreameastlinks import GoStreamEastLinksProvider

def test_available_sites_sorted():
    assert available_sites() == ["gostreameastlinks", "soccerstreamlinks"]

def test_get_provider():
    assert isinstance(get_provider("soccerstreamlinks"), SoccerStreamLinksProvider)
    assert isinstance(get_provider("gostreameastlinks"), GoStreamEastLinksProvider)

def test_get_provider_unknown_raises():
    with pytest.raises(KeyError):
        get_provider("nope")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_providers_registry.py -v`
Expected: FAIL — `ImportError: cannot import name 'get_provider'`.

- [ ] **Step 3: Implement the registry in `src/live_stream_thief/providers/__init__.py`**

Build `PROVIDERS` dict keyed by provider `name` (instantiate once); `get_provider(name)` returns `PROVIDERS[name]`; `available_sites()` returns `sorted(PROVIDERS)`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_providers_registry.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/live_stream_thief/providers/__init__.py tests/test_providers_registry.py
git commit -m "add provider registry"
```

---

### Task 6: Service rewrite (aggregate, dedup, fail-isolate, route by site)

**Files:**
- Modify: `src/live_stream_thief/service.py`
- Modify: `tests/test_service.py`

**Interfaces:**
- Consumes: `PROVIDERS` / `get_provider` (Task 5), `Game`/`Phase`/`GameWithSources` (Task 1), `fetch_html` (unchanged in `client.py`).
- Produces:
  - `fetch_games_for(provider: Provider, *, session=None) -> list[Game]`
  - `fetch_all_games(*, site: str | None = None, session=None) -> list[Game]` — dedups by `link`, warns-and-skips on per-site failure, raises `RuntimeError` if every selected provider fails.
  - `list_games(category=None, *, site=None, session=None) -> list[Game]`
  - `list_categories(*, site=None, session=None) -> list[str]`
  - `attach_sources(games, *, live_only=False, all_sources=False, now=None, workers=DEFAULT_WORKERS, session=None) -> list[GameWithSources]`
  - `_should_fetch_sources(game, *, all_sources, now) -> bool` (True if `all_sources` or `game.live` or `phase is LIVE`).

- [ ] **Step 1: Rewrite `tests/test_service.py`** (replace istreameast tests entirely) with these cases:

`test_list_games_and_categories`: patch `service.fetch_html` to return each site's list fixture by URL; assert `list_games()` has 4 games, `list_categories()` == `["NBA", "Serie A", "Soccer"]`, and `list_games("soccer")` returns the 2 Soccer games.

`test_list_games_site_filter`: `list_games(site="soccerstreamlinks")` fetches only that site (assert the other site's URL never requested).

`test_fetch_all_games_dedup_by_link`: two providers return a game with the same absolute `link`; assert it appears once.

`test_fetch_all_games_one_site_fails`: patch `fetch_html` to raise for the gostreameastlinks URL, return fixture for the other; assert `fetch_all_games()` returns soccerstreamlinks games and emits a `logging` warning (use `caplog`).

`test_fetch_all_games_all_sites_fail_raises`: patch `fetch_html` to always raise; `pytest.raises(RuntimeError)`.

`test_attach_sources_live_flag`: a game with `start_at=None, live=True, site="gostreameastlinks"` gets sources fetched (default, no `--all-sources`).

`test_attach_sources_routes_by_site`: one soccerstreamlinks game (2 sources) + one gostreameastlinks game (1 source), both live; assert correct source counts per game.

`test_attach_sources_unknown_site_skips`: a game with `site="unknown"` gets `sources == []` and no exception.

Keep the existing `attach_sources` behaviors (live-only filter, `--all-sources`) as two more cases adapted to pass `site=`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_service.py -v`
Expected: FAIL — `ImportError`/`AttributeError` (old names `fetch_games`/`GAME_RELEASE_PAGE` gone).

- [ ] **Step 3: Rewrite `src/live_stream_thief/service.py`**

Drop `GAME_RELEASE_PAGE` and the `parsers` imports; import `fetch_html` and the registry. Implement the interfaces above. `_select_providers(site)` returns `[get_provider(site)]` when `site` given else `list(PROVIDERS.values())`. `fetch_all_games` uses `logging.getLogger(__name__).warning("site %s failed: %s", name, exc)` per failure and raises `RuntimeError` only when `failures` covers all selected providers. `attach_sources._load(game)` looks up `PROVIDERS.get(game.site)`; unknown/empty site → `(game.link, [])`. Preserve `ThreadPoolExecutor` concurrency and `DEFAULT_WORKERS = 8`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_service.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/live_stream_thief/service.py tests/test_service.py
git commit -m "rewrite service around provider registry with fail isolation"
```

---

### Task 7: CLI + render (site selection and display)

**Files:**
- Modify: `src/live_stream_thief/cli.py`
- Modify: `src/live_stream_thief/render.py`
- Modify: `tests/test_cli.py`

**Interfaces:**
- Consumes: `service.list_games(category, site=...)`, `service.list_categories(site=...)`, `service.attach_sources(...)`, `available_sites()` (Task 5).
- Produces: `build_parser()` with `--site` (`choices=available_sites()`) and `--list-sites`; `main(argv)`.

- [ ] **Step 1: Write the failing tests** (update `tests/test_cli.py`)

```python
def test_list_sites(monkeypatch, capsys):
    assert cli.main(["--list-sites"]) == 0
    out = capsys.readouterr().out
    assert "soccerstreamlinks" in out and "gostreameastlinks" in out

def test_site_invalid_choice():
    with pytest.raises(SystemExit):
        cli.main(["--site", "nope"])

def test_site_forwarded(monkeypatch):
    seen = {}
    monkeypatch.setattr(cli.service, "list_games", lambda category=None, site=None: seen.update(site=site) or [])
    monkeypatch.setattr(cli.service, "attach_sources", lambda games, **kw: [])
    cli.main(["--site", "soccerstreamlinks"])
    assert seen["site"] == "soccerstreamlinks"
```

Update the existing `test_list_categories_cli`, `test_json_output`, `test_no_games_returns_1` monkeypatches to `lambda site=None: ...` / `lambda category=None, site=None: ...` signatures, and assert JSON now contains `"site": "soccerstreamlinks"` and `"live"`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_cli.py -v`
Expected: FAIL — `--list-sites`/`--site` unknown args; `SystemExit` from unrecognized args.

- [ ] **Step 3: Implement `cli.py` and `render.py` changes**

`cli.py`: add `--site` (`choices=available_sites()`) and `--list-sites`; drop `from live_stream_thief.client import GAME_RELEASE_PAGE`; handle `--list-sites` before `--list-categories`; pass `site=args.site` to `list_games`/`list_categories`; generalize the "no games" message (no `GAME_RELEASE_PAGE` reference). Update `prog`/`description` to generic wording.

`render.py`: text line becomes `category [site] title status` — e.g. `out.print(f"[bold yellow]{game.category}[/bold yellow] [dim]{game.site}[/dim] [bold cyan]{game.title}[/bold cyan] [bold white]{game.status_label(now)}[/bold white]")`; add `"site": game.site` and `"live": game.live` to `_to_json`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_cli.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/live_stream_thief/cli.py src/live_stream_thief/render.py tests/test_cli.py
git commit -m "add --site/--list-sites and site/live in output"
```

---

### Task 8: Remove istreameast parser + client cleanup + docs

**Files:**
- Delete: `src/live_stream_thief/parsers/list.py`, `src/live_stream_thief/parsers/detail.py`, `src/live_stream_thief/parsers/__init__.py`
- Delete: `tests/test_parsers_and_models.py`
- Delete: `tests/fixtures/events_list.html`, `tests/fixtures/events_list_missing.html`, `tests/fixtures/game_detail.html`, `tests/fixtures/game_detail_empty.html`
- Modify: `src/live_stream_thief/client.py` (remove `BASE_URL`, `GAME_RELEASE_PAGE`)
- Modify: `src/live_stream_thief/__init__.py` (docstring — drop istreameast.cx)

**Interfaces:**
- Consumes: nothing new.
- Produces: `client.py` exposes only `DEFAULT_TIMEOUT`, `HEADERS`, `fetch_html`, `soup_for_url`.

- [ ] **Step 1: Delete the dead files and clean `client.py`**

`git rm` the parsers package, `test_parsers_and_models.py`, and the four istreameast fixtures. In `client.py`, remove the `BASE_URL` and `GAME_RELEASE_PAGE` lines (keep `_get_accept_language`, `HEADERS`, `DEFAULT_TIMEOUT`, `fetch_html`, `soup_for_url`). Update `__init__.py` docstring.

- [ ] **Step 2: Run the full suite**

Run: `uv run pytest`
Expected: PASS — all provider/model/service/cli tests green; nothing imports the deleted modules.

- [ ] **Step 3: Commit**

```bash
git add -A
git commit -m "remove istreameast parser and client base_url coupling"
```

---

## Self-Review Notes

- Spec coverage: every design-doc decision maps to a task — provider ABC (T2), two strategies (T3/T4), registry (T5), aggregation + `link`-dedup + fail isolation (T6), `--site`/`--list-sites` (T7), native categories (T3/T4 fixtures), `site`/`live` model fields (T1), deletion of istreameast (T8).
- `live` field: added beyond the spec's explicit "Phase from start_at" rule because gostreameastlinks publishes no kickoff time for live cards — without it, live games would never fetch sources by default. This is the one deviation; it serves the spec's "直播中的比赛并发拉取源" goal.
- Types consistent across tasks: `Game.site`, `Game.live`, `Provider.name`, `parse_games`/`parse_sources` signatures, `get_provider`/`available_sites`, `fetch_all_games`/`list_games(site=)`/`list_categories(site=)`/`attach_sources` all match the Interfaces blocks.
