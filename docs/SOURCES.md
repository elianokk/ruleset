# 特别鸣谢

[返回首页](../README.md) · [全部标签索引](UPSTREAM-TAGS.md) · [IP 体系方法](IP-SOURCES.md)

| 来源 | 当前用途 | 标签或内容 |
| :---: | :---: | :---: |
| [V2Fly domain-list-community](https://github.com/v2fly/domain-list-community) | 社区分类、变化发现、品牌细则及拦截标签 | `category-*`、服务文件、`@cn`、`@!cn`、`@ads`、`@telemetry` |
| [Loyalsoldier/v2ray-rules-dat](https://github.com/Loyalsoldier/v2ray-rules-dat) | GeoSite 原生属性、GFW 与 GEOLOCATION-!CN | 国内、广告、国际 AI 与品牌差异只供复核，见[差异报告](../Geo/DIFFERENCES.md) |
| [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) | GeoSite 分类与平台细则交叉验证、新类别和平台候选发现 | 与 V2Fly 存在聚合血缘；差异先进入候选，不重复作为独立归属证据 |
| [fastoo](https://www.nodeseek.com/space/6028) | 交叉验证补全 | 纯域名，无品牌或属性标签 |
| [SukkaW/Surge](https://github.com/SukkaW/Surge) | 提交与变更文件的发现、冲突信号 | 读取提交与变更文件记录 |
| [Peter Lowe](https://pgl.yoyo.org/adservers/) | Ads 与隐私追踪补充 | 完整 hosts 清单按主机匹配，`onlytrackers=1` 子集补入 Trackers 和 Privacy。去重、放行与暂缓新增的记录见 `.ruleset/blocking-tags.json` |
| [PT-depiler](https://github.com/pt-plugins/PT-depiler) | PrivateTracker | 仅使用有效标记的私有站点及 Tracker 地址，排除公开站点和旧址 |
| [DMaiGit/agh-rules-cn](https://github.com/DMaiGit/agh-rules-cn) | Ads / Telemetry 变化发现与业务放行审计 | `rules.txt` 按用途筛选，`watchlist.txt` 仅观察。`user_rules.yaml` 同时生成可选 Business Allow 和 Ads 中的对应后缀；`business_allow.yaml` 保留作审计，不继承其策略名 |
| [zfdang/clash-ruleset-ai-providers](https://github.com/zfdang/clash-ruleset-ai-providers) | AI 平台域名差异与 IP 候选发现 | OpenAI、Anthropic、Antigravity；明确的厂商专属域名可增量纳入，IP 单独留在候选审计 |
| [dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) | 独立 DNS 策略 | 通用、Apple、Google 加速及异常应答过滤 |
| [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) | Country.mmdb、GeoIP.dat、China CIDR | 同一锁定提交；Country-without-asn、增强 GeoIP.dat、text/cn.txt |
| [DB-IP Lite ASN](https://db-ip.com/db/download/ip-to-asn-lite) | ASN.mmdb | 官方月度 ASN Lite 文件，保留原文件与校验摘要 |
| [MetaCubeX/mihomo](https://github.com/MetaCubeX/mihomo) / [SagerNet/sing-box](https://github.com/SagerNet/sing-box) | 二进制格式编译器 | MRS / SRS，参与格式转换 |

## V2Fly 的文件标签与属性

当前固定提交 [`51adeaf86cb2`](https://github.com/v2fly/domain-list-community/tree/51adeaf86cb21c3a32963d9f4a42e2e3d29f7f9c/data) 解析出 1,561 个文件或关联标签、122 个 category-* 分类，以及 41,530 条原始记录。已接入的上游分类会展开为平台细则与汇总；每个文件的生成、合并、汇总或范围外状态见[上游去向清单](../.ruleset/source-dispositions.json)。

| 标记 | 含义与本仓库用法 | 原始记录数 |
| :---: | :---: | :---: |
| `@ads` | 广告属性，生成 Ads | 845 |
| `@telemetry` | 遥测属性，独立生成 Telemetry，同时纳入 Privacy | 243 |
| `@cn` | 条目的大陆区域属性，配合业务边界分类 | 1235 |
| `@!cn` | 名为 !cn 的海外区域属性 | 406 |
| `@-!cn` | include 过滤时排除带 !cn 属性的记录 | — |

`category-*` 是可展开的分类清单；服务文件是平台规则；`@...` 是条目属性，三者用途不同。目标分类中的已命名服务会生成细则，分类文件直接列出的未命名域名仍进入汇总；无法映射的条目保留明确状态，不静默丢弃。Ads 采用 @ads、筛选后的 category-ads 和增补规则。category-ads-all 内的公司主站不按行业整表拦截。

## 国内补充与业务边界

[fastoo](https://www.nodeseek.com/space/6028) 维护的[域名清单](https://static-file-global.353355.xyz/rules/cn-additional-list.txt) 用于交叉验证补全 China-Native，当前成功快照含 44,611 个唯一域名。清单仅含域名；构建时与已有规则和国际业务例外对照，冲突条目暂缓并入，其余补齐 China-Native。平台细则沿用服务分类，冲突见[清单](../region-conflicts.json)。

例如 `z.ai` 的国际业务与 `zchat.z.ai` 的大陆业务分别处理。域名注册主体、备案、IP 所在地和实际业务区域分别记录，不能用其中一项替代全部判断。

## 变化发现与证据

[SukkaW/Surge](https://github.com/SukkaW/Surge) 同步时读取提交与变更文件记录；[dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) 独立生成解析策略，保留覆盖差集。

上游提交、哈希和血缘保存在 [.ruleset/source-lock.json](../.ruleset/source-lock.json)。每个 V2Fly 文件的生成、汇总、合并、排除或范围外状态见[上游去向清单](../.ruleset/source-dispositions.json)。MetaCubeX 独有文件与域名差异保存在候选清单，供后续分类复核，不直接覆盖正式规则。官方声明、技术关联与受控实测按证据强度复核；社区分类本身不等于逐域名官方确权。

[MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) 的 GeoSite `.list` 会展开 include 后与 V2Fly 的细则和分类逐文件、逐条目对比；仅记录差异与遗漏候选，不自动采纳，也不重复计为独立归属证据。agh-rules-cn 的 `rules.txt` 按主机用途筛选，`user_rules.yaml` 中的域名及子域同时进入 Ads 和 Business Allow，其他拦截集合继续排除这些域名。更宽的父域冲突会移除并记录。`business_allow.yaml` 仅作审计；AI provider 仓库的官方出口 IP 保存在 `ai-ip-candidates.json`，不混入域名 canonical。

[授权与署名](../NOTICE.md) · [PCDN 组件授权](../licenses/pcdn/NOTICE.md)
