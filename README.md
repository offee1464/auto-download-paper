# auto-download-paper

一个 **DSH / Claude Skills 兼容的技能**：按 DOI 或标题清单，从需要机构 IP 授权的出版社
（IEEE Xplore、ScienceDirect、Springer、Wiley 等）逐篇下载论文 PDF 并归档。

> 解决的问题：出版社把 PDF 锁在内嵌预览器里 —— 网页上的 PDF 按钮打开的是 `stamp.jsp`
> 壳页，PDF 在 iframe 中；浏览器「始终下载 PDF」的开关只对顶层导航生效，iframe 里仍然预览；
> 直接请求 PDF 地址又会被 CDN（Akamai）拦。所以只能点预览器工具栏的"软盘"存盘，
> 文件还会落在自动化驱动的下载目录里、文件名是 UUID。

## 安装

把本目录放到技能目录下即可（目录名必须与 `SKILL.md` 里的 `name` 一致）：

```bash
# Windows
copy /Y .  "%USERPROFILE%\.dsh\skills\paper-fetch\"

# macOS / Linux
cp -r . ~/.dsh/skills/paper-fetch/
```

已验证：DSH 0.8.x 会话重启/刷新后 `paper-fetch` 会出现在技能清单里。

## 结构

```
SKILL.md                      流程、红线、坐标定位法、故障对照
scripts/archive_download.py   回收 UUID 下载文件 → 校验 %PDF → 命名归档
references/direct-rules.md    机构授权与 Clash 分流（DIRECT 规则、验证方法、坑）
```

## 用法

技能被加载后，agent 会按 `SKILL.md` 执行。归档脚本也可以单独用：

```bash
python scripts/archive_download.py --list --since-minutes 60
python scripts/archive_download.py --name "2026_Author_Short-Title.pdf" \
    --dest "/path/to/papers" --since-minutes 5
```

退出码：`0` 成功、`2` 无新文件、`3` 不是 PDF、`4` 目标已存在。

## 前提

- 浏览器由自动化驱动，下载目录为 `%USERPROFILE%\Downloads\dsh-browser\`（UUID 文件名、无扩展名）。
- `plugins.always_open_pdf_externally = true`（只管顶层 PDF，iframe 仍需手动点软盘）。
- 有机构 IP 授权：文章页会显示 `Access provided by: <学校名>`。

## 使用边界（重要）

- 只处理明确给出的清单；**不做**按主题检索后批量抓取、不做 DOI 号段遍历、不做并发。
- 每篇间隔 30–90 秒，单批 ≤20 篇；出现 403 / 429 / 验证码立即停止。
- 出版社许可普遍禁止"系统性下载"，触发后是**整校 IP 被封**，代价远大于省下的时间。
- 不下载本校订阅范围外的内容，不把 PDF 再分发到公开渠道。

## License

MIT
