# 特别鸣谢

[返回首页](../README.md) · [全部标签索引](UPSTREAM-TAGS.md) · [IP 数据来源](IP-SOURCES.md)

| 来源 | 当前用途 | 标签或内容 |
| :---: | :---: | :---: |
| [V2Fly domain-list-community](https://github.com/v2fly/domain-list-community) | 社区分类、变化发现、品牌细则及拦截标签 | `category-*`、服务文件、`@cn`、`@!cn`、`@ads`、`@telemetry` |
| [Loyalsoldier/v2ray-rules-dat](https://github.com/Loyalsoldier/v2ray-rules-dat) | GeoSite 原生属性、GFW 与 GEOLOCATION-!CN | 国内、广告、国际 AI 与品牌差异只供复核，见[差异报告](../Geo/DIFFERENCES.md) |
| [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) | GeoSite 分类与平台细则交叉验证、新类别和平台候选发现 | 部分数据来自 V2Fly，差异列为候选，同源记录只计一次 |
| [fastoo](https://www.nodeseek.com/space/6028) | 交叉验证补全 | 纯域名，无品牌或属性标签 |
| [SukkaW/Surge](https://github.com/SukkaW/Surge) | 提交与变更文件的发现、冲突信号 | 读取提交与变更文件记录 |
| [Peter Lowe](https://pgl.yoyo.org/adservers/) | Ads 与隐私追踪补充 | 完整 hosts 清单按主机匹配，`onlytrackers=1` 子集补入 Trackers 和 Privacy。去重、放行与暂缓新增的记录见 `.ruleset/blocking-tags.json` |
| [PT-depiler](https://github.com/pt-plugins/PT-depiler) | PrivateTracker | 仅使用有效标记的私有站点及 Tracker 地址，排除公开站点和旧址 |
| [DMaiGit/agh-rules-cn](https://github.com/DMaiGit/agh-rules-cn) | Ads / Telemetry 变化发现与业务放行审计 | `rules.txt` 按用途筛选，`watchlist.txt` 仅观察。Business Allow 的全部域名后缀均来自用户业务必需清单 `user_rules.yaml`。构建时完整保留这份名单，不将其中的后缀写入 Ads。`business_allow.yaml` 仅供复核，不沿用其中的策略名 |
| [zfdang/clash-ruleset-ai-providers](https://github.com/zfdang/clash-ruleset-ai-providers) | AI 平台域名差异与 IP 候选发现 | 收录已确认属于 OpenAI、Anthropic、Antigravity 的专属域名，IP 另列为候选 |
| [dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) | 独立 DNS 策略 | 通用、Apple、Google 加速及异常应答过滤 |
| [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) | Country.mmdb、GeoIP.dat、China CIDR | Country-without-asn.mmdb、增强版 geoip.dat 和 text/cn.txt 取自同一提交 |
| [DB-IP Lite ASN](https://db-ip.com/db/download/ip-to-asn-lite) | ASN.mmdb | 官方月度 ASN Lite 文件，保留原文件与校验摘要 |
| [MetaCubeX/mihomo](https://github.com/MetaCubeX/mihomo) / [SagerNet/sing-box](https://github.com/SagerNet/sing-box) | 二进制格式编译器 | MRS / SRS，参与格式转换 |

## V2Fly 的文件标签与属性

当前固定提交 [`e94a158378ed`](https://github.com/v2fly/domain-list-community/tree/e94a158378ed32c15e3870bdee757fbfb4f4a62b/data) 解析出 1,563 个文件或关联标签、122 个 category-* 分类，以及 41,614 条原始记录。构建工具把已接入的分类展开为平台细则和汇总。各文件的处理结果见[上游去向清单](../.ruleset/source-dispositions.json)。

| 标记 | 含义与本仓库用法 | 原始记录数 |
| :---: | :---: | :---: |
| `@ads` | 广告属性，生成 Ads | 845 |
| `@telemetry` | 遥测属性，独立生成 Telemetry，同时纳入 Privacy | 243 |
| `@cn` | 条目的大陆区域属性，配合业务边界分类 | 1237 |
| `@!cn` | 标记海外区域的属性 | 406 |
| `@-!cn` | 展开 `include` 时排除带 `!cn` 属性的记录 | — |

`category-*` 文件列出分类成员，服务文件提供平台规则，`@...` 标记单条记录的属性。已命名的服务生成独立细则，未命名的域名保留在汇总中。无法归类的记录会注明处理状态。

Ads 收录带 `@ads` 的条目、筛选后的 `category-ads` 记录和补充规则。公司主站即使列在 `category-ads-all` 中，也不会仅凭所属行业被拦截。

B 站的两条上报规则从 [pcdn](../.ruleset/pcdn.txt) 移入 [Ads 补充清单](../.ruleset/registry/ads-extra.txt)。[查看匹配示例与订阅迁移](COMPATIBILITY.md#订阅迁移)。

## 国内补充与业务边界

[fastoo](https://www.nodeseek.com/space/6028) 维护的[域名清单](https://static-file-global.353355.xyz/rules/cn-additional-list.txt) 用于核对 China-Native。本次快照包含 44,611 个不同的域名。构建工具会将清单与已有规则、国际业务例外比对，暂缓收录[存在冲突的域名](../region-conflicts.json)，保留外企直连归属，其余域名经过拦截规则过滤后补入 China-Native。当前快照中的域名[暂停 DNS 复查和失效剔除](PIPELINE.md#如何判定直连域名失效)。平台细则沿用原有分类。

例如 `z.ai` 的国际业务与 `zchat.z.ai` 的大陆业务分别处理。域名注册主体、备案、IP 所在地和实际业务区域分别记录，不能用其中一项替代全部判断。

## 如何核对上游差异

同步时读取 [SukkaW/Surge](https://github.com/SukkaW/Surge) 的提交和文件变更记录。构建工具根据 [dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) 单独生成解析策略，并记录覆盖范围的差异。

上游提交、校验值和来源关系见 [.ruleset/source-lock.json](../.ruleset/source-lock.json)。复核域名归属时，还要看官方说明、技术关联和实测结果。社区分类本身无法证明域名归属。

构建工具展开 [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) 的 `include` 后，与 V2Fly 逐文件比对。独有文件和域名差异只进入候选清单。同源转载只算一份证据。

有证据表明主机用于正常业务时，保留该主机的普通分流规则。仅凭地域或品牌名单不能撤销拦截。在 Ads、pcdn、Privacy 等订阅中，凡是命中该主机的拦截规则都整条移除，包括精确域名、域名后缀、关键词、通配符和正则表达式。未命中受保护主机的独立子域拦截规则仍然保留。

AI 服务商的出口 IP 单独存入 `ai-ip-candidates.json`，供后续复核。

[授权与署名](../NOTICE.md) · [PCDN 组件授权](../licenses/pcdn/NOTICE.md)
