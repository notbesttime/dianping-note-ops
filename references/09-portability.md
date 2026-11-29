# 可移植性：哪些是 DSH 专属，换环境怎么替代

> 结论：**方法论、出图/校验脚本、采图脚本、连浏览器的 bsk 都是通用的；只有「定时任务 schedule_*」这一处绑 DSH。**

## 一、依赖分层

| 层 | 具体东西 | 换环境可用吗 |
|---|---|---|
| 知识层 | SKILL.md + references 全部文档 | **通用**。YAML frontmatter + Markdown，Claude Skills / Agent Skills / Cursor rules / 自建 prompt 库都能直接吃 |
| 脚本层 | contact_sheet / check_dedup / check_copy / build_note / cdp_read / xhs_search | **通用**。纯 Python + Pillow/urllib/websocket，Win/macOS/Linux 都能跑 |
| 采图层 | ayi-tandian-skill 的 xhs_downloader_v4.py | **通用**。只要求「有个开了 CDP 端口的浏览器」 |
| 浏览器层 | bsk CLI（bsk.exe + 浏览器扩展） | **可搬**。实测 bsk 0.5.0 是独立 Rust CLI，自带 daemon 与 ~/.bsk/daemon.json，不读 DSH 环境变量；DSH 只是额外注入了 bsk_* 工具（换成原生命令即可） |
| 自动化层 | schedule_create / schedule_list | **绑 DSH**。换成系统 cron / 计划任务 |
| 安装层 | ~/.agents/skills/<name> + junction | DSH 约定；别处用各自技能目录，或直接喂 SKILL.md |
| 占位符 | {{SECRET_xxx}} 这类运行时替换 | **绑 DSH**。搬走要写死真实值或改环境变量 |

## 二、唯一绑 DSH 的一处，以及浏览器层怎么搬

### 0. 浏览器层（先纠正一个常见误解）

**bsk 不是 DSH 专属。** 它是一个独立的 Rust CLI + 浏览器扩展，daemon 配置在 `~/.bsk/daemon.json`，插件目录里还自带 `启动daemon.vbs` / `停止daemon.bat`。

唯一要注意的：在 DSH 里 daemon 可能是 `host_managed: true`（被宿主进程拉起来，宿主退出就跟着没）。换到别的环境时，用 `启动daemon.vbs` 以**脱离宿主**的方式启动即可。

所以浏览器这块**整套可搬**，只有 DSH 注入的那些 `bsk_*` 工具（session/inspect/interact 等封装）是 DSH 专属——它们能用，但换成 CLI 原生命令一样干活。

### 1. 浏览器控制（bsk → 三条替代路）

| 场景 | 替代做法 |
|---|---|
| 读点评/Trip 页面文本 | **直接用 CDP**：python scripts/cdp_read.py <url>。不需要 bsk，只要开一个 --remote-debugging-port=9222 的 Chrome/Edge，macOS/Linux 同样适用 |
| 需要登录态才能读的页面 | 用 CDP 连**用户已登录的 profile**（--user-data-dir 指向日常 profile），或让用户在该窗口手动登录一次 |
| 过验证码/滑块 | 没有 request-help 面板 → **暂停并请用户手动处理**，处理完再继续。不要试图绕过 |
| 需要点按/填表 | Playwright 或 puppeteer 都能替代 bsk 的 click/fill |

要：**两条路是等价的**，按可用性选——CDP 走协议直连，bsk 走扩展复用已登录窗口。
本机两种浏览器都装了（Chrome + Edge，Edge 是默认浏览器），bsk 也装好并接了 Edge，所以两条路都通。
换机器时跑 `python scripts/browser_probe.py --json` 探测，脚本会给出 default_read / default_collect 建议。

bsk 不可替代的地方只有两个：**复用已登录窗口**、**弹面板请人过验证码**。
其余（读页面、拿数据、点按钮）CDP 都能做，只是要先在那个窗口登录一次。

### 2. 每日自动化（schedule_create → 三种替代）

| 环境 | 做法 |
|---|---|
| Windows | 任务计划程序（schtasks）到点跑一个 .ps1/.bat，脚本里调你的 agent CLI |
| macOS / Linux | crontab -e：0 19 * * * /path/daily-note.sh |
| 任何支持 cron 的 agent 平台 | 把 SKILL.md 作为定时任务的 prompt，正文抄 references/08-automation.md 的清单 |

定时任务的 prompt 模板（可直接复制到任何平台）：

    读 <本技能目录>/SKILL.md 与 references/08-automation.md，按清单跑今天的 1 篇大众点评笔记。
    红线：图只用小红书实拍/用户实拍；一张源图只用一次；至少 6 图；文案 260-340 字、标题 <=20 字、
    恰好 10 个标签（必含 #大众点评真探官 #笔记任务中心 #每日成长任务）；全文不透露时间线索；不虚构。
    出图后用 check_copy.py 校验，通过再交付。发布永远由用户自己点。

## 二点五、先跑探针，别猜

    python scripts/probe_capability.py

它会实测：Python / Pillow / 本地文件读写 / **真实渲染一张 1080x1440** / 子进程 / CDP / bsk，然后给出 [A] 全流程 / [B] 半自动 / [C] 纯文案 的结论。

注意：**不要按「线上 / 本地」预判**。很多带电脑端的对话式产品能执行本地代码，出图没有障碍；反之，某些云端工作流平台反而调不到你本机的浏览器。跑一次探针比任何猜测都准。

## 三、最小可运行清单（换到任何机器）

必须有：

1. Python 3.10+，装 Pillow / numpy / requests / websocket-client（opencv 仅采集器需要）。
2. 一个 Chrome 或 Edge，能开 --remote-debugging-port=9222，并已登录小红书（bsk 是可选项，装了就多一条更省事的路）。
3. xhs_downloader_v4.py（来自 ayi-tandian-skill 仓库）——或者用自己的方式拿到 >=7 张小红书原图，跳过它。
4. 本技能目录（整份拷走即可，脚本支持命令行传绝对路径）。
5. 一个中文字体（封面用站酷快乐体，没有会自动回落微软雅黑）。

不需要：bsk、schedule_create、junction、DSH 的任何占位符。

## 四、换环境后要改的 3 处

1. scripts/check_env.py 里的 AYI_SKILL_DIR / BSK_PATH 默认值——用环境变量覆盖，或改成本机路径。
2. scripts/xhs_env.ps1 是 Windows PowerShell——macOS/Linux 换成等效 shell 命令（本质就是那行 chrome --remote-debugging-port=9222）。
3. 字体 C:/Windows/Fonts/msyh.ttc——Linux 换 Noto Sans CJK，macOS 换 PingFang。

## 五、给别的 AI 的交接话术（一段话版）

> 这是一套「大众点评探店笔记」的生产规范 + 工具。
> 先读 SKILL.md（红线与七环节），按需读 references 里的对应章节。
> 图从小红书抓（需要 CDP 浏览器），数据从点评店铺页取，取不到就用 Trip.com 的 JSON-LD；
> 出图跑 scripts/build_note.py（配置见 note_config.example.json），文案跑 scripts/check_copy.py 校验。
> 缺浏览器插件或定时器不影响出活：浏览器用 CDP 直连，定时用系统 cron / 计划任务。
> 最后一步发布必须由用户自己做。