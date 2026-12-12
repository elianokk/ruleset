# 特别鸣谢

[返回首页](../README.md) · [全部标签索引](UPSTREAM-TAGS.md) · [IP 体系方法](IP-SOURCES.md)

| 来源 | 当前用途 | 标签或内容 |
| :---: | :---: | :---: |
| [V2Fly domain-list-community](https://github.com/v2fly/domain-list-community) | 社区分类、变化发现、品牌细则及拦截标签 | `category-*`、服务文件、`@cn`、`@!cn`、`@ads`、`@telemetry` |
| [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) | GeoSite 分类与平台细则交叉验证、新类别和平台候选发现 | 与 V2Fly 存在聚合血缘；差异先进入候选，不重复作为独立归属证据 |
| [fastoo](https://www.nodeseek.com/space/6028) | 交叉验证补全 | 纯域名，无品牌或属性标签 |
| [SukkaW/Surge](https://github.com/SukkaW/Surge) | 提交与变更文件的发现、冲突信号 | 读取提交与变更文件记录 |
| [DMaiGit/agh-rules-cn](https://github.com/DMaiGit/agh-rules-cn) | Ads / Telemetry 变化发现与业务放行审计 | `rules.txt`、`watchlist.txt` 用于变化发现；`user_rules.yaml` 生成普通业务规则，并优先排除 Ads / Telemetry 冲突；`business_allow.yaml` 保留作审计，不继承其策略名 |
| [zfdang/clash-ruleset-ai-providers](https://github.com/zfdang/clash-ruleset-ai-providers) | AI 平台域名差异与 IP 候选发现 | OpenAI、Anthropic、Antigravity；明确的厂商专属域名可增量纳入，IP 单独留在候选审计 |
| [dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) | 国内 DNS 加速覆盖差集提示 | `accelerated-domains.china.conf` |
| [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) | Country.mmdb、GeoIP.dat、China CIDR | 同一锁定提交；Country-without-asn、增强 GeoIP.dat、text/cn.txt |
| [DB-IP Lite ASN](https://db-ip.com/db/download/ip-to-asn-lite) | ASN.mmdb | 官方月度 ASN Lite 文件，保留原文件与校验摘要 |
| [MetaCubeX/mihomo](https://github.com/MetaCubeX/mihomo) / [SagerNet/sing-box](https://github.com/SagerNet/sing-box) | 二进制格式编译器 | MRS / SRS，参与格式转换 |

## V2Fly 的文件标签与属性

当前固定提交 [`51adeaf86cb2`](https://github.com/v2fly/domain-list-community/tree/51adeaf86cb21c3a32963d9f4a42e2e3d29f7f9c/data) 解析出 1,561 个文件或关联标签、122 个 category-* 分类，以及 41,530 条原始记录。八类对应的上游分类会展开为平台细则与汇总；每个文件的生成、合并、汇总或范围外状态见[上游去向清单](../.ruleset/source-dispositions.json)。

| 标记 | 含义与本仓库用法 | 原始记录数 |
| :---: | :---: | :---: |
| `@ads` | 广告属性，生成 Ads | 845 |
| `@telemetry` | 遥测属性，生成 Telemetry；与 Ads 重复时保留在 Ads | 243 |
| `@cn` | 条目的大陆区域属性，配合业务边界分类 | 1235 |
| `@!cn` | 名为 !cn 的海外区域属性 | 406 |
| `@-!cn` | include 过滤时排除带 !cn 属性的记录 | — |

`category-*` 是可展开的分类清单；服务文件是平台规则；`@...` 是条目属性，三者用途不同。目标分类中的已命名服务会生成细则，分类文件直接列出的未命名域名仍进入汇总；无法映射的条目保留明确状态，不静默丢弃。Ads 只取实际带 @ads 的记录，不把整个广告行业总类当成广告拦截表。

## 国内补充与业务边界

[fastoo](https://www.nodeseek.com/space/6028) 维护的[域名清单](https://static-file-global.353355.xyz/rules/cn-additional-list.txt) 用于交叉验证补全 China-Native，当前成功快照含 44,611 个唯一域名。清单仅含域名；构建时与已有规则和国际业务例外对照，冲突条目暂缓并入，其余补齐 China-Native。平台细则沿用服务分类，冲突见[清单](../region-conflicts.json)。

例如 `z.ai` 的国际业务与 `zchat.z.ai` 的大陆业务分别处理。域名注册主体、备案、IP 所在地和实际业务区域分别记录，不能用其中一项替代全部判断。

## 变化发现与证据

[SukkaW/Surge](https://github.com/SukkaW/Surge) 同步时读取提交与变更文件记录；[dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) 用于加速覆盖差集。两者产生发现和复核信号，不自动覆盖既有业务边界。

上游提交、哈希和血缘保存在 [.ruleset/source-lock.json](../.ruleset/source-lock.json)。每个 V2Fly 文件的生成、汇总、合并、排除或范围外状态见[上游去向清单](../.ruleset/source-dispositions.json)。MetaCubeX 独有文件与域名差异保存在候选清单，供后续分类复核，不直接覆盖正式规则。官方声明、技术关联与受控实测按证据强度复核；社区分类本身不等于逐域名官方确权。

[MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) 的 GeoSite `.list` 会展开 include 后与 V2Fly 的细则和分类逐文件、逐条目对比；仅记录差异与遗漏候选，不自动采纳，也不重复计为独立归属证据。agh-rules-cn 的 `rules.txt` 只进入 Ads / Telemetry 差异报告，`user_rules.yaml` 的必需放行域名生成普通规则并从 Ads / Telemetry 排除；宽后缀冲突也会移除并记录。`business_allow.yaml` 仅作审计；AI provider 仓库的官方出口 IP 保存在 `ai-ip-candidates.json`，不混入域名 canonical。

[授权与署名](../NOTICE.md) · [PCDN 组件授权](../licenses/pcdn/NOTICE.md)
