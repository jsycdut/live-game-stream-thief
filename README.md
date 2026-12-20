# live-stream-thief
- [中文用户请看这里](./README-CN.md)

<video
		src="https://github.com/user-attachments/assets/ad3d3dde-2c26-4da6-82a3-66d64aa685c6"
		controls
		poster="https://github.com/jsycdut/photos/blob/master/cr7.png?raw=true"
		width="100%"
		height="100%"
/>

[StreamEast](https://streameaste.cc/) is great — NBA, MLB, F1 and more — but the ads are brutal. This CLI pulls the plain livestream URLs out of the page so you can open them directly.

NOTICE: parsed URLs may still show a one-time ad on first play.

## usage

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv tool install live-stream-thief

live-stream-thief                 # today's games; fetch sources for live ones
live-stream-thief soccer          # filter by category (case-insensitive)
live-stream-thief --live          # live window only
live-stream-thief --list-categories
live-stream-thief --json
live-stream-thief --all-sources   # also fetch URLs for upcoming games
```

Example:

```text
NBA Lakers vs Celtics LIVE · 2026/07/15, 08:00 PM
source1 ==> https://embed.st/embed/admin/ppv-lakers-vs-celtics/1
source2 ==> https://embed.st/embed/admin/ppv-lakers-vs-celtics/3
------------
MLB Yankees vs Red Sox 2026/07/15, 07:00 PM
------------
```

Upcoming games are listed without sources by default (opening them early is usually blank). Use `--all-sources` if you want those URLs anyway.

## develop

```bash
uv sync --group dev
uv run pytest          # offline unit tests (HTML fixtures, no live site)
uv run live-stream-thief nba
```

When the upstream site redesigns, update `tests/fixtures/*.html` first, then fix selectors in `src/live_stream_thief/parsers/`.

* other free game live websites
- [vip row](https://www.viprow.co/)
- [stream2watch](https://stream2watch.tv/basketball/)
