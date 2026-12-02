# dianping-note-ops · 大众点评探店笔记流水线

把「今天发哪家店、图从哪来、文案怎么写、从哪个入口发」压成一条能每天自动跑的生产线。
适用于任何**能执行 Python、能读写本地文件**的 AI agent（本地 CLI、带电脑端的对话产品都行）。

> 先跑探针，别猜自己能不能用：`python scripts/probe_capability.py`
> 结论 [A] 全流程 / [B] 半自动（采图要人工）/ [C] 纯文案。

## 傻瓜式用法：把这一句话丢给你的 AI

复制下面两段，连同仓库链接，发给你正在用的 AI（Claude Code / Cursor / 豆包 / 搭子 / 任何能读写本地文件的 agent）：

    读一下这个仓库：
    https://github.com/notbesttime/dianping-note-ops

    然后在「当前工作空间」里新建一个文件夹把它装进去（目录名用 dianping-note-ops）。
    注意：如果当前工作空间在 C 盘，先问我一句「装 C 盘还是换到别的盘」，我确认后你再动手。

    装完按 README 的「准备工作」和「分步操作」带我一步步来。
    每一步告诉我：要做什么、为什么、大概花多久；不确定的地方先问，不要自己编。

AI 拿到这句后应该按这个顺序做：

| # | 动作 | 判断点 |
|---|---|---|
| 1 | 看当前工作空间在哪个盘 | 在 C 盘 → **先问用户**装 C 还是换 D/E；不在 C 盘 → 直接建目录 |
| 2 | 建目录并拉取仓库 | `git clone` 或下载 zip 解压 |
| 3 | 跑 `python scripts/probe_capability.py` | 得出 [A]/[B]/[C]，决定走全流程还是纯文案模式 |
| 4 | 装依赖 `pip install -r scripts/requirements.txt` | 失败就换国内镜像源 |
| 5 | 拉起调试浏览器 + 让用户登录小红书 | 9222 能访问、登录态有效 |
| 6 | 按「准备工作」核对账号侧 | 缺哪项让用户去 App 里开 |
| 7 | 先拿一家熟悉的店跑第一篇 | 6 图 + 文案校验全绿 |

### 为什么在 C 盘要先问一句

C 盘一般是系统盘。Python 依赖（`ultralytics` 会顺带拉 torch，好几个 GB）加上图片素材，很容易把系统盘塞满。装到 D/E 盘更稳。
**AI 不要替用户决定装在哪个盘。**

## 准备工作（第一次用，先花 1–3 天把这些办了）

### 账号侧（用户自己在手机 App 操作，AI 只负责检查到没到位）

| 事项 | 在哪做 | 为什么必须先办 |
|---|---|---|
| 完善基础资料 | 我的 → 编辑资料 | 头像/昵称/简介缺失会拉低审核通过率 |
| 开通创作分成 | 我的 → 笔记达人中心 → 创作分成 | 不开通就没有奖金入口 |
| 实名认证 | 我的 → 设置 → 实名 | 提现需与银行卡同一人 |
| 开定位/相册/通知权限 | 手机系统设置 | 打卡、发图、奖励通知都要用 |
| 先有点正常互动 | 随便挑几家店点赞、写几条评论 | 新号或沉睡号别一上来就发笔记 |
| 认一遍发布入口 | 笔记达人中心 → 创作分成 | 见 references/02，入口走错等于白发 |

### 环境侧（AI 带着用户做）

| 事项 | 怎么做 |
|---|---|
| Python 3.10+ | `python --version` |
| 装依赖 | `pip install -r scripts/requirements.txt` |
| 能开调试端口的浏览器 | Windows：`pwsh -File scripts/xhs_env.ps1`；macOS/Linux 见下面「安装」节 |
| 登录小红书 | 在那个调试窗口里手动登一次（登录态会过期，过期要重登） |
| （可选）bsk | 装好后在 `scripts/bsk.path` 写路径，或设环境变量 `BSK_PATH` |

**建议节奏**：第一天只做「装好 + 选出 2–3 家想写的店 + 读一遍 references/05 的文案规范」，第二天再发第一篇。
急着发质量差，反而过不了审核。

## 它解决什么

- **选店**：给店名、给「最近的」、「随便挑」，都能落到具体门店（含分店核对）。
- **取真实数据**：评分/人均/地址/营业时间/招牌菜/真实评价；点评 403 时用 Trip.com 的 JSON-LD 兜底。
- **采图**：小红书实拍，一门店至少 6 张可用图。
- **出图**：封面 + 单图 + 拼图，**一张源图只用一次**，不做九宫格。
- **写文案**：260–340 字四段式，禁词校验，恰好 10 个标签。
- **发布指引**：不同奖励对应不同入口，别发错池子。
- **每天自动**：问清时间与篇数后建定时任务。

## 不装 Python 也能出图

> 2026-12-02 新增。起因：用户问「别人用这个 skill 是不是需要下载 Python」。

**出图不强制依赖 Python。** 调度器探测本机能力后自动选后端：

```bash
python scripts/image_dispatch.py probe
```

```json
{ "backends": ["python-pillow", "powershell", "node"],
  "primary": "python-pillow", "zero_install": true }
```

| 后端 | 需要什么 | 安装成本 | 封面中文 | 跨平台 |
|---|---|---|---|---|
| `python-pillow` | Python 3.9+ / Pillow | `pip i Pillow` | ✅ 站酷快乐体 | 全平台 |
| `powershell` | **Windows 自带 .NET，零安装** | **零** | ✅ 微软雅黑 | 仅 Windows |
| `node` | Node 18+ / `jpeg-js` `pngjs` | `npm i jpeg-js pngjs` | ⚠️ 需 `sharp` | 全平台 |

三个后端的**出图结果一致**，**感知哈希算法也完全一致**（16×16 灰度 + LANCZOS），
所以查重阈值 40 通用、结论可互相印证。

Windows 用户**什么都不用装**——PowerShell 后端用的是系统自带的 .NET：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/image_ops.ps1 -Job job.json
```

探测返回 `none` 时，走「施工单模式」：选图方案 + 完整文案照常产出，
图在有环境的机器上补跑即可。详见 `references/11-runtimes.md`。

## 建议在 DSH 中使用

> 本仓库是**agent 无关**的——任何能跑 Python、能读写文件的 agent 都能用。
> 但如果你用 **DSH**（DeepSeek Harness），有几处它明显更顺：

### 为什么 DSH 合适

| DSH 能力 | 在这个流程里干什么 |
|---|---|
| **定时任务 `schedule_create`** | 每天 19:00 自动跑一篇，出图出文案后推给你，你只负责点发布 |
| **多 agent 并行** | `published.json` 是跨 agent 共享台账——多个 agent 同时开工不会撞店 |
| **`run_code` 沙箱** | 直接跑 Python 脚本、读写工作区、写文件回磁盘 |
| **子 agent 分工** | 一个查数据、一个筛图、一个写文案，可并行 |
| **会话内记忆** | 踩过的坑写回 `references/07-troubleshooting.md`，越用越值钱 |

### DSH 下的推荐装法

```bash
# 1. 克隆到插件库
git clone https://github.com/notbesttime/dianping-note-ops.git "D:/下载游戏/DSH/插件库/dianping-note-ops"

# 2. 装进 skills 目录（junction 软链，改仓库即时生效）
#    Windows 以管理员身份跑：
cmd /c mklink /J "C:\Users\<你的用户名>\.agents\skills\dianping-note-ops" "D:\下载游戏\DSH\插件库\dianping-note-ops"

# 3. 装依赖
pip install -r scripts/requirements.txt

# 4. 浏览器（采图要 9222 + 小红书登录态）
pwsh -File scripts/xhs_env.ps1
```

### DSH 专属提示词

DSH 用户可以直接说：

```
做一篇大众点评笔记
做三篇
今天做哪家店？
查一下 XX 店做过没
把这篇发到大众点评（入口选创作分成）
```

装好 skill 后 DSH 会自动认得「大众点评笔记/探店笔记/发点评/涨真探官进度」这类说法。

### DSH 下的两个注意事项

1. **别把工作区放 C 盘**。DSH 的定时任务与多 agent 会产生大量临时文件，
   素材+依赖容易把系统盘塞满。放 D/E 盘更稳。
2. **定时任务里不要写死路径**。prompt 里用 `<工作区>` 占位，
   让 agent 每次按实际路径跑；写死的路径在换机/换盘后会静默失败。

### 一条已验证的自动化链路

```
schedule_create(
  title: "大众点评笔记·每日一篇",
  prompt: "读 dianping-note-ops 技能（SKILL.md + references/08-automation.md），按清单跑今天的 1 篇笔记……",
  daily: { time: "19:00:00", time_zone: "Asia/Shanghai" }
)
```

跑完自动：环境自检 → 查台账 → 选店 → 取数 → 采图 → 筛图 → 出图 → 写文案 → 校验 → 交付。
**发布仍由用户本人点**——脚本不做代发、不模拟点击、不碰虚拟定位。

## 两条浏览器路线，自己判断

CDP 和 bsk **不是二选一，是两条都能走通的路**。开工先探测：

```bash
python scripts/browser_probe.py --json          # 看现状，给出 default_read / default_collect
python scripts/browser_probe.py --start-bsk    # 顺带把 bsk daemon 拉起来
python scripts/browser_probe.py --start-cdp    # 顺带把 9222 调试窗口拉起来
```

判据只有一个：**哪个浏览器里有这个站点的登录态**。有登录态的那条路读任何页面都不撞滑块。

| 探测结果 | 读点评/地图 | 小红书采图 |
|---|---|---|
| `bsk_daemon: true` | bsk（`scripts/bsk_helper.py`） | CDP（隔离 profile） |
| 只有 bsk.exe 没 daemon | 先 `--start-bsk`；起不来退回 CDP | CDP |
| 没装 bsk | CDP（要在该窗口手动登录一次） | CDP |

bsk 的唯一门槛是**浏览器扩展**——扩展装在哪个浏览器上，bsk 就只能控制那个。

## 已写店台账（published.json）

`published.json` 是**多 agent 共用**的已做店铺清单，**开工前必查**：

```bash
# 查这家做过没（撞了就换店）
python scripts/memory.py check --workspace <WS> --store "店名" --days 7

# 查这个商圈（同商圈同品类连续发也容易判低质）
python scripts/memory.py check --workspace <WS> --area "商圈" --days 7

# 做完立刻记回去
python scripts/memory.py add   --workspace <WS> --store "全名含分店" \
       --area "商圈+街道门牌" --picks "选了哪几张图" \
       --notes "图数/字数/数据来源" --status 未确认
```

台账字段：

| 字段 | 写什么 |
|---|---|
| `name` | 店全名，**必须带分店后缀** |
| `date` / `status` | 日期 / 未确认·已发布·已放弃 |
| `area` | 商圈+街道门牌 → 用来查同商圈 |
| `picks` | 这篇选了哪些图（几个字）→ 下一轮避开重复画面 |
| `notes` | 其他补充：图数/字数/数据来源/榜单/放弃原因 |

**粒度必须到分店**：「岳阳」不算，「姜家小馆(太阳桥市场店)」才算——同名品牌同城多店很常见。
放弃的店也记（`--status 已放弃`），下次搜到同一家直接跳过。

## 安装

### 1. 依赖

```bash
pip install -r scripts/requirements.txt
```

必须：Python 3.10+、Pillow、numpy、requests、websocket-client（及 opencv，采图用）。
可选：rapidocr-onnxruntime、ultralytics —— 装了才有采集器的「自动质检网关」（人脸/文字/海报过滤）；**没装时该功能静默关闭，必须人工筛图**。

### 2. 浏览器

如果要用 bsk（可选）：在 `scripts/` 或仓库根放一个 `bsk.path`，第一行写 bsk.exe 的绝对路径即可（该文件已在 .gitignore 中，不会提交）；或用环境变量 `BSK_PATH`。


需要一个能开调试端口的 Chrome/Edge，并**由用户自己登录小红书**：

```powershell
# Windows
pwsh -File scripts/xhs_env.ps1
```

```bash
# macOS / Linux 等效写法
google-chrome --remote-debugging-port=9222 --remote-allow-origins=* \
  --user-data-dir="$HOME/.chrome-dp-profile" https://www.xiaohongshu.com
  # 然后在这个窗口里登录小红书
```

### 3. 装进你的 agent

- **本地 CLI 类**（Claude Code / Cursor / 各类 CLI agent）：把这个目录放到技能目录，或在规则里加一句「处理点评笔记需求先读 SKILL.md」。
- **对话式产品**（豆包工作、百度搭子等，能力随版本变化）：把 `bundle/AGENT_PROMPT.md` 整段贴进系统提示词，先跑探针确认能不能出图。
- 多平台部署、定时方案、成本对照：见 `bundle/SETUP.md`。

## 分步操作（第一次跑通）

| # | 做什么 | 命令 |
|---|---|---|
| 1 | 先看这个 agent 能干到哪一步 | `python scripts/probe_capability.py` |
| 2 | 查这家店做过没（多 agent 防撞店） | `python scripts/memory.py check --workspace <WS> --store "店名" --days 7` |
| 3 | 采图（小红书，10 张起） | 采图脚本；失败就按 references/10 走手动 |
| 4 | 出一张总览图逐张筛 | `python scripts/contact_sheet.py <图目录> out.jpg` |
| 5 | 图之间查重 | `python scripts/check_dedup.py <图目录>` |
| 6 | 生成封面 + 单图 + 拼图 | 抄 `scripts/note_config.example.json` 写配置 → `python scripts/build_note.py my.json` |
| 7 | 写文案（四段式 260–340 字） | 规范见 references/05 |
| 8 | 校验文案 | `python scripts/check_copy.py "<店铺目录>/笔记 1/商铺点评笔记.txt"` |
| 9 | 交付 | 封面 + 文案 + 入口建议 + 五条提醒 |
| 10 | 用户自己发布 | App 里按 references/02 的入口点，**AI 不代发** |

## 目录结构

```
SKILL.md                 流程主入口（红线 / 七环节 / 自动化 / 五条提醒）
published.json           共用「已做店铺」清单，多 agent 防撞店
references/
  01-money-rules.md      收益从哪来、达标线、已经不行的玩法
  02-publishing.md       发布入口矩阵 + 五条提醒
  03-picking-store.md    选店 / 取数 / 403 兜底 / 分店核对
  04-images.md           采图参数 / 12 类废图 / 零复用出图
  05-copywriting.md      四段式 / 禁词表 / 时间词替换 / 10 标签公式
  06-browser-automation.md  CDP 与 bsk 的实操命令
  07-troubleshooting.md  28 条实战踩坑
  08-automation.md       每日自动化执行清单
  09-portability.md      哪些能搬、换环境怎么替代
  11-runtimes.md        多运行时适配：不装 Python 怎么出图
scripts/                 probe / check_env / xhs_env / cdp_read / xhs_search
                         contact_sheet / check_dedup / build_note / check_copy
                         check_published / memory / browser_probe / bsk_helper
                         image_dispatch.py  ← 自适应调度（自动挑出图后端）
                         image_ops.ps1     ← PowerShell 出图后端（零安装）
                         image_ops.js      ← Node 出图后端
                         requirements
bundle/                  给非文件系统 agent 的一页提示词 + 多平台部署说明
```

## 使用

```bash
# 0. 先看这个 agent 能干到哪一步
python scripts/probe_capability.py

# 1. 查这家店做过没（published.json，多 agent 共用）
python scripts/memory.py check --workspace <WS> --store "店名" --days 7

# 1b. 探测浏览器路线（CDP 还是 bsk，自己判断）
python scripts/browser_probe.py --json

# 2. 采图（需要 9222 端口已开且已登录小红书）
python xhs_downloader_v4.py --keyword "店名" --count 10 --port 9222 --dir <工作区> --date t --folder <短名>

# 3. 出一张总览图，人工逐张筛
python scripts/contact_sheet.py <图片目录> out.jpg
python scripts/check_dedup.py <图片目录>

# 4. 生成成品（配置见 scripts/note_config.example.json）
python scripts/build_note.py my-note.json

# 5. 文案校验
python scripts/check_copy.py "<店铺目录>/笔记 1/商铺点评笔记.txt"
```

## 真实收益数据（一个人、一个号的实际表现）

> 大众点评的激励活动，本质是鼓励大家**分享真实的经历**。
> 下面是作者自己的实际数据，**不是承诺**，也不代表你能拿到同样的数字。

- 写的是**自己和朋友真实的玩乐感受**，配上对应的商铺。
- 节奏：**平均每天约 1.2 篇**。
- 结果：**25 天收益 70+ 元**。
- 这 70+ 是**多项叠加**：新人任务、任务中心奖励、赏金计划、创作分成、真探官抽奖——不是只靠「优质笔记奖金」一项。

几点现实提醒：

- 这是**零花钱级别**。把它当「顺手记录，还能回点本」更合适，别当收入来源。
- 收益结构是多项叠加的，所以**入口别走错**（任务中心的任务、真探官按钮、创作分成打卡各有各的池子）。
- 稳定更新 > 爆发更新：一天一篇连着发，比一天猛发五篇更容易过审。
- 内容必须是真的。编经历、搬别人的图、刷量，短期可能有效，封号就全没了。

## 红线（摘自 SKILL.md，违反就重做）

- 图只用小红书实拍或用户实拍，不用点评店铺页图（有水印）。
- 一张源图在整套成品里只出现一次；不把一张图裁成多块。
- 每篇至少 6 图；不够就补采或直说，不凑数。
- 文案 260–340 字，标题 ≤20 字，恰好 10 个标签，必含 `#大众点评真探官` `#笔记任务中心` `#每日成长任务`。
- 全文不透露时间线索（星期几/周末/早中晚/饭点/季节/日期牌）。
- 不虚构：没排队不写排队，没到店不写去了，没读到评分就不写评分。
- **发布永远由用户自己点**，不代发、不模拟点击、不碰虚拟定位。

## 第三方依赖（本仓库不包含它们的代码）

| 项目 | 用途 | 本仓库如何对待 |
|---|---|---|
| [Tencent/BrowserSkill](https://github.com/Tencent/BrowserSkill)（MIT） | 复用已登录浏览器读页面 | **不内附**。请自行安装；如要再分发，须保留其 MIT 许可与版权声明 |
| [wy1040489623-tech/ayi-tandian-skill](https://github.com/wy1040489623-tech/ayi-tandian-skill) | 小红书采图脚本 `xhs_downloader_v4.py` | **不内附**（该仓库未声明开源许可）。请自行 clone 使用；若你要再分发，请先取得作者授权 |
| Trip.com 商户页 | 点评 403 时的数据兜底 | 仅运行时访问公开页面，不缓存不转售 |

详见 NOTICE.md。

## 致谢

这套流程能跑起来，靠的是两个开源项目的作者先把地基打了：

- **[Tencent/BrowserSkill](https://github.com/Tencent/BrowserSkill)**（bsk，MIT 许可）—— 一套**操控真实已登录浏览器**的工具（CLI + 扩展），不只是「读页面」：导航、点击、填表、标签页管理、截图与录屏、DOM 快照与表格抽取、网络与控制台抓包、设备模拟、原生弹窗处理，以及请人接管过验证码的协作机制。这是整条链路里最巧妙的一环，**本项目不包含它的任何代码或二进制**，需要时请自行安装，并保留其 MIT 许可与版权声明。
- **[wy1040489623-tech/ayi-tandian-skill](https://github.com/wy1040489623-tech/ayi-tandian-skill)** —— 小红书采图脚本与「素材→图文」的思路来源。该仓库**未声明开源许可**，因此本项目**不内附其文件**，只在文档里说明去哪安装、怎么调用；如需再分发请先取得作者授权。

本仓库只做一件事：把「选店、取数、筛图、出图、写文案、选入口」这些**流程与规范**沉淀下来，并补上防护性的校验脚本。

## 免责声明

- 本项目只做「把真实体验整理成图文」的流程简化，不提供刷量、刷评、代发、搬运或虚拟定位。
- 图文内容与最终发布由使用者负责；请遵守大众点评与小红书的社区规则。
- 第三方页面结构与风控会变化，脚本可能失效；请以实际运行为准。
- 使用本项目产生的任何收益与风险由使用者自行承担。

## 许可

本仓库自有内容（文档与 `scripts/` 下的脚本）采用 **MIT**，见 LICENSE。
第三方组件按各自许可处理。