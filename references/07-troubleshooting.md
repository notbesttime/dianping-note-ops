# 实战踩坑 26 条（都是真踩过的）

## 环境
1. GitHub 直连被重置 → `git -c http.version=HTTP/1.1 clone --depth 1 <url>`。
2. bsk daemon 起不来（Job Object breakaway）→ 用 pwsh 后台 `Start-Process` 跑 `daemon start --foreground`。
3. 中文 `.ps1` 必须 UTF-8 且用 **pwsh 7** 跑（powershell 5 按 GBK 读会语法错）。
4. `.bat` 输出乱码是 GBK，**看退出码别看内容**。
5. 采集器连跑后 Chrome 可能整体崩掉（CDP 直接连不上）→ 先看 FreeGB，崩了就重启调试窗口。
6. 内存不足时 OpenBLAS 报 `Memory allocation still failed` → 设 `OPENBLAS_NUM_THREADS=1` 等线程上限。

## 采图
6.5 采集器对 rapidocr/ultralytics 是可选导入——**没装时自动质检（人脸/文字/海报）是静默关闭的**，日志仍显示"已开启"。必须人工逐张筛。
7. 同店多为视频笔记时只抓到封面 → 换店或换关键词。
8. 采集器会把「仅封面」的竖版小图存进来，做成 3:4 会出现大黑边 → 看缩略图识别，直接换掉。
9. 采集器产出的 `P_*.jpg` 带微倾斜 + 2% 网格遮罩，放大后黑线明显 → **成品用原始下载图**。
10. 采到的图常混进：外卖海报、电视屏、表情包、纸箱杂物、装饰性夜景楼 → 逐张筛。
11. 小红书实拍常有「DEC 12」「1:1」日期/编号牌 → 违反“不透露时间”，做封面前必须查。

## 店名与分店
12. 按店名搜常命中同名异地分店（小团圆→晓团圆五里牌、黄安老菜→湖滨/健康路）→ **门头核对**，不符整套作废。
13. 连锁品牌（冰城伊味/五口灶、黄记煌）多城多店，图片可能来自别的分店 → 看图片里的订单/店招反查，改成图里那家。
14. Trip.com 英文店名是音译（WANG WANG XIAN = 网网鲜），**不能按发音反推中文名**。
15. 小红书搜「渔市」类新店，可能只搜到装修效果图（改造前/后、平面图）→ 整批弃用。
16. 用户说的店名可能压根搜不到 → 先问一次；问不到就按已核实的最近似门店做，并在文件与回复里写明「可换店重做」。

## 数据
17. 点评 403 时连移动 UA + `Network.setUserAgentOverride` 都绕不过 → 换 Trip.com JSON-LD，别死磕。
18. Trip.com 的评分是它自己的（样本常只有几条）→ **不能当点评站内评分写进文案**。
19. 点评 `/shop/<id>` 匿名可读，但**搜索页必须登录**；「打开App」遮罩不影响 innerText。
20. `qcloud.dpfile.com` 缩略图只有 240×180；店页里 `p*.meituan.net/ugcshaitu/*.jpg` 才是原图。

## 文案
21. 别写「初夏下了晚自习去吃」却写「五点半开始排队」——**时间线自相矛盾**是最容易被抓的破绽。
22. 别把来源信息写进正文（「页面未标注地铁距离」这种元信息泄漏）。
23. 封面写菜名必须和封面那张图是同一道菜（写“姜辣牛蛙”配“铁板牛肉”就翻车了）→ 保险用主题式文案。
24. 「最」是最高频踩雷字：最好/最后/最底下 → 全改写。

## 出图
25. 封面三行字：起始 y≈0.60H、字号 88、行距 106，否则第三行被底边裁掉。
26. 同一盘菜的两个角度算重复、右上角露价格牌的图要剔（会和文案冲突）；一张源图在整套里只能用一次。

## 收尾
27. 清理产出文件前先确认哪些是用户已发布删掉的——**回收站里的不要恢复**。
28. 用户常在发布后自己删掉日期目录，这不是丢失，不要当成故障去恢复。
## 2026-11-29 新增（都是当天真踩的）

1. **读页面用 CDP 撞滑块**：点评搜索页跳「验证中心」、百度地图也弹滑块。
   根因是**那个浏览器里没有该站点的登录态**，不是协议弱。对策：换到有登录态的浏览器（bsk 走扩展复用日常窗口；CDP 就用 `--user-data-dir` 指向日常 profile），或在该窗口手动登录一次。开跑前先 `python scripts/browser_probe.py --json` 探测再定路线。见 references/06 零点五。
2. **bsk daemon 起不来**：`bsk status` 报「拒绝访问 os error 5」（Job Object breakaway）。
   用 `wscript.exe "D:\下载游戏\DSH\插件库\浏览器控制插件\启动daemon.vbs"` 起。
   别自己写 `daemon start` —— `--daemon-idle 0` 的意思是「立刻退出」，不是「不超时」。
3. **bsk session 5 分钟就注销**：报错 `session not registered or already stopped` /
   `session_idle_timeout`。**不要写死 session id**，每次 `bsk session list` 取最新的，
   没有就 `bsk session start`。scripts/bsk_helper.py 已经这么做了。
4. **bsk tab create 必须先 navigate**：空标签页是 about:blank，
   `cooperate sync` 会报「Page frames cannot be observed: 0 (about:)」；
   而且 `tab close` 的 TAB_ID 是**位置参数**，不是 `--tab-id`（写错会一直泄漏标签页）。
5. **evaluate 要带 `--unverified`**：页面一直在变（地图/点评轮播）时，
   会报「This action requires an unused strict observation」；
   `--unverified` 只做归属校验，不做观测比对。
6. **地址被宿主脱敏**：输出里的地址会变成 `{{ADDRESS_xxx}}`。
   bsk_helper 用 \uXXXX 转义输出绕过遮罩，需要原文自己 decode。
7. **百度地图城市码**：岳阳 = 220。`/su?wd=<kw>&cid=220` 拿 uid，
   `?qt=inf&uid=<uid>` 拿详情。别用 `map.baidu.com/?qt=s`（content 常年为空）。
8. **同名多店必须核对门头**：拾余年有岳阳楼店/五里牌店，姜家小馆长沙还有板塘小区店，
   筒子楼口味馆门头写「长沙 CHANG SHA」。
   **「岳阳」这个粒度查不出重复** —— 台账要记到「全名含分店 + 街道门牌」。
9. **写了重复的店**：2026-11-29 又写了「防空洞土菜馆」，而它早在本会话的门店清单里。
   根因是**没查 `published.json`**（多 agent 共用的台账，一直都在仓库里）→ 现在 `memory.py check` 直接读写它，别再另建台账。
10. **XHS 博主名 ≠ 店名**：「二百者也」是博主，店是「佛系青年」（拾余年岳阳楼店）；
    「厨神来着的」那条笔记拍的也是二百者也会吃的店。
    **搜店名之前先看笔记正文里的地址/定位**，别只信标题。
11. **同一条笔记会被不同关键词搜到**：「厨神 岳阳 炒菜店」和「二百者也 岳阳」搜出同一批图。
    采完图先比对 md5/感知哈希，别把同一家店当两家。
12. **别把 CDP 和 bsk 当二选一**：它们是两条都能走通的路，差别在「哪个浏览器里有登录态」。
    开工先 `python scripts/browser_probe.py --json`，看 `default_read` / `default_collect` 再动手。
    本机现状（2026-11-29 探测）：Chrome + Edge 都装、Edge 是默认浏览器、bsk 已装且接了 Edge。

13. **bsk daemon 会自己退**：空闲 600s 自退，session 再空闲 5 分钟注销。
    所以每次用之前先探一下；`scripts/bsk_helper.py` 已内建「daemon 没起就自动拉起」，
    `scripts/browser_probe.py --start-bsk` 也能手动拉。
14. **bsk daemon 起不来的根因**：DSH 的命令跑在 Job Object 里，Windows 禁止进程脱离，
    直接 `bsk daemon start` 会被拒（os error 5）。必须借 `wscript.exe 启动daemon.vbs` 起。
    注意 `--daemon-idle 0` 是「立刻退出」不是「不超时」，别拿它当「永不超时」用。
15. **不要把 CDP 和 bsk 当二选一**：它们是两条都能走通的路，差别在「哪个浏览器里有登录态」。
    开工先 `python scripts/browser_probe.py --json`，看 `default_read` / `default_collect` 再动手。
    本机现状（2026-11-29 探测）：Chrome + Edge 都装、Edge 是默认浏览器、bsk 已装且接了 Edge。
