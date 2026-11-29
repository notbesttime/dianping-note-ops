# 每日自动化：执行清单

## 一、建计划（只做一次）

问用户两件事：

1. **以后希望每天几点做？**（建议 19:00–21:00，用户拿到图能顺手发）
2. **每天做几篇？**（默认 1 篇，上限 3 篇）

然后建 DSH 定时任务：

```
schedule_create({
  title: "大众点评笔记·每日生产",
  prompt: "读 dianping-note-ops 的 SKILL.md 与 references/08-automation.md，按清单跑今天的笔记；出图出文案后提醒用户发布，并核对三个必带标签。",
  daily: { time: "<HH:mm:ss>", time_zone: "Asia/Shanghai" }
})
```

建完 `schedule_list` 回读确认，并把「想改时间/篇数随时说」告诉用户。

## 二、每次到点的执行顺序

### 第 0 步：环境（30 秒）
- [ ] `python scripts/check_env.py` 全绿
- [ ] **`python scripts/browser_probe.py --json`** ← 定路线用这一步，别凭印象选
- [ ] 小红书是登录态（在用户实际用的那个浏览器里）
- [ ] 空闲内存 ≥ 1.5GB

### 第 1 步：选店（2 分钟）
- [ ] **先查台账**（这一步不能省）：`python scripts/memory.py check --workspace <工作区> --store "<店名>" --days 7   # 查 published.json`
      退出码 1 就换店。同店不同分店、同商圈同品类也要避开（见 references/03 一点五）
- [ ] 再查商圈：`python scripts/memory.py check --workspace <工作区> --area "<商圈>" --days 7`
- [ ] 看用户有没有指定店；没有就按 references/03 的规则挑 2–3 个候选，**让用户点一个**（不要自己拍板就开做）
- [ ] 搜一次 XHS 看有没有避雷帖，有就放弃这家
- [ ] 放弃的店也写台账（`--status 已放弃`），下次搜到同店直接跳过

### 第 2 步：取数（2 分钟）
- [ ] 按第 0 步探测出的路线取数（references/06 零点五）：
      - bsk 可用 → `python scripts/bsk_helper.py poi "<店名>"` 拿 uid →
        `python scripts/bsk_helper.py detail <uid>` 拿地址/电话/营业/人均/评分/榜单
      - 只有 CDP → `python scripts/cdp_read.py "<url>" 8` 读 innerText
      - 两者都有 → 混合：bsk 开页面，页面内 fetch 拿 JSON（最快）
- [ ] 点评 `/shop/<id>` 读 innerText；403 就转 Trip.com JSON-LD
- [ ] 记下：全名/商圈/地址/营业时间/评分与条数/人均/招牌/一条真实差评
- [ ] 拿不到的字段，明确标记为“未读取”，文案里就不写

### 第 3 步：采图（3–5 分钟）
- [ ] 关键词：先精确店名，再「店名+招牌菜」
- [ ] `--count 12`，拿到 ≥7 张候选
- [ ] 采图默认走 CDP（隔离 profile，不污染用户日常浏览器）；
      用哪个浏览器取决于第 0 步探测到的小红书登录态在哪
- [ ] 不够就补采一轮；还不行 → 告诉用户图不够，请补拍或换店

### 第 4 步：筛图（2 分钟）
- [ ] `contact_sheet.py` 出总览图
- [ ] 按 references/04 的 12 类逐张剔
- [ ] 门头图核对店名（含分店）
- [ ] `check_dedup.py` 确认没有近似重复

### 第 5 步：出图（1 分钟）
- [ ] `build_note.py` 一次生成：封面 + 单图 + 拼图 + 店铺关键词.txt + 笔记.txt
- [ ] 脚本会断言“零复用”和“拼图内不重复”，断言失败就改配置重跑
- [ ] 逐张看封面：字没被裁、写的是图里的菜、没有价格和促销词

### 第 6 步：文案（3 分钟）
- [ ] 四段式，260–340 字，标题 ≤20 字
- [ ] 恰好 10 个标签，前 3 个固定
- [ ] `check_copy.py` 全绿（字数/标签/时间词/禁词）

### 第 7 步：交付（1 分钟）
- [ ] 把封面 + 笔记 txt 呈现给用户
- [ ] 报清：店名、图数、字数、标签数、数据来源、哪些字段没读到
- [ ] 提醒五条（尤其入口：任务中心任务 / 真探官 / 打卡）
- [ ] 让用户发布后回一句“发了没”，并把结果记进 README
- [ ] **立刻记台账**（写回 published.json，多 agent 共用；做完全篇马上记，不要攒到明天）：
      `python scripts/memory.py add --workspace <工作区> --store "<全名含分店>" --area "<城市+区+社区+门牌>" --title "<标题>" --picks "<选了哪几张图，几个字>" --notes "<图数/字数/数据来源>" --status 未确认`

## 三、每天不要超过

- 单账号每天 **≤3 篇**（超过容易判低质）
- 同一家店两篇要隔开，且角度必须不同
- 连续发布比爆发式发布更容易过审

## 四、跑完要写回 README

在 workspace 的 `README.md` 里追加一小节：

```
### <日期> 批次（N 篇）
- <店名>（<商圈>，<图数> 图，<字数> 字）
选图/筛图记录、数据来源、未核实项、弃用候选与原因
```

踩到新坑就追加到 references/07-troubleshooting.md —— 这个文件是越用越值的。