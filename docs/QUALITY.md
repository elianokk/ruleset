# 规则质量报告

[返回首页](../README.md) · [构建流程](PIPELINE.md) · [逐项结果](../.ruleset/quality-report.json)

本次核对 8 款客户端的 1,536 份订阅。50 个品牌涵盖登记的 132 项关联产品和区域细则。检查范围包括域名、IPv4 和 IPv6 网段。

## 哪条规则先匹配

八类汇总之间有 20 处域名重叠，与两份直连规则另有 40 处重叠。下表按[订阅示例](../Quantumult-X/订阅示例.conf)中启用的顺序核对。示例用 `China` 覆盖 `China-Native`。

| 订阅 | 同时匹配 | 优先匹配 | 重叠数 |
| :--- | :--- | :--- | ---: |
| AI Intl | China-Native | AI Intl | 37 |
| AI Intl | Social Intl | AI Intl | 5 |
| Banks | China-Native | Banks | 1 |
| Games Intl | Media Intl | Games Intl | 5 |
| Games Intl | News-Intl | Games Intl | 1 |
| Media Intl | Foreign Direct | Foreign Direct | 2 |
| Media Intl | News-Intl | Media Intl | 6 |
| Media Intl | Social Intl | Media Intl | 2 |
| News-Intl | Social Intl | News-Intl | 1 |

例如，`iosapps.itunes.apple.com` 同时匹配外企中国区和媒体规则。示例先匹配 `Foreign Direct`，下载走直连。把 `Media Intl` 放在前面，下载就会走媒体线路。

每处重叠都须有[审核记录](../.ruleset/registry/overlap-policy.json)。精确域名和后缀分别核对。发现未登记的重叠或示例顺序不符时，发布会停止。

## 放行与误拦

- `Business Allow` 的 28 个后缀都在 `Ads` 中。每个后缀分别测试原域名、一级和二级子域名。只启用 `Ads` 时拦截，先启用 `Business Allow` 时按业务线路放行。
- 9 份拦截规则均未命中 101 个登录、支付、验证码、推送、下载和 DNS 等样本。测试包含关键词和正则表达式，未实际登录或交易。
- 61 组分流测试核对产品、品牌、业务汇总和直连的匹配顺序。例如，多邻国考试中国站 `englishtest.duolingo.cn` 走外企直连，国际站 `englishtest.duolingo.com` 保留在 Duolingo。
- 示例中的拦截规则先匹配 6 个统计和追踪主机。例如，`metrics.icloud.com` 命中 Ads，`icloud.com` 仍可正常匹配 iCloud。
- 单独核对 Vercel 和 Zendesk 上的 9 个业务主机。把整个平台的后缀加入订阅会中止发布。

## 新品牌收录范围

Kakao 的共享登录和 API 归品牌总订阅。KakaoTalk 通用链接归社交，银行、支付、游戏和音乐分别归入对应汇总。Intuit 收录 QuickBooks 接口、TurboTax 和 Mailchimp 等服务。Pearson 和 Acer 各有一份中国区细则。

四个品牌还有 158 条上游记录待核对。可在[品牌审核清单](../.ruleset/brand-coverage.json)的 `unreviewed_brand_rules` 中查看。

## 待复核域名

[分类时暂缓](../.ruleset/quality-held.json) 0 条来源记录。[大陆补充清单](../region-conflicts.json)另有 60 个域名暂缓加入本土直连，其中 0 个因名称需要核实。

现有订阅中有 249 个域名因近似拼写、账户或服务名称、历史产品等原因待核对。其中 107 个见于 Facebook。仅凭名称无法判断归属，原有匹配范围保持不变。

另有 33 个 iCloud 后缀需要核对具体用途。这些后缀单独列在逐项结果的 `icloud_usage_review` 中。

## IP 网段交叉

`China-Native` 和 `China` 都保留了来源清单的 4,139 段 IPv4 和 1,292 段 IPv6。`China` 等于 `China-Native` 与 `Foreign Direct` 的并集。

36 份订阅含有 IP，共有 61 对订阅的地址范围相交。品牌包含产品、业务汇总包含平台时，同一地址会出现在多份订阅中。下表只列出与本土直连相交的订阅。

| 另一份订阅 | IPv4 交集 | IPv6 交集 | 示例 |
| :--- | ---: | ---: | :--- |
| Apple | 6 | 0 | `60.29.205.104/32` |
| Apple CN | 6 | 0 | `60.29.205.104/32` |
| Apple Pay | 6 | 0 | `60.29.205.104/32` |
| Communication | 10 | 0 | `101.36.167.0/24` |
| DNS CN | 5 | 4 | `119.29.29.29/32` |
| Foreign Direct | 6 | 0 | `60.29.205.104/32` |
| Zoom | 10 | 0 | `101.36.167.0/24` |

交集按合并相邻网段后的 CIDR 数量统计。相同地址可能出现在多行。如需把某项服务分到其他线路，请把它放在全国网段之前。[查看各订阅的 IP 覆盖](IP-COVERAGE.md)

## 上游分组还有哪些缺口

Loyalsoldier `202612132204` 中有 672 个分组在本仓库没有同名订阅或兼容映射。将每组规则与所有客户端订阅的并集比较，得到下表。

| 覆盖情况 | 分组数 |
| :--- | ---: |
| 全部覆盖 | 156 |
| 部分覆盖 | 113 |
| 未覆盖 | 403 |
| 空分组 | 0 |

同一域名可能出现在其他业务或拦截规则里。覆盖数只说明能否匹配，无法证明业务分类正确。关键词和正则只比较同类型的原文。[查看 GeoSite 差异](../Geo/DIFFERENCES.md)

V2Fly `de0da556efce` · 全国网段 `188fad39574a` · 最近一次[生命周期检查](../.ruleset/lifecycle-report.json) 2026-12-14
