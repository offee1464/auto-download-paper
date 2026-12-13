# 机构授权与 Clash 分流（配套记录）

## 结论

本机同时接了两条线，**两条的出口都是学校 IP**（天津·教育网 CERNET）：

| 出口 | 本机地址 | 公网 IP |
|---|---|---|
| 局域网口（默认路由） | 192.168.31.180 | 202.113.11.38 |
| 校园网口 | 172.26.129.221 | 202.113.11.75 |

所以 Clash 里把学术域名设成 `DIRECT`，出版社看到的就是学校 IP，**不需要把流量导回校园网**。

## 必须直连（机构 IP 授权）

IEEE、Springer、Nature、ScienceDirect、Elsevier、Wiley、T&F、SAGE、ACS、AIP、APS、
OUP、Cambridge、Science/AAAS、Cell、PNAS、NEJM、BMJ、Lancet、JAMA、Cochrane、IOP、
RSC、De Gruyter、Karger、Thieme、JSTOR、ProQuest、EBSCO、Clarivate/WoS、Scopus，
以及国内库 CNKI、万方、维普、NSTL（兜底防 GEOIP 误判）。

## 必须保持走代理

- `scholar.google.*` → 谷歌服务组（学校网直连 Google 不通）
- `sci-hub.*` / `libgen.*` → 被墙
- `researchgate.net` → 时好时坏
- `arxiv.org` / `doi.org` / `orcid.org` / `crossref.org` / `pubmed` → 不认学校 IP，走代理更稳

## 生效验证

1. 规则层：`%APPDATA%\com.follow\clash\config.yaml` 里 `rules:` 之后应出现这些
   `DOMAIN-SUFFIX,<域名>,DIRECT`，且位于 `MATCH,节点选择` 之前。
2. 行为层：打开 `https://ieeexplore.ieee.org/`，顶部应显示
   `Access provided by: TIANJIN UNIVERSITY`；
   ScienceDirect 应显示 `Brought to you by: Tianjin University`。

## 持久化方式（择一）

- **覆写脚本**（推荐）：FlClash → 该订阅 → 覆写 → 脚本，`config.rules = added.concat(config.rules || [])`。
  脚本入口必须是模板给的 `const main = (config) => {...}` 形式，且要 `return config`。
- **改 profile**：直接编辑订阅 YAML。注意**手动"更新订阅"会覆盖**，需重贴。

## 坑

- `DOMAIN-SUFFIX,CN,DIRECT` 只匹配 `.cn`，`cnki.net` 这类要靠后面的 `GEOIP,CN,DIRECT`。
- 判定脚本是否生效时，先确认 profile 当前有多少条规则：
  `3942 = 3877(订阅) + 65(覆写)`。订阅更新后 profile 会回到 3877，别把基线搞错。
