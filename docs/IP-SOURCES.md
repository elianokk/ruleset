# IP 体系：来源、边界与构建方法

[返回首页](../README.md) · [特别鸣谢](SOURCES.md) · [更新与缓存](PIPELINE.md)

本文件记录当前实际运行的 IP 数据与规则生成流程。需要区分：国家归属数据库、ASN 数据库、通用中国 CIDR、平台专属 IP，以及还没有进入正式规则的 IP 候选。它们解决的问题不同，不能互相替代。

## 1. 五种数据分别做什么

| 数据 | 用途 | 能证明什么 | 不能证明什么 |
| :---: | :---: | :---: | :---: |
| `Country.mmdb` | 查询 IP 的国家或地区 | 对单个 IP 的地理归属估计 | 不能证明域名属于某平台，也不能证明中国大陆网络直连 |
| `ASN.mmdb` | 查询 IP 的自治系统编号与网络组织 | 该地址目前关联的 ASN/组织 | 不能证明整个 ASN 都由某个平台专用 |
| `GeoIP.dat` | 客户端读取国家/地区及扩展 IP 集合 | 文件包含的 GeoIP 分组 | 不能决定本仓库的业务分类 |
| 客户端中的 IP/CIDR 规则 | 对目标 IP/CIDR 匹配路由动作 | 对明确列出的网段执行规则匹配 | 不能代表某域名的全部动态地址 |
| `GeoSite.dat` | 按域名匹配本仓库分类 | 与本仓库规则集相同的域名集合 | 不包含 IP 地址归属证明 |

## 2. 正式数据来源

### `Country.mmdb` 与 `GeoIP.dat`

两者来自 [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip)，并与同次构建使用的 China CIDR 快照锁定到同一个 Git 提交：

- `Country.mmdb` 取自 `Country-without-asn.mmdb`。这是全球国家/地区查询数据，不是只含中国的数据库；文件名表示该构建不使用其 ASN 覆盖版。上游在基础数据之上有中国网段及私有地址处理。
- `GeoIP.dat` 取自同一提交的增强版 `geoip.dat`。保留上游集合及其授权、组件署名，不用本仓库的业务分类覆盖上游分类。
- 下载后分别校验上游 SHA-256；MMDB 检查结构、元数据和样本字段，DAT 检查 protobuf 结构、国家组及 CIDR 记录。

构建提交、文件哈希、上游哈希、大小和解析结果记录在 `Geo/manifest.json`。源站暂时不可用时，只允许复用**同一来源、同一提交且本地哈希正确**的已成功快照；不会用旧 DB-IP Country 或 V2Fly GeoIP 文件冒充新来源。

### `ASN.mmdb`

来自 [DB-IP Lite ASN](https://db-ip.com/db/download/ip-to-asn-lite) 官方月度下载。Actions 解压 gzip 后检查 MMDB 元数据、ASN 字段和样本，并记录版本、压缩包与成品 SHA-256。它只用于查询网络组织，不扩展为平台 IP 规则。

### China IPv4/IPv6 CIDR

China 规则的 IP 部分取自 Loyalsoldier/geoip 同一锁定提交的 `text/cn.txt`，不是从 `Country.mmdb` 反向抽取，也不是根据域名解析结果临时生成。当前快照为 **5,431 条 CIDR：4,139 条 IPv4、1,292 条 IPv6**；每次构建的实际数量以 `.ruleset/cache/loyalsoldier-cn-cidrs.json` 和构建清单为准。

解析器逐行用标准 IP 地址库严格解析，拒绝非法或非规范 CIDR，去重并按 IP 版本、网络地址和前缀长度排序；要求同时含 IPv4、IPv6，并设数量下限。与上次成功快照相比骤减超过 10% 时构建失败，保留旧快照供审计，避免空文件或上游故障把正式规则清空。离线构建只读已保存且有来源提交及 SHA-256 的缓存，不会临时访问网络。

### `GeoSite.dat`

由仓库当前构建中的 sing-box JSON 规则生成，不下载其他仓库的成品后改名。它同步本仓库的域名、后缀及格式支持的高级域名项；不把 IP/CIDR 当作 GeoSite 域名记录。`tools/verify.py` 会逐组解析二进制并与 sing-box JSON 的域名数据做集合级比对。

## 3. 哪些 IP 进入规则，哪些仍是候选

- **China 汇总**：把上述中国 IPv4/IPv6 CIDR 合并进 `China` 逻辑集合；域名部分仍由 China-Native 与 Foreign Direct 的既有业务规则组成。CIDR 不会被塞进 China-Native 的域名清单，也不会用国家数据库来替代域名归属判断。
- **APNs**：`.ruleset/apns.txt` 同时维护域名与官方/明确业务用途的 IP/CIDR。构建时先写域名，再写 IP；不同客户端分别按其格式限制生成。
- **已接入平台 IP**：Claude 官方文档的 inbound 地址进入 `Anthropic` 与 `AI Intl`；Telegram 官方 CIDR 进入 `Telegram` 与 `Social Intl`；Stripe 官方 `API` 地址进入 `Stripe` 与 `Payments Intl`。仅取客户端访问服务的目标地址，不把 webhook、MCP 出口或文档中解释性提到的网段混入。原始正文、来源链接、SHA-256 和时间保存在 `.ruleset/cache/platform-ips/`。
- **八类汇总**：平台规则中的 IP 按已有分类成员关系合并、去重。多分类平台会进入各个所属汇总；未获得可信 IP 的类别不生成空白 IP 文件，也不借用云服务商整段补数量。
- **AI provider 等上游 IP**：保存在 `.ruleset/ai-ip-candidates.json` 供追踪和复核，目前是候选，不自动进入 OpenAI、Anthropic 或其他正式平台规则。社区规则只提供发现线索；需要能追溯的官方用途、平台端点和有效性依据，才可转为正式项。
- **ASN**：仅作为查询字段，不因同一 ASN 出现一个已确认 IP，就把整个 ASN 网段扩展到某个平台规则。
- **一次 DNS 解析结果**：只是一时观测，不永久写入平台 IP 规则。IP 不做 ICMP ping 死活判定；ping 不通既不能证明 IP 已死，也不能证明域名不可用。没有可靠端口和授权时不做端口扫描。

IP 候选不会静默并入正式规则。当前候选清单保留来源、提交、类别、原始规则和状态，后续有可确认依据时再逐条升级；不能确认的仍留在审计数据里，不会被伪装成正式平台 IP。

## 4. 从源到客户端文件的构建顺序

1. 从 build manifest 读取 China CIDR 使用的上游提交，下载 `text/cn.txt` 及该提交下的数据库文件。
2. 检查上游校验和、CIDR 规范性、重复项、IPv4/IPv6 完整性和数量变化；失败即停止正式构建，不覆盖最后一次成功缓存。
3. 将国家 CIDR 放入 `China`，将平台目标地址放入对应细则，再按分类成员关系汇总到八类。域名与 IP 分别计数，汇总条数为两者相加。
4. 对有 IP 成员的客户端产物，域名规则排在 IP 规则之前。不会把 IP 条目排序到域名段中间。
5. 用 Mihomo 编译器生成 MRS、用 sing-box 编译器生成 SRS，再反向解码比对域名集合与 IP 覆盖范围；编译器合并相邻 CIDR 不算丢失，范围扩大或缩小均失败；文本/YAML 格式按客户端语法生成，并验证规则集合、计数及顺序。
6. 最后生成 README、完整索引、文件计数、缓存和 Geo manifest；任一关键校验失败，Actions 不发布本轮产物。

### 文件形态

| 客户端格式 | 有域名和 IP 时的产物 | 顺序与说明 |
| :---: | :---: | :---: |
| Mihomo / Stash `.mrs` | `名称.mrs`（域名）和 `名称-IP.mrs`（IP）两个订阅文件 | MRS 对域名与 IP 使用不同类型，不能把两类合成一个 MRS 文件；文档同一行分别给出 `DOMAIN \| IP-CIDR` 链接 |
| Surge / Shadowrocket `.list` | 一个 `.list` 文件 | 域名行在前，IP-CIDR/IP-CIDR6 在后 |
| Loon `.lsr` | 一个 `.lsr` 文件 | 域名行在前，IP-CIDR/IP-CIDR6 在后 |
| Quantumult X `.list` | 一个 `.list` 文件 | 逻辑集合合并；含 direct/proxy 动作，APNs 与 China 按既定策略分别生成 |
| Egern `.yaml` | 一个 `.yaml` 文件 | `domain_set`、`domain_suffix_set` 在前，`ip_cidr_set` 在后 |
| sing-box `.json` + `.srs` | 一份 JSON 源和一份 SRS 二进制 | 两份都是 sing-box 的既定发布产物，均包含域名与 IP；SRS 由 JSON 编译并做往返核验 |

除 MRS 的类型拆分和 sing-box 本身要求的 JSON/SRS 双产物外，不会为同一客户端额外造一种备用格式。APNs 同样遵循这条规则：`.list`/`.lsr`/`.yaml`/sing-box 文件各自合并域名与 IP；Mihomo/Stash 使用 `APNs.mrs` 与 `APNs-IP.mrs`。MRS 不支持 APNs 输入中的 `DOMAIN-KEYWORD`，这条差异写入 `.ruleset/apns-report.json`，不会静默声称已表达，也不额外生成 YAML 伴随文件。

## 5. `no-resolve` 的边界

`no-resolve` 是客户端在路由时如何处理尚未解析域名的选项，不是 IP/CIDR 地址自身的属性。Quantumult X 的订阅行带动作，因此能在其规则行中明确保留 `no-resolve`。Mihomo MRS、sing-box SRS 等二进制规则集只保存匹配成员；相应选项需要在客户端引用规则集的路由规则上设置。其他纯规则集格式同样不能假装所有客户端都支持同一种行内写法。

当前 China IP 集合不带 `no-resolve`，与“地理 IP 直接匹配”的既定口径一致。平台固定 IP 的来源记录保留原始参数；输出只在该客户端格式能正确表达时保留行内选项，不能表达时由客户端引用层处理。IP 匹配不等于网络可达性测试，也不代表该地址一定在中国大陆可直连。

## 6. 校验与失败保护

每次非图标构建按以下门槛运行：

- 单元测试覆盖上游变化、规则分类、生命周期和解析边界；
- IP 输入严格解析、去重、校验 IPv4/IPv6 并检查数量骤减；
- 域名与 IP 的集合、条数、文件数量、域名先于 IP 的顺序逐客户端核对；
- MRS/SRS 编译后反向解码，确认成员未丢失；
- APNs 专门核对合并/拆分产物、源规则计数及 MRS 无法表达项；
- Geo 数据检查 SHA-256、MMDB/DAT/GeoSite 结构及可复验样本；
- `tools/verify.py` 任一项失败时，Actions 在提交步骤之前终止。

这些检查能发现格式损坏、意外清空、输入输出不一致和上游异常；不能证明任何数据库对每个 IP 都绝对正确，也不能证明 GitHub Actions 的连接结果等同于中国大陆网络实测。
