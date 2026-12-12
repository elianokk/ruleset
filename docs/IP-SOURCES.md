# IP 体系：来源、边界与构建方法

[返回首页](../README.md) · [致谢](SOURCES.md) · [更新与缓存](PIPELINE.md)

本文记录本仓库已确定的 IP 来源口径、规则边界和接入步骤，并标出当前代码与目标之间的差距。它把 **IP 数据库**、**中国大陆 IP 集合**、**平台专属 IP** 和 **候选 IP** 分开处理，避免把“IP 在某国”“IP 属于某 ASN”“某域名解析到了某 IP”误当成同一件事。

## 1. 四类数据不是一回事

| 数据 | 解决的问题 | 能证明什么 | 不能证明什么 |
| :---: | :---: | :---: | :---: |
| `Country.mmdb` | IP 到国家/地区查询 | 某个 IP 的地理归属估计 | 不能证明业务属于该地区，也不能证明直连 |
| `ASN.mmdb` | IP 到 ASN/组织查询 | 某个 IP 当前对应的网络组织 | 不能证明整个 ASN 都属于某个平台 |
| `GeoIP.dat` | 客户端可读取的 GeoIP 集合 | 国家及本仓库需要保留的 GeoIP 分组 | 不能替代平台域名归属 |
| 客户端 IP 规则 | 在路由中匹配固定 CIDR/IP | 对明确的 IP/CIDR 执行路由动作 | 不能用一次解析结果覆盖所有动态地址 |
| `GeoSite.dat` | 域名到本仓库分组查询 | 本仓库已确认的域名规则集合 | 不包含平台 IP 证明 |

## 2. 已确定的数据库来源口径（目标）

### 2.1 `Geo/Country.mmdb`

目标采用 [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) 发布的全球 `Country-without-asn.mmdb`，仓库内统一命名为 `Country.mmdb`。

`Country-without-asn.mmdb` 不是“中国专用库”。它的基础是全球 GeoLite2 Country 数据，包含全球 IPv4/IPv6 的国家/地区记录；名称中的 `without-asn` 只表示不把 ASN/网络组织字段作为该文件的目标内容。Loyalsoldier 对中国相关网段做了自己的覆盖处理，但这不会把其他国家从数据库中删除。

因此它用于 **全球 IP 国家/地区查询**，不用于直接生成 `China` 规则，也不用于证明“这个域名在中国大陆可以直连”。

### 2.2 `Geo/GeoIP.dat`

目标采用 [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) 的增强版 `geoip.dat`。它的增强点是保留了国家集合，并额外维护若干有明确来源的专用集合；它仍然是客户端 GeoIP 数据，不是本仓库业务分类的裁决器。

本仓库不把 `Country-Masaiki.mmdb`、`GeoLite2-ASN-P3TERX.mmdb` 或其他镜像库混入主发布链路。它们可以作为外部对照，但不能在每次构建时无锁定地合并进正式资源。

### 2.3 `Geo/ASN.mmdb`

目标采用 DB-IP ASN Lite 官方下载源，保留其版本、下载地址、压缩包哈希、解压后哈希、大小和结构检查结果。它只回答“IP 当前属于哪个 ASN/网络组织”，不负责给平台分类。

### 2.4 `Geo/GeoSite.dat`

不直接下载并重新命名某个上游 GeoSite.dat，而是使用本仓库已经确认的 canonical 域名事实重新编译。这样八个客户端的域名规则与 GeoSite 分组来自同一份事实源，不会出现客户端文件已经更新、GeoSite 仍停留在旧快照的情况。

当前编译流程为：

1. 读取 `.ruleset/build-manifest.json`；
2. 读取对应的 sing-box JSON 域名规则；
3. 按 exact、suffix、keyword、regex 写入 GeoSite protobuf 结构；
4. 用 `tools/verify.py` 检查分组数、分组名称、每类域名集合是否与 sing-box JSON 完全一致。

GeoSite 的“清洗版”比原版或增强版更适合本仓库发布，因为它只包含已经经过本仓库分类流程的内容；原版/增强版的差异仍然可以作为发现候选，但不能自动改变正式归属。
### 当前实现状态（2026-12-12）

上面是已确定的目标来源，不代表所有来源切换已经落地。当前 `tools/geo.py` 实际仍从 DB-IP Lite 生成 `Country.mmdb` 与 `ASN.mmdb`，并下载 V2Fly 官方 `GeoIP.dat`；`Country-without-asn.mmdb` 和 Loyalsoldier 增强版 `geoip.dat` 尚未接入当前构建。China CIDR 集合和通用平台 IP 订阅也尚未形成完整的客户端产物；当前已有 APNs-IP 等明确条目。

本轮验证证明的是现有 Geo 构建和校验流程可通过，不应被解读为上述目标来源已经切换。真正切换时必须同步修改 `tools/geo.py`、来源锁定与 SHA-256 校验、许可归属说明及测试，再通过完整构建后才可标记完成。

## 3. 中国大陆 IP 规则的来源与边界

目标中的中国大陆 IP 规则与 `Country.mmdb` 是两条独立链路：

- `Country.mmdb` 是查询数据库；
- China IP 规则是路由用的固定 CIDR 集合。

目标中的 China IP 集合采用与构建锁定版本一致的 [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) `cn` 集合。该集合的底层血缘来自 [gaoyifan/china-operator-ip](https://github.com/gaoyifan/china-operator-ip) 的中国 IPv4/IPv6 列表；构建时只使用锁定提交或已记录哈希的快照，不把“每次运行时拉到的最新文件”直接混入产物。

`cn-without-bgp` 是另一个更窄的对照集合，底层对应中国 RIR 注册网段。它只用于审计差异，不默认并入正式 China 规则，因为它可能漏掉通过 BGP 宣告但不落在该窄口径中的中国网段。

### China IP 的使用原则

- `China` IP 大类按路由语义使用，不添加 `no-resolve`；
- 平台细则中的固定 IP/CIDR 默认添加 `no-resolve`，避免客户端为 IP 规则反向发起域名解析；
- `no-resolve` 只影响客户端匹配时的 DNS 行为，不代表 IP 可达，也不代表 IP 属于某个国家；
- IP 规则按 IPv4、IPv6、CIDR 类型分别统计；
- 不把 ASN 自动展开成整段平台规则；
- 不把“域名当前解析到的 IP”永久写入平台 IP 规则，除非来源、用途、端点和复核周期都明确。

## 4. 平台专属 IP 的准入顺序

平台 IP 的误收录比漏收录更危险。一个云厂商或 CDN ASN 可能承载很多互不相关的平台，因此采用以下顺序：

1. **官方明示清单**：平台官方文档、官方 JSON/IP 列表、官方网络要求页面；
2. **官方出口或服务端点**：明确写出用途、协议和端口，并能对应到平台业务；
3. **稳定技术证据**：域名、证书 SAN、权威 DNS/CNAME、RDAP/WHOIS、ASN 之间能形成可复验关联；
4. **社区集合**：只作为候选发现，不直接写入正式 IP 规则；
5. **一次解析结果、一次 ping 或一次 HTTP 成功**：只能作为观测，不是平台归属证据。

当前 [AI provider 集合](https://github.com/zfdang/clash-ruleset-ai-providers) 中的 IP 已保存到 `.ruleset/ai-ip-candidates.json`，状态是 `candidate-only`，不混入域名 canonical，也不生成正式平台 IP 订阅。原因是它包含官方出口 IP 线索，但仍需要按平台、端点用途和生命周期逐条审计。

## 5. IP 生命周期与“ping”规则

IP 不使用域名那套“连续 10 天失败 + 第 3/6/9 天观察”的死链判定作为唯一依据。

原因是：

- CDN、云服务和 Anycast 地址会动态迁移；
- ICMP 可能被防火墙禁用；
- 一个 IP 不响应 ping，不等于 TCP/HTTPS 服务不存在；
- GitHub Actions 运行器也不能证明中国大陆网络中的直连结果。

如果记录带有明确端口，则可以做 TCP/TLS 观测；没有端口时不主动扫描。观测结果只写入审计状态：`reachable`、`refused`、`timeout`、`dns-unrelated` 或 `not-probed`，不能单独改变平台归属。

正式移除 IP 需要同时满足：来源撤回或失效、技术关联失效、连续多批次观测不再成立，并且有可追溯的退休记录。没有证据的 IP 不会被静默删除，而是保留为候选或待复核。

## 6. IP 规则在客户端产物中的位置

本仓库的统一逻辑顺序是：

1. 域名规则；
2. IP-CIDR/IP-CIDR6 规则；
3. 平台专属 IP 规则；
4. 本机配置中的最终兜底。

对支持同一规则集同时承载域名和 IP 的格式，域名写在前、IP 写在后。Mihomo 的 `.mrs` 与 sing-box 的 `.srs` 由对应官方编译器生成；其余客户端按各自文本格式输出。Quantumult X 只有在规则含有动作示例的专用订阅中才保留策略动作；普通规则文件仍不替用户生成策略组。

目前仓库已实现并验证的是域名规则、拦截集合、APNs 规则以及 Geo 数据资源；通用平台 IP 规则和 China IP 客户端订阅仍按本文件的准入口径逐步接入。在未完成来源锁定、解析、计数、编译往返和产物验证前，不会伪造或发布 IP 规则文件。

## 7. 每次构建的 IP 校验清单

GitHub Actions 接入 IP 规则后，必须按以下顺序执行：

1. 下载锁定版本的来源并校验 HTTPS 响应、文件大小和 SHA-256；
2. 解析 IPv4、IPv6、CIDR，拒绝非法地址、反向范围和重复项；
3. 对来源做数量变化阈值检查，异常骤减时保留上一份成功快照并失败；
4. 检查 China 集合与 `cn-without-bgp` 差集，生成审计报告；
5. 检查正式平台 IP 是否都有来源、平台、用途、证据等级和复核时间；
6. 检查平台 IP 不得因为共享 ASN 被无证据扩张；
7. 检查规则中的 IP 选项：平台细则必须是 `no-resolve`，China IP 不带 `no-resolve`；
8. 编译 `.mrs` / `.srs` 并反向解码，确认域名和 IP 集合没有丢失；
9. 检查各客户端文件的域名条数、IPv4 条数、IPv6 条数和总数；
10. 最后才更新 Geo manifest、README、缓存和构建清单。

任何一步失败都不发布新的正式 IP 产物，保留上一份成功版本，并在报告中写明失败原因。