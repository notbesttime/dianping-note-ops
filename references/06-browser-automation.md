# 浏览器自动化：bsk 与 Chrome 调试端口

两条腿走路：

| 用途 | 用什么 | 为什么 |
|---|---|---|
| 小红书采图 | **Chrome 调试端口 9222 + CDP** | 采集器直连 CDP，能拿到高清原图 |
| 操作/读取真实浏览器 | **bsk（Tencent/BrowserSkill，MIT）** | 复用用户已登录的真实浏览器，过登录态 |
| 轻量搜小红书标题 | Chrome CDP + Runtime.evaluate | 不起浏览器自动化开销，快 |

## 零、bsk 到底是什么

**它不只是「读页面」**，而是一整套操控真实浏览器的工具（CLI + 浏览器扩展）：

| 类别 | 能力 |
|---|---|
| 导航 | 打开 URL、后退/前进、刷新、等待生命周期事件、等待元素出现/消失 |
| 交互 | 点击、悬停、滚轮、拖拽、滚动到元素、聚焦/失焦、填表、按键组合、下拉选择、上传文件、捕获下载 |
| 页面结构 | aria 快照（带 @eN 引用）、语义化观察、取 HTML、抽取表格/列表（带列定义） |
| 证据采集 | 截图（视口/整页/元素/Canvas 区域）、录屏 MP4、控制台日志、网络请求与响应 |
| 调试 | 网络抓包、注入规则（拦截/改写/模拟响应）、请求重放、页面上下文检查 |
| 环境 | 多标签页/窗口管理、设备模拟（移动端视口与 UA）、原生弹窗（alert/confirm/prompt）处理 |
| 人机协作 | `cooperate` 共享控制与 context 同步、`request-help` 弹面板请人过验证码/登录、`record` 录制操作轨迹 |

**本流水线只用到其中一小块**（导航 + evaluate 取文本 + 偶尔截图），剩下的大部分能力在这个场景里用不上——但知道它有，遇到「需要点一下才能展开」「要等某个元素出现」「要把列表抽成表格」这类情况时，直接用它比硬读 HTML 省事。

涉及概念：

- **session**：一次任务会话，绑到某个浏览器实例。
- **tab**：会话里的标签页；共享页操作必须先 `cooperate sync` 拿 `context_id`，每个动作带 `--context`。
- **ref**：观察产生的元素引用（`@e3`），可以当点击/填表的目标。


---

## 零点五、浏览器路线：先探测，再自己判断（别硬编码）

**CDP 和 bsk 不是谁替代谁，是两条都能走通的路。** 具体走哪条，看这台机器此刻的状态和
用户用哪个浏览器。**开工第一步先探测，不要凭印象选。**

    python scripts/browser_probe.py --json

探测顺手也能把路拉起来（不用手动敲命令）：

    python scripts/browser_probe.py --start-bsk    # 用 wscript 启动器拉起 bsk daemon
    python scripts/browser_probe.py --start-cdp    # 拉起带 9222 的调试浏览器窗口

### 怎么判断（AI 自己决定，不问用户就别问）

| 探测结果 | 读点评/地图 | 小红书采图 |
|---|---|---|
| `bsk_daemon: true` | **bsk**（带登录态，能过风控） | CDP 优先（隔离 profile，不污染人的浏览器） |
| `bsk_install: true` 但 daemon 没起 | 先 `wscript.exe ...\启动daemon.vbs` 拉起再用；拉不起来退回 CDP | 同上 |
| `bsk_missing: true` | CDP（但要在该窗口手动登录一次） | CDP |
| `cdp_alive: true` | 该窗口已登录就用 CDP，否则 bsk | CDP |
| `cdp_start: true` | 先拉起 9222 窗口 | 先拉起 9222 窗口 |

### 核心判据：登录态在哪，路线就在哪

- **有登录态的浏览器** → 读任何要登录/要过风控的页面都不会撞「验证中心」
- **没有登录态** → 两条路都一样撞滑块，谁也救不了

所以：**先确认「哪个浏览器里有这个站点的登录态」**，再决定路线。

### 什么该问用户，什么不该问

**该问（一次问清，之后自己记住）：**

1. 「你平时用哪个浏览器？Chrome 还是 Edge？」
   → 决定采图时拉起哪个（CDP 两条路都行，但要用小红书已登录的那个 profile）
2. 「你 Edge/Chrome 里装 BrowserSkill 扩展了吗？」
   → 没装且需要读登录态页面时，提示装（这是 bsk 的唯一门槛）
3. 「小红书登录态在哪个浏览器里？」
   → 采图前必须知道，否则采回来是「仅封面」

**不该问：**

- 不要问「用 CDP 还是 bsk」——这是技术细节，AI 自己探测自己判断
- 不要每篇都问一遍浏览器——探测一次，结论记在台账/本次会话里

### 一条能同时用两边的混合套路（最快，实测 2026-11-29）

**用 bsk 开页面拿身份，用页面内 `fetch` 拿 JSON**，绕开渲染等待和解析 DOM：

    python scripts/bsk_helper.py poi "<店名>"      # 百度 POI 检索（岳阳 city=220）
    python scripts/bsk_helper.py detail <uid>        # 名称/地址/电话/营业/人均/评分/榜单
    python scripts/bsk_helper.py page "<url>" 8      # 读任意页面文本
    python scripts/bsk_helper.py dpshop "<url>"      # 点评里抓 /shop/ 链接

bsk_helper 的输出是 `\uXXXX` 转义的（绕开宿主的地址脱敏遮罩），需要原文自己 decode。

### bsk 的硬门槛：扩展

bsk = daemon + **浏览器扩展** + CLI。扩展装在哪个浏览器上，bsk 就只能控制那个浏览器。
本机实测：`bsk status` 显示 edge 已连接 → Edge 里装了扩展。
Edge 装扩展：Edge 扩展商店搜 BrowserSkill → 安装 → 点扩展图标启用本地连接。
装完要**完全退出并重启浏览器**（或至少重启 DSH）才生效。

### 两条路各自的坑

**CDP：**

- 端口不通 → 窗口没起或崩了（采图后常因内存崩），先查空闲内存
- 想拿到登录态 → `--user-data-dir` 要指向**你日常那个 profile**，
  但 Chrome 不允许两个实例同时占一个 profile，要先关掉日常窗口
- `chrome://newtab/` 的页面 `sync` 会失败，先 navigate 到真页面

**bsk：**

- `bsk status` 报「拒绝访问 os error 5」→ Job Object breakaway，用 wscript 启动器
- `--daemon-idle 0` 的意思是「立刻退出」，不是「不超时」
- session 空闲 5 分钟注销 → **别写死 session id**，每次 `session list` 取最新的
- `tab close` 的 TAB_ID 是位置参数，不是 `--tab-id`
- 页面一直在变时 `evaluate` 要带 `--unverified`

## 一、Chrome 调试端口（采图用）

### 拉起
```powershell
$chrome = "C:\Program Files\Google\Chrome\Application\chrome.exe"
$profile = Join-Path $env:LOCALAPPDATA "Google\Chrome\ayi_debug_profile"
Start-Process -FilePath $chrome -ArgumentList @(
  "--remote-debugging-port=9222",
  "--remote-allow-origins=*",
  "--user-data-dir=$profile",
  "--no-first-run","--no-default-browser-check",
  "https://www.xiaohongshu.com"
)
```
然后在该窗口里**确认已登录小红书**（未登录采集器会明确提示登录态失效）。

### 健康检查
```
Invoke-WebRequest -Uri http://127.0.0.1:9222/json/version -UseBasicParsing
```
连不上 = Chrome 没起或已崩（采集连跑后可能因内存崩掉），重启窗口即可。

### 读任意页面文本（CDP 直连，最省事）
```
python scripts/cdp_read.py "https://www.dianping.com/shop/<id>" 8
```
就是开新标签 → 等 → `Runtime.evaluate(document.body.innerText)` → 打印 → 关标签。

### 轻量搜小红书（只拿标题，不下图）
```
python scripts/xhs_search.py "椒椒铜锅鸡 岳阳"
```
用于**确认店名/分店/口碑**，确认完再决定要不要正式采图。

## 二、bsk（browser-skill）

路径示例：`<你的目录>\bsk.exe`。建议用环境变量 `BSK_PATH` 指定，脚本会自动读取；不设的话脚本只会在 `~/bsk/bsk.exe`、当前目录里找。

### 起 daemon
daemon 必须在**后台任务**里起（前台会占住终端，且 Job Object 会导致 breakaway 失败）：
```powershell
Start-Process -FilePath $bsk -ArgumentList @("daemon","start","--foreground") -WindowStyle Hidden
Start-Sleep -Seconds 5
& $bsk status
```
空闲约 600 秒自退，属正常。

### 建会话 + 打开目标页
```powershell
& $bsk status                 # 拿 browser instance id
& $bsk session start --browser <instance> --name <任务名> --json
& $bsk tab create --session <sid> --url "https://www.dianping.com/yueyang" --json
```
**注意**：`tab create` 给的 url 可能是空（about:blank）；about:blank 上做 `cooperate sync` 会失败，所以要先 create 带真实 URL 的标签页。

### 共享页动作必须先 sync 拿 context
```powershell
& $bsk cooperate sync --session <sid> --tab-id <tid> --json   # 返回 context_id
& $bsk navigate "<url>" --session <sid> --tab-id <tid> --context <ctx> --json
& $bsk evaluate "document.body.innerText" --session <sid> --tab-id <tid> --context <ctx> --json
```
- **每个动作都要新的 context**（strict 策略下一个 context 只授权一个动作）。
- 动作报 `permission_denied / cooperation_sync_required` 就是少了这一步。
- 报 `session is not registered` 说明会话已停（daemon 退了），重新 start。

### 滑块/登录墙
```powershell
& $bsk request-help --session <sid> --prompt "请在弹窗里完成滑块验证" --timeout 180s
```
会弹出面板让用户手动过；有时会超时，就再试一次。

## 三、点评页面的实测行为

| 页面 | 匿名可读 | 备注 |
|---|---|---|
| `www.dianping.com/<城市>` 首页 | 可读 | 但内容是登出态的 |
| `/search/keyword/...` 搜索页 | **不可** | 会 302 到 account.dianping.com/pclogin |
| `/shop/<id>` 店铺详情页 | **可读** | 「打开App」遮罩不影响 innerText |
| `m.dianping.com/shop/<id>` | 常 403 | 连续访问会触发 openresty 403 |

**403 的典型表现**：`document.title` 直接是 `403 Forbidden`，body 只有 `openresty`。这时候换数据源（Trip.com），不要反复怼。

## 四、常见错误对照

| 现象 | 原因 | 处理 |
|---|---|---|
| `daemon is still associated with a host Job Object` | daemon 没在后台任务起 | pwsh 后台 Start-Process |
| `unexpected argument --url` | `session start` 不接受 url | url 用 `tab create` 传 |
| `cannot read ... invalid UTF-8` | .bat/.ps1 是 GBK | 用 pwsh 7 + UTF-8 读，或只看退出码 |
| 中文输出乱码 | 控制台按 GBK 解码 | `[Console]::OutputEncoding = [Text.Encoding]::UTF8` |
| CDP 连接被拒 | Chrome 没起/已崩 | 重启调试窗口，先查 FreeGB |

## 五、安全边界

- **只读优先**：读页面文本、取图，不做发布、不点赞、不模拟支付。
- 不碰虚拟定位。
- 不代用户点「发布」。
- 遇到验证码，交给用户（`request-help`），不要试图绕过。