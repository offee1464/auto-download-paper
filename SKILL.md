---
name: paper-fetch
description: 按用户给出的 DOI/标题清单，从需要机构 IP 授权的出版社（IEEE Xplore、ScienceDirect、Springer、Wiley 等）逐篇下载论文 PDF 并归档。当用户要求"帮我下载论文""把这批文献下下来""这篇能不能拿到全文"，或问能否自动批量下文献时加载。包含机构授权校验、浏览器取 PDF、UUID 下载文件回收、命名归档，以及限速与封禁红线。不做按主题的批量抓取。
---

# 论文 PDF 逐篇获取与归档

## 这个 skill 解决什么

用户有机构 IP 授权（例如 Tianjin University），但出版社把 PDF 锁在**内嵌预览器**里：

- 网页上的 PDF 按钮打开的是 `stamp.jsp` 壳页，PDF 在 iframe 里；
- 浏览器 pref `always_open_pdf_externally` 只对**顶层** PDF 生效，iframe 里仍然预览；
- 直接 HTTP 请求 PDF 地址会被 CDN/Akamai 拦（IEEE 返回 502），因为它要浏览器会话。

所以要存盘只能**在预览器工具栏点"软盘"**，文件落在自动化驱动的下载目录里、文件名是 UUID。

## 红线（先读完再动手）

- 只处理用户**明确给出的清单**（DOI / 标题 / 文章 URL）。不按主题检索后批量抓、不遍历 DOI 号段、不并发。
- 每篇之间**随机 30–90 秒**；单批**不超过 20 篇**。
- 出现 403 / 429 / 验证码 / 要求登录 / 二次验证 → **立刻停**，把"已下 / 未下"分开报告。
- 出版社许可普遍禁止"系统性下载"。触发后是**整校 IP 被封**，全校当天都下不了。这条比速度重要得多。
- 不伪造请求头对抗风控，不下载本校订阅范围外的内容。

## 请求预算（硬上限，按用户要求写死）

| 项 | 上限 |
|---|---|
| 每篇页面动作 | 3 次（文章页 → PDF 页 → 点软盘），同一页重复加载 ≤2 次 |
| 单批篇数 | 10 篇 |
| 篇间隔 | 30–90 秒随机 |
| 单次会话累计 | 50 次页面加载，到量即停 |
| Cloudflare 挑战 / 403 / 429 | 不重试，立即停下并问用户 |
| 任务结束 | 关闭浏览器窗口，不留后台刷新 |

超预算不是"再试一次"的理由；宁可少下几篇，不动账。

## 前置检查（每次开工跑一遍）

1. **机构身份**：打开任意一篇，页面应显示 `Access provided by: <学校名>`。没有就停下报告，别硬下。
2. **下载开关**：`%USERPROFILE%\.dsh\browser-profiles\playwright\Default\Preferences` 里
   `plugins.always_open_pdf_externally` 应为 `true`。
3. **下载目录**：`%USERPROFILE%\Downloads\dsh-browser\`，文件名 UUID、**无扩展名**。
   核对下载记录可读同目录 `Default\History` 的 `downloads` 表（`state=1` 表示完成）。

## 单篇流程

1. 打开文章页：`https://ieeexplore.ieee.org/document/<arnumber>`，或从 DOI 跳转。
2. 确认 `Access provided by:` 是本校。
3. 点页面正文区的 **PDF** 链接（不是工具栏、不是文件菜单）。
4. `browser_wait` 5–8 秒，再 `browser_screenshot` 确认预览器已渲染（能看到论文页眉和页码）。
5. **截图 → 裁工具栏 → 认出软盘图标 → 点它**（见下节）。
6. 轮询 `Downloads\dsh-browser` 出现新文件，通常 1–3 秒。
7. 用 `scripts/archive_download.py` 校验 `%PDF-` 并归档。

## 工具栏坐标：每次重新算，不要记死

窗口宽度一变坐标就错。方法：

1. `browser_screenshot` 截**当前预览页**（截的是页面视口，不含浏览器外框）。
2. 裁 `y = 0..40`、`x = 右半屏` 的横条，放大 4 倍，`read_image` 看图标。
3. 右侧顺序通常是：**搜索 / 打印 / 软盘(下载) / 设置**。找准软盘中心。
4. 换算回 CSS 像素：`CSS = 裁剪起点 + 放大图坐标 / 4`，然后 `browser_click(x, y)`。

误点不用担心：打印会弹打印预览、设置会弹菜单，`Escape` 关掉重来即可。

## 归档

```bash
python scripts/archive_download.py \
  --name "2026_Tackett_Load-Shedding_IEEE-CCTA.pdf" \
  --dest "D:\\MyFiles\\DeepseekHarmnessFiles\\网管\\专题\\论文" \
  --since-minutes 5
```

脚本行为：在时间窗内取 `Downloads\dsh-browser` 最新的文件 → 读前 4 字节确认 `%PDF` →
复制到 `--dest`（**不删除原件**，驱动可能还要用）→ 打印 JSON（源、字节数、目标）。
失败退出码非 0：`no-new-file` / `not-a-pdf` / `exists`。

命名约定：`年份_第一作者_短标题_期刊或会议缩写.pdf`。
标题取页面 `h1`，作者取第一位，年份取出版年。

## 故障对照

| 现象 | 原因 | 处理 |
|---|---|---|
| 点了 PDF 没反应、目录无新文件 | 预览器还没渲染，或点在壳页上 | 等 5–8 秒，重新截图确认 |
| 有预览但点软盘无新文件 | 坐标偏了（落在图标之间空隙） | 重新裁剪工具栏、重算坐标 |
| 目录有新文件但前 4 字节不是 `%PDF` | 下到的是 HTML 错误页 | 丢弃，检查是否被风控 |
| 出现验证码 / 403 / 429 | 触发风控 | 立即停，报告给用户 |
| `Access provided by:` 消失 | 机构授权失效或流量走了代理 | 见 `references/direct-rules.md` |
| 页面顶部提示 `--no-sandbox` | 正常现象，是自动化浏览器的启动标志 | 忽略 |

## 不做

- 不做搜索引擎式批量抓取、不做并发、不改请求头伪装。
- 不下载超出本校订阅范围的付费内容。
- 不把下载来的 PDF 再分发到公开渠道。
