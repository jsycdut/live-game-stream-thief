# 多站点直播源抓取：Provider 策略重构

## intent 与 why

上游站点 `istreameast.cx` 已失效。这类「直播流信息发布页」生命周期短、常被封、常换域名/接口。目标是把工具改造成：

1. 支持两个新站：`soccerstreamlinks.link` 与 `gostreameastlinks.com`；
2. 抽象出一层通用接口（Provider），不同域名用策略模式实现；
3. 以后站点被封/换域名时，只改一个 `base_url` 或新增一个策略文件，核心抓取/渲染逻辑不动。

输出保持「类别 → 比赛 → 直播链接」三级，命令行行为与现状尽量兼容。

## goals

- `uv run live-stream-thief` 默认聚合两个站、去重后输出今日赛程，直播中的比赛并发拉取源链接。
- `--site soccerstreamlinks` / `--site gostreameastlinks` 只看单站；新增 `--list-sites`。
- 类别过滤（`nba` / `soccer` 等）继续可用；类别用**站点原生口径**（不跨站统一）。
- `--live`、`--all-sources`、`--json`、`--list-categories` 行为保持。
- 离线单测继续通过（HTML fixtures，不打真站）。

## non-goals

- 不做播放、不去广告、不代理流（与现状一致：只提取「干净」的流链接）。
- 不做持久化/定时任务/通知。
- 不引入 Selenium / Playwright（两个站点都是服务端渲染或 Astro 静态输出，`requests` + `BeautifulSoup` 即可拿到 HTML）。

## anti-goals（这样做就算失败）

- 为了「统一」强行把两站的类别映射成一套名字——用户已明确不要，类别保留原生口径。
- 把两个站的选择器写死进 `service.py`/`cli.py`，导致加站要改核心。
- 破坏现有 `Game` / `Phase` 的语义（`Phase` 由 `start_at` 推导，不解析展示字符串）。

## constraints

- Python ≥ 3.14（`pyproject.toml` 已定）。
- 依赖不变：`requests`、`beautifulsoup4`、`rich`。
- 现有 `models.py` 的 `Game` 是 `frozen` dataclass，被测试直接以 4 个位置参数构造。新增字段必须带默认值，避免破坏现有调用。
- 现有 `service.py` / `cli.py` 的公开函数签名被测试 monkeypatch，改动需同步更新测试。

## approaches（考虑过的方案）

1. **Provider 抽象基类 + 每站一个策略（采用）**
   `providers/base.py` 定义 `Provider`（`name` / `base_url` / `parse_games(html)` / `parse_sources(html)`），`soccerstreamlinks.py` 与 `gostreameastlinks.py` 各实现一份，`providers/__init__.py` 维护注册表。`service.py` 按 `game.site` 查表路由详情解析。换域名改常量，加站加一个文件。
   - 优点：直接命中「策略模式」诉求；核心逻辑零改动；测试可按 provider 独立覆盖。
   - 缺点：比「单文件改选择器」多一层抽象。

2. **保留现有 `parsers/` 结构，只按站切分选择器**
   即 `parsers/list.py` / `parsers/detail.py` 里按 `base_url` if/else 分支选择器。
   - 缺点：加站要在核心解析函数里继续堆 if/else，正是用户想避免的；被否。

3. **声明式选择器配置（每个站一个 JSON/dict 配置）**
   - 优点：最省代码。
   - 缺点：两站结构差异大（一个从 `data-href` 取源、一个从 JSON `data-source` 取源；一个一场多源、一个一场一源），纯配置表达力不够，最终还是得写解析逻辑；被否。

## 已拍板（用户决定）

- **多站点行为**：默认聚合两站合并输出；`--site <name>` 只看单站。
- **去重语义**：按 `link` 精确去重，**不做跨站合并**。同一场比赛若两站都出现，各自显示一条（带 `site` 标签）。聚合时去重 key = 绝对 `link`，两站域名/路径不同故实际上只防同站内重复。
- **旧解析器去留**：删除 `parsers/list.py`、`parsers/detail.py` 及 istreameast 专属 fixtures 与解析测试；`models.py` 的 `Game`/`Phase` 及其测试保留（`Phase` 相关用例搬迁到新的 models 测试文件）。
- **类别粒度**：站点原生口径，不统一。
  - `soccerstreamlinks.link`：类别 = 联赛（`Serie A` / `Bundesliga` / `NBA` / `NHL` / `MLS` / `NCAAF` …）。
  - `gostreameastlinks.com`：类别 = 运动（`Soccer` / `Basketball` / `NFL` / `Rugby` / `Baseball` / `Ice Hockey` / `MMA` / `Boxing` / `F1` / `MotoGP` / `Cricket` / `WWE` / `Tennis`）。

## 站点结构（实测抓取所得）

### soccerstreamlinks.link（Astro 静态站）

首页：

- 联赛分块 `div.league-block[data-league-name]`；块标题 `h2.league-block-title`。
- 每场一行 `div.match-row`；「Important Games」块的行带 `data-match-league`（值如 `nba`），其余块靠块级 `data-league-name`。
- 队名 `.team-label.home-name` / `.team-label.away-name`。
- 时间：`div.match-cell-time[data-kickoff-utc]`（Unix 毫秒），`data-current-state` ∈ `live`/`upcoming`。
- 跳转 `a.btn-watch-stream[href]` → `/nba/<slug>/espn-<id>`。

详情页：

- `table.streamers-data-table`，每行 `tr.stream-data-row[data-href]`，`data-href` 即直播链接（一场多个源，实测 2 个）。

### gostreameastlinks.com（服务端渲染）

首页：

- 按运动分组 `section.event-group.sport-group[id="sport-<slug>"]`，标题 `h3` 为运动名。
- 事件 `a.event-card[href]` → `/event/<id>-<slug>`。
- 运动名：`.league-name > span`（如 `Soccer`）；联赛名：`.league-name > strong`（如 `Coupe de France`）。
- 队名 `.team-home > strong` / `.team-away > strong`。
- 时间：`time[datetime]`（ISO 带时区偏移）。
- 直播态：卡片 `.live-card` / `.match-live`。

详情页：

- `div.player[data-player][data-source]`，`data-source` 是 JSON 字符串，`url` 字段即直播链接（一场一个源，实测 1 个）。

## 设计（采用的方案展开）

新增包 `src/live_stream_thief/providers/`：

```
providers/__init__.py        # Registry: PROVIDERS dict + get_provider(name) + available_sites()
providers/base.py            # Provider ABC
providers/soccerstreamlinks.py
providers/gostreameastlinks.py
```

`Provider` 接口：

```python
class Provider(ABC):
    name: str            # 注册表 key，如 "soccerstreamlinks"
    base_url: str        # 换域名时只改这里（或读 env）

    @abstractmethod
    def parse_games(self, html: str | BeautifulSoup) -> list[Game]: ...

    @abstractmethod
    def parse_sources(self, html: str | BeautifulSoup) -> list[str]: ...
```

各 provider 文件顶部保留选择器常量（沿用 `parsers/list.py` 的既有习惯，便于站点改版时定位）。缺失容器时 `parse_games` 抛 `ValueError`、`parse_sources` 返回 `[]`（沿用现状语义）。

### 模型改动

`Game` 增加 `site: str = ""`（默认空串，非破坏）：记录来源 provider 的 `name`，用于：

- `service.py` 按 `game.site` 查 provider 路由详情解析；
- 聚合输出/JSON 里标识来源。

`Phase` 推导逻辑、`status_label`、`GameWithSources` 不变。

**空 `site` 路由（我的决定）**：所有 provider 产出的 `Game` 一律带上 `site`。`attach_sources` 路由时若遇到 `game.site` 为空或未知，跳过拉源（`sources=[]`），不抛异常；现有测试中手工构造的 `Game` 会补上 `site` 参数。

### 类别解析（我的实现决定，可在评审时提出异议）

- `soccerstreamlinks`：优先用行 `data-match-league`（Important 块里是 `nba`），否则用所在块 `data-league-name`，再统一规范化大小写（`serie a`→`Serie A`，`nba`→`NBA`）。`Important Games` 块的行因此归到 `NBA` 而不是 `Important Games`。
- `gostreameastlinks`：类别 = 运动名（`Soccer` 等）。联赛名（`Coupe de France` 等）作为次要信息暂不单独建模，后续需要再加字段。
- `--list-categories` 仍从当日赛程里推导去重（沿用现状），不额外解析 nav。

### service 改动

- `fetch_games` 拆成：`fetch_games_for(provider)`，再由 `fetch_all_games()` 聚合两站、按绝对 `link` 精确去重（不跨站合并）。
- **失败隔离（我的决定）**：`fetch_all_games()` 对每个站单独 try/except——单站抓取或解析失败时降级为「跳过该站 + 向 stderr 打警告」，另一站继续；两站都失败才让 CLI 报错退出 2。这契合「站点常被封」的前提，不让一个挂掉的站拖垮整个工具。
- `list_games(category, site=None)`：`site` 参数控制单站/全部。
- `attach_sources`：`_load` 内按 `game.site` 取 provider 的 `parse_sources`。
- 并发逻辑、`Phase` 过滤、`--all-sources` 语义不变。

### cli 改动

- 新增 `--site`（可选，值取 `available_sites()`）、`--list-sites`。
- 描述文案去掉写死的 istreameast，改成通用「体育直播源提取」。

### client 改动

- `BASE_URL` / `GAME_RELEASE_PAGE` 不再是全局唯一；`fetch_html` / `HEADERS` 保留为通用 HTTP 工具（与站点解耦）。
- `base_url` 下沉到每个 provider；可选支持环境变量覆盖（换域名不改代码）。环境变量名如 `LIVE_STREAM_THIEF_<NAME>_URL`。

### 测试与 fixtures

- 删除 istreameast 专属 fixtures（`events_list*.html`、`game_detail*.html`）与 `test_parsers_and_models.py` 中针对 istreameast 解析器的用例；`Phase` 相关用例搬迁到新 models 测试文件。
- 新增 fixtures：`soccerstreamlinks_list.html`、`soccerstreamlinks_detail.html`、`gostreameastlinks_list.html`、`gostreameastlinks_detail.html`（用实测 HTML 截取真实片段）。
- 新增 provider 单测：列表解析、源解析、缺失容器、类别归属。
- 更新 `test_service.py` / `test_cli.py`：适配聚合、`--site`、失败隔离；手工构造的 `Game` 补 `site`。
- 保留 `@pytest.mark.live` 冒烟测试（打真站，默认不跑）。

## 留给 builder 的部分

- 具体选择器写法、常量命名、`parse_games`/`parse_sources` 内部实现细节。
- 聚合后的排序规则（沿用现有按 category + start_at 排序）。
- 环境变量覆盖的命名与读取细节（保持最小实现）。
- fixtures 具体截取内容。
