# live-stream-thief
[streameast](https://streameaste.cc/)是一个可以观看众多赛事的直播网站，包括NBA、NFL、F1等赛事，你只要打开过这个网站就会发现，它的广告太多了，几乎你任何一次点击，都必须承受新的广告页的折磨，当然作为一个免费的网站我是理解这样的做法的，但是我的脑子实在是被这无休止的广告给折磨得够呛。

live-stream-thief只是简单的把播放链接从网页中剥离出来，直接去到单纯的播放页，少受一点广告的折磨（并非一条广告都没有，但是比起streameast而言我只能说是几乎没有了）

<video
		src="https://github.com/user-attachments/assets/ad3d3dde-2c26-4da6-82a3-66d64aa685c6"
		controls
		poster="https://github.com/user-attachments/assets/4775967c-9e54-433a-b26e-171f909ee815"
		width="100%"
		height="100%"
/>
# 用法
你需要[uv](https://docs.astral.sh/uv/)来运行这个项目，或者安装可执行包。
```bash
➜  ~ 使用uv安装 live-stream-thief
➜  ~ uv tool install live-stream-thief
.......
Installed 1 executable: live-stream-thief
➜  ~ # 过滤比赛类别, soccer nba f1 wwe ....
➜  ~ live-stream-thief soccer
Soccer Lincoln Red Imps vs Inter Club d'Escaldes 12 hours from now
------------
Soccer Ararat-Armenia vs Riga FC 12 hours from now
------------
Soccer Kauno Žalgiris vs Drita 12 hours from now
------------
Soccer Sabah Baku vs The New Saints 12 hours from now
------------
Soccer Argentina vs Egypt 12 hours from now
source1 ==> https://embed.st/embed/admin/ppv-argentina-vs-egypt/1
source2 ==> https://embed.st/embed/admin/ppv-argentina-vs-egypt/3
source3 ==> https://embed.st/embed/admin/ppv-argentina-vs-egypt/5
source4 ==> https://embed.st/embed/golf/23585/1


➜  ~ # 或者直接看所有可观看比赛
➜  ~ live-stream-thief 
WNBA New York Liberty vs Dallas Wings 20 hours from now
source1 ==> https://embed.st/embed/admin/ppv-dallas-wings-vs-new-york-liberty/1
------------
WNBA Phoenix Mercury vs Chicago Sky 22 hours from now
source1 ==> https://embed.st/embed/admin/ppv-chicago-sky-vs-phoenix-mercury/1
------------
Soccer Víkingur Reykjavík vs Győri ETO 15 hours from now
------------
Soccer Switzerland vs Colombia 16 hours from now
source1 ==> https://embed.st/embed/admin/ppv-switzerland-vs-colombia/1
source2 ==> https://embed.st/embed/admin/ppv-switzerland-vs-colombia/3
source3 ==> https://embed.st/embed/admin/ppv-switzerland-vs-colombia/5
source4 ==> https://embed.st/embed/golf/23586/1
------------
MLB Baltimore Orioles vs Chicago Cubs 1 day from now
source1 ==> https://embed.st/embed/admin/ppv-chicago-cubs-vs-baltimore-orioles/1
source2 ==> https://embed.st/embed/golf/23621/1
------------
MLB Pittsburgh Pirates vs Atlanta Braves 1 day from now
source1 ==> https://embed.st/embed/admin/ppv-atlanta-braves-vs-pittsburgh-pirates/1
source2 ==> https://embed.st/embed/golf/23623/1
------------
MLB Tampa Bay Rays vs New York Yankees 1 day from now
source1 ==> https://embed.st/embed/admin/ppv-new-york-yankees-vs-tampa-bay-rays/1
source2 ==> https://embed.st/embed/golf/23624/1
```
* 其他可以看体育直播的地方
- [vip row](https://www.viprow.co/)
- [stream2watch](https://stream2watch.tv/basketball/)
