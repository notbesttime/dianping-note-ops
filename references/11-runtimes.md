# 运行时自适应：不装 Python 也能出图

> 2026-12-02 新增。起因：用户问「别人用这个 skill 是不是需要下载 Python，有没有替代方案」。

## 一句话

**出图不强制依赖 Python。** 调度器 `scripts/image_dispatch.py` 会探测本机可用后端并自动选：

    python scripts/image_dispatch.py probe

```json
{
  "backends": ["python-pillow", "powershell", "node"],
  "primary": "python-pillow",
  "zero_install": true
}
```

## 三个后端

| 后端 | 依赖 | 安装成本 | 封面中文 | 跨平台 |
|---|---|---|---|---|
| `python-pillow` | Python 3.9+ / Pillow | `pip i Pillow` | ✅ 站酷快乐体 | Win/Mac/Linux |
| `powershell` | **无**（Windows 自带 .NET） | **零安装** | ✅ 微软雅黑 | 仅 Windows |
| `node` | Node 18+ / `jpeg-js` `pngjs` | `npm i jpeg-js pngjs` | ⚠️ 需 `sharp` | Win/Mac/Linux |

## 各后端能做什么

| 能力 | pillow | powershell | node |
|---|---|---|---|
| 裁剪填充 crop_fill | ✅ | ✅ | ✅ |
| 拼图 tb2/t1b2/t2b1 | ✅ | ✅ | ✅ |
| 封面渐变 | ✅ | ✅ | ✅ |
| 封面中文文字 | ✅ 站酷快乐体 | ✅ 微软雅黑 | ⚠️ 需 sharp，否则出无字图+sidecar |
| 感知哈希查重 | ✅ | ✅ | ✅（需自写 ahash） |
| 总览图 | ✅ | ✅ | ❌ |

> 三个后端的**感知哈希算法完全一致**（16×16 灰度 + LANCZOS + 均值阈值），
> 所以查重结论可以互相印证，阈值 40 也通用。

## 为什么 PowerShell 后端能做到零安装

Windows 10/11 自带 **.NET Framework 的 System.Drawing**：

    powershell.exe -NoProfile -Command "Add-Type -AssemblyName System.Drawing"

它原生支持：JPEG 解码/编码、双三次缩放、裁剪、Bitmap 合成、渐变画刷、
TrueType 字体渲染（微软雅黑）、像素读取——正好覆盖出图所需的全部能力。

**代价**：封面字体只有微软雅黑，没有站酷快乐体那麼跳脱。
如果你更在意字体，就把 Pillow 装上；调度器会自动优先用它。

## 两个坑（写 .ps1 必看）

1. **文件必须存成 UTF-8 with BOM**。
   PowerShell 5.1 读无 BOM 的 UTF-8 会按 GBK 解，中文字符串被截断 →
   语法错误「字符串缺少终止符」。
2. **`param()` 必须在文件最开头**（BOM 之后、任何语句之前）。
   放在中间会被当成命令，报「无法将 param 项识别为 cmdlet」。
3. **`New-Object Type(a, b, c)` 里不能带表达式**：
   `New-Object Rectangle(0, $H - $gh, $W, $gh)` 会把减号当参数分隔符 →
   「op_Subtraction 找不到」。先 `$y = $H - $gh` 再传进去。

## 没有后端怎么办：施工单模式

`probe` 返回 `backends: []` 时，**不要卡住、也不要只回一句「做不了」**：

照常完成决策层，产出一份「施工单」交给用户：

    1. 店铺全名 / 商圈 / 地址 / 营业时间 / 评分条数（注明来源）
    2. 选定的 7 张源图编号 + 每张一句话说明
    3. 封面用哪张 + 封面三行大字
    4. 单图清单 + 拼图分组（每张源图只用一次）
    5. 完整文案（标题 + 正文 + 门店两行 + 10 个标签）
    6. 发布入口建议 + 五条提醒

文案和选图方案才是这套流程的主要产出，图片可以在任何有环境的机器上补跑。

## 跨平台小结

| 系统 | 推荐路径 |
|---|---|
| Windows | 装 Pillow（字体最好）；不装就用 PowerShell 后端（零安装） |
| macOS | 装 Pillow；或 `pip i Pillow` 之外用 Node + sharp |
| Linux | 装 Pillow（apt/pip 均可） |

## Python 本体也不是必须

`image_dispatch.py` 本身是 Python，但它只做「探测 + 分发」。
如果你连 Python 都没有，Windows 上可以直接调后端：

    powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/image_ops.ps1 -Job job.json

`job.json` 的结构与 `build_note.py` 一致（`src_files` / `cover` / `cover_lines` /
`cover_sub` / `singles` / `collages` / `out_dir`）。
