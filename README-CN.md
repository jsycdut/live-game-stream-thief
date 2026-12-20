# live-stream-thief

[streameast](https://streameaste.cc/) 能看 NBA、NFL、F1 等直播，但广告极多。本工具从页面里抽出干净的播放链接，直接打开少受广告折磨（并非完全无广告，但比原站好很多）。

<video
		src="https://github.com/user-attachments/assets/ad3d3dde-2c26-4da6-82a3-66d64aa685c6"
		controls
		poster="https://github.com/user-attachments/assets/4775967c-9e54-433a-b26e-171f909ee815"
		width="100%"
		height="100%"
/>

## 用法

需要 [uv](https://docs.astral.sh/uv/)。

```bash
uv tool install live-stream-thief

live-stream-thief                 # 今日赛程；直播中的比赛会拉源
live-stream-thief soccer          # 按类别过滤（大小写不敏感）
live-stream-thief --live          # 只看直播窗口内
live-stream-thief --list-categories
live-stream-thief --json
live-stream-thief --all-sources   # 未开赛也拉播放地址
```

未开赛默认只打印标题与时间（点进去通常是空白）。需要预拉链接时加 `--all-sources`。

## 开发

```bash
uv sync --group dev
uv run pytest                     # 离线单测，不打真站
uv run live-stream-thief nba
```

站点改版时：先更新 `tests/fixtures/*.html`，再改 `src/live_stream_thief/parsers/` 里的选择器。

* 其他体育直播站
- [vip row](https://www.viprow.co/)
- [stream2watch](https://stream2watch.tv/basketball/)
