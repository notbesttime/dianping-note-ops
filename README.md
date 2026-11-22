# dianping-note-ops · 大众点评探店笔记流水线

把「今天发哪家店、图从哪来、文案怎么写、从哪个入口发」压成一条能每天自动跑的生产线。
适用于任何**能执行 Python、能读写本地文件**的 AI agent（本地 CLI、带电脑端的对话产品都行）。

> 先跑探针，别猜自己能不能用：`python scripts/probe_capability.py`
> 结论 [A] 全流程 / [B] 半自动（采图要人工）/ [C] 纯文案。

## 它解决什么

- **选店**：给店名、给「最近的」、「随便挑」，都能落到具体门店（含分店核对）。
- **取真实数据**：评分/人均/地址/营业时间/招牌菜/真实评价；点评 403 时用 Trip.com 的 JSON-LD 兜底。
- **采图**：小红书实拍，一门店至少 6 张可用图。
- **出图**：封面 + 单图 + 拼图，**一张源图只用一次**，不做九宫格。
- **写文案**：260–340 字四段式，禁词校验，恰好 10 个标签。
- **发布指引**：不同奖励对应不同入口，别发错池子。
- **每天自动**：问清时间与篇数后建定时任务。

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
scripts/                 probe / check_env / xhs_env / cdp_read / xhs_search
                         contact_sheet / check_dedup / build_note / check_copy
                         check_published / requirements
bundle/                  给非文件系统 agent 的一页提示词 + 多平台部署说明
```

## 使用

```bash
# 0. 先看这个 agent 能干到哪一步
python scripts/probe_capability.py

# 1. 查这家店做过没
python scripts/check_published.py "店名"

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