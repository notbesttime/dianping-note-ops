---
name: dianping-note-ops
description: 大众点评探店笔记流水线：选店→取真实数据→小红书采图→零复用拼图与封面→合规文案→发布入口引导，并能设置每日自动化。当用户说“做一篇大众点评笔记/探店笔记/发点评/涨真探官进度/靠点评赚点零花钱/每天自动做一篇/点评图文副业”时使用。
---

# 大众点评探店笔记流水线

一句话：把「今天发哪家店、图从哪来、文案怎么写、从哪个入口发」这一整套，压成一条能每天自动跑的生产线。

适用对象：想靠大众点评的图文笔记赚零花钱的普通用户（学生、上班族都行）。
技术底座三件套：本 skill 的流程规范 + ayi-tandian-skill（采图/拼图/封面脚本）+ 浏览器（**CDP 或 bsk，开工先探测自己选**）。

> **可移植性**：方法论、scripts/ 里的 Python 脚本、连浏览器的 bsk（独立 CLI）、采图脚本都通用；**真正绑 DSH 的只有 schedule_create 定时任务**这一处（以及 DSH 注入的 bsk_* 便利工具）。换到别的 agent/系统见 **references/09-portability.md**。

## 一、开工前先问用户（问一次，别反复问）

**做哪篇相关：**

1. **今天做哪家店？** 用户给了店名就照做；说“最近的”“随便挑一家”时，按下面的挑店规则给 2–3 个候选让用户点一个。
2. **做几篇？** 默认 1 篇；同一家店最多 2 篇，两篇切入角度必须不同（一篇写招牌菜、一篇写环境/性价比之类）。
3. **图从哪来？** 默认我去小红书抓；用户有实拍图就优先用实拍（实拍当封面，网络图补细节）。

**浏览器相关（第一次开工问，之后记着别再问）：**

4. **你平时用哪个浏览器？小红书登录态在哪个浏览器里？**
   → 采图要用「已登录小红书」那个浏览器；错了会采回来一堆「仅封面」。
5. **Edge（或你用的浏览器）装了 BrowserSkill 扩展吗？**
   → 装了才能用 bsk 复用登录态读点评/地图；没装就全走 CDP，
   但要在 CDP 那个窗口手动登录一次。

问完跑 `python scripts/browser_probe.py --json` 确认现状，把结论记下来。

## 一点五、三条铁律（每次开工先过一遍）

### 0. 出图后端：先探测，零安装也能跑

**别假设对方装了 Python。** 开工先探测：

    python scripts/image_dispatch.py probe

它会返回可用后端列表。调度器会自动选，**你不需要关心**——
但要知道结论，因为这决定了拿到的是「成品图」还是「施工单」：

| 后端 | 需要什么 | 封面中文 |
|---|---|---|
| `python-pillow` | Python + Pillow（`pip i Pillow`） | ✅ 站酷快乐体 |
| `powershell` | **Windows 自带 .NET，零安装** | ✅ 微软雅黑 |
| `node` | Node + `npm i jpeg-js pngjs` | ⚠️ 需再装 `sharp` 才有中文 |
| `none` | 都没有 | — |

**`none` 时不要卡住**：照常选店、取数、写文案、出「施工单」（选图方案 + 完整文案），
告诉用户「图需要在有 Python/PowerShell 的机器上跑一次 scripts/build_note.py」。

调度器命令（等价于直接调 build_note.py，但会自动挑后端）：

    python scripts/image_dispatch.py build   <job.json>
    python scripts/image_dispatch.py dedup   <图目录> [阈值]
    python scripts/image_dispatch.py sheet   <图目录> <输出.jpg> [列数]

### 1. 浏览器路线：先探测，AI 自己判断

CDP 和 bsk **是两条都能走通的路，不是二选一**。开工先探测，不要凭印象选：

    python scripts/browser_probe.py --json          # 看现状
    python scripts/browser_probe.py --start-bsk    # 顺带把 bsk daemon 拉起来
    python scripts/browser_probe.py --start-cdp    # 顺带把 9222 调试窗口拉起来

判断依据只有一个：**哪个浏览器里有这个站点的登录态**。
有登录态的那条路读任何页面都不会撞「验证中心」滑块。

- bsk daemon 活着 → 读页面用 bsk（`scripts/bsk_helper.py`），采图用 CDP（隔离 profile，不污染人的浏览器）
- 没 bsk → 全部走 CDP，但要在那个窗口手动登录一次
- 两条都通 → **混合最省事**：bsk 开页面拿身份，页面内 `fetch` 拿 JSON

**问用户一次即可**：平时用哪个浏览器？小红书登录态在哪个浏览器？Edge 装 BrowserSkill 扩展了吗？
（这是 bsk 唯一门槛——bsk = daemon + 扩展 + CLI，扩展在哪个浏览器上就只能控制那个。）
问完记下来，别每篇重问。详见 references/06-browser-automation.md 零点五。

### 2. 选店前先查 published.json，一周内不重复

`published.json` 是**多 agent 共用**的已写店台账，**每个 agent 都要读它**。

    python scripts/memory.py check --workspace <工作区> --store "<店名>" --days 7
    # 或者用底层脚本：python scripts/check_published.py "<店名>"

退出码 1 = 最近写过，换店。**粒度要到分店**：「岳阳」不算，「姜家小馆(太阳桥市场店)」才算。
同名品牌同城多店很常见（拾余年有岳阳楼店/五里牌店，姜家小馆长沙还有一家）。

再查一次**商圈**（同商圈同品类连续发也容易判低质）：

    python scripts/memory.py check --workspace <工作区> --area "<商圈>" --days 7

> 2026-11-29 教训：防空洞土菜馆 11-25 已在 published.json 里，
> 因为没查它又做了一遍。**开工第一步就查，别等做完才发现。**

### 3. 每篇做完立刻记回 published.json

    python scripts/memory.py add --workspace <工作区> \
      --store "<全名含分店>" \
      --area "<城市+区+社区+街道门牌>" \
      --title "<标题>" \
      --picks "<选了哪几张图，几个字>" \
      --notes "<图数/字数/数据来源/榜单>" \
      --status 未确认

写回的是 published.json，字段：

| 字段 | 写什么 |
|---|---|
| `name` | 店全名，**必须带分店后缀** |
| `date` / `status` | 日期 / 未确认·已发布·已放弃 |
| `area` | 商圈+街道门牌 → 用来查同商圈 |
| `picks` | 这篇选了哪些图（几个字）→ 下一轮避开重复画面 |
| `notes` | 其他补充：图数/字数/数据来源/榜单/放弃原因 |

**放弃的店也要记**（`--status 已放弃`），下次搜到同一家直接跳过：

    python scripts/memory.py add --workspace <工作区> --store "<店名>" \
      --area "<位置>" --picks "<为什么放弃>" --notes "<避雷帖/异地/图文不符>" --status 已放弃

## 二、硬性红线（违反任何一条就重做）

- 图只能来自**小红书实拍**或**用户实拍**，绝不用大众点评店铺页的图（有平台水印）。
- **一张源图在整套成品里只出现一次**；绝不把一张图裁成多块当多张用。
- 每家店**至少 6 张图**（封面 1 + 单图/拼图若干）。图不够就补采，补不到就**让用户手动从小红书存图**（见 references/10），不要凑数。
- 封面统一「单张实拍 + 底部渐变 + 站酷快乐体大字」，**不做九宫格**（源图不足 9 张时九宫格必然重复）。
- **门头/店名必须对得上**。小红书按店名搜常命中同名异地分店，门头不符整套作废，不能拿来凑数。
- 文案 **260–340 字**，标题 **≤20 字**，**恰好 10 个标签**，其中必须有这三个：
  `#大众点评真探官` `#笔记任务中心` `#每日成长任务`
- **全文不透露时间线索**：星期几、周末、早中晚、饭点、上下班、季节、天气、日期牌（如照片里的“DEC 12”）都不写。
- **不虚构**：没排队不写排队，没到店不写“我去了”，没读到评分就不写评分。
- 禁极限词（最/第一/天花板/绝了/必吃/首选…），禁平台名（小红书/抖音/美团/大众点评）出现在正文里，禁价格报账话术。

## 三、七环节（每篇必须走完）

| # | 环节 | 关键动作 | 详见 |
|---|---|---|---|
| 1 | 定店 | 处理“最近的一家”“步行街那家”这类模糊需求 | references/03-picking-store.md |
| 2 | 取真实数据 | 评分/人均/地址/营业时间/招牌菜/真实评价 | references/03-picking-store.md |
| 3 | 采图 | 小红书搜索 + 高清下载 + 首轮质检；**失败先诊断再兜底** | references/04-images.md、references/10-image-fallback.md |
| 4 | 筛图 | 逐张看，剔 12 类废图 | references/04-images.md |
| 5 | 出图 | 封面 + 单图 + 拼图，零复用 | references/04-images.md |
| 6 | 写文案 | 结构 + 禁词 + 标签 + 校验脚本 | references/05-copywriting.md |
| 7 | 交付 | 告诉用户发哪个入口、怎么关联店铺 | references/02-publishing.md |

> **收尾必做**：跑一次 `python scripts/cleanup_raw.py <工作区>`，
> 把采集器存下的原始图和 P_ 去重版删掉。只留 `笔记 1/`（成品）、
> `原图/`（改动备用）和两个 txt。否则一家店会留 50 多张废图。

## 四、发布这一步永远是用户自己点

我不代发、不模拟点击发布、不碰虚拟定位。我要做的是：把图、文案、店铺名准备好，然后**明确告诉用户从哪个入口进**——不同入口对应不同的奖励进度，见 references/02-publishing.md。

## 五、每天自动一篇（用户要的自动化）

用户启用自动化时，**先问两个问题**，再建计划：

1. 「以后希望每天几点做？」→ 建议 19:00–21:00 之间（用户方便在手机上发布）。
2. 「每天做几篇？」→ 默认 1 篇，最多 3 篇；同店两篇要隔开。

拿到时间和篇数后，用 `schedule_create`（DSH 定时提醒）建一个每日任务，prompt 里写明：

> 到点了：先读 dianping-note-ops 的 SKILL.md 与 references/08-automation.md，按清单跑今天的篇数；出图出文案后提醒用户发布，并核对三个必带标签是否都在。

建好后回读 `schedule_list` 确认时间与篇数，把结果告诉用户，并说明「想改时间/篇数随时说」。

完整每日清单见 references/08-automation.md。

## 六、必须转告用户的五条（每次开工、每次收尾都要提）

1. **任务中心里有「发布一篇去过的地方」这类任务时，必须从这个任务的「写笔记」入口进**，否则不算完成该任务。
2. **想推进「真探官」的进度或评级，发布时走「真探官」按钮**，不要走普通发布。
3. **出去玩顺手看看周围有没有可打卡的地方**，尤其是「创作分成」里出现过的门店；打卡后再发布，能拿到流量和收入。
4. **发布后可以再去做评论打卡**，只有好处没有坏处，但不必每条都评。
5. **提倡真实消费后按自己的感受写真实评价**。这个 skill 只是告诉用户：逛完吃完可以把感受写成图文换点零用钱，并且把繁琐步骤简化了——不是让人假装去过、也不是刷单。

## 七、文件导航

| 文件 | 内容 |
|---|---|
| references/01-money-rules.md | 收益从哪来、现在还剩什么、达标线 |
| references/02-publishing.md | 发布入口矩阵 + 五条提醒的完整版 |
| references/03-picking-store.md | 选店、取数（点评 403 时的备用源）、分店核对 |
| references/04-images.md | 采图参数、12 类废图、拼图/封面生成规则 |
| references/05-copywriting.md | 四段式结构、禁词表、10 个标签公式、校验 |
| references/06-browser-automation.md | bsk 与 Chrome 9222 的实操命令 |
| references/07-troubleshooting.md | 26 条实战踩坑 |
| references/08-automation.md | 每日自动化的执行清单 |
| references/09-portability.md | 哪些绑 DSH、换环境怎么替代（给非 DSH 的 AI 看） |
| references/10-image-fallback.md | **采图失败怎么诊断、怎么兜底（手动采图）** |
| scripts/ | 脚本：`memory.py`（已写店台账）、`bsk_helper.py`（bsk 读页面/查 POI）、`check_env.py`、`xhs_search.py`、`cdp_read.py`、`contact_sheet.py`、`check_dedup.py`、`build_note.py`、`check_copy.py`、`cleanup_raw.py`（清理原始图） |

## 七点五、先确认这个 agent 能干到哪一步

任何 agent（不管它是不是 DSH）接手前，先让它跑：

    python scripts/probe_capability.py

得到 [A] 全流程 / [B] 半自动 / [C] 纯文案 之一，再决定走完整七步还是「纯文案模式」。
判断标准只有「能执行 Python(Pillow) + 能读写本地文件」，与是否云端无关。

## 八、环境自检（第一次用先跑一遍）

| 依赖 | 检查方式 | 缺了怎么办 |
|---|---|---|
| Python + 依赖 | `python scripts/check_env.py` | `pip install -r requirements.txt`（Pillow/numpy/requests/websocket-client/opencv/rapidocr/ultralytics） |
| ayi-tandian-skill | 目录是否存在 | `git -c http.version=HTTP/1.1 clone --depth 1 https://github.com/wy1040489623-tech/ayi-tandian-skill.git` |
| Chrome 调试端口 | `python scripts/cdp_read.py --ping` | 用 scripts/xhs_env.ps1 拉起 9222 窗口并登录小红书 |
| bsk CLI | `bsk status` | 见 references/06 |
| 内存 | Windows 至少留 1.5GB 空闲 | 关掉多余 Chrome 标签；采集串行跑，别并行 |

## 九、输出长什么样

```
<日期>/<店铺全名>/
├── 店铺关键词.txt        # 店名/品类/商圈/地址/时间/评分/招牌/数据来源/风险提示
├── 原图/源图_01..NN.jpg  # 用到的源图备份（原样，不加工）
└── 笔记 1/
    ├── 商铺点评笔记_封面.jpg
    ├── 单图_1..N.jpg
    ├── mix_1..N.jpg      # 拼图（上下两拼/上一下二）
    └── 商铺点评笔记.txt  # 标题 + 正文 + 门店信息 + 10 个标签
```
## 十、换到非 DSH 环境（摘要）

- **读页面**：不用 bsk，直接跑 scripts/cdp_read.py <url>，只要有开了 9222 的 Chrome/Edge。
- **过验证码**：没有 request-help 面板，就暂停请用户手动处理，处理完继续。
- **定时**：没有 schedule_create，就用系统 cron / Windows 计划任务，prompt 抄 references/09-portability.md 第五节的模板。
- **安装**：没有 junction，就把整个目录拷进目标工具的技能目录，或直接喂 SKILL.md。
- **占位符**：{{SECRET_xxx}} 是 DSH 运行时替换，搬走要改写成真实值或环境变量。

完整对照表见 references/09-portability.md。