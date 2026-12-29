# IP 数据来源与分流规则

[返回首页](../README.md) · [规则来源](SOURCES.md) · [最近发布](../publication.json)

要查看某个品牌或产品收录了哪些网段，请查阅 [IP 覆盖表](IP-COVERAGE.md)。下文说明这些地址来自哪里，以及哪些地址可以写入订阅。

## 1. 五种数据分别做什么

| 数据 | 用途 | 使用限制 |
| --- | --- | --- |
| `Country.mmdb` | 估计 IP 所在的国家或地区 | 不能据此判断域名属于哪个平台，或能否从大陆直连 |
| `ASN.mmdb` | 查询 IP 对应的自治系统编号和网络组织 | 同一自治系统可能服务多个平台 |
| `GeoIP.dat` | 按国家、地区和上游 IP 分组匹配地址 | 业务分类由本仓库另行维护 |
| 客户端 IP/CIDR 规则 | 为已列出的目标地址或网段选择线路 | 动态地址可能超出清单范围 |
| `GeoSite.dat` | 按域名、属性和兼容分组匹配服务 | 只匹配域名，不包含 IP 网段 |

## 2. 数据来源和校验方法

### `Country.mmdb` 与 `GeoIP.dat`

这两份文件与中国大陆网段清单取自 [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) 的同一提交。

- `Country.mmdb` 使用 `Country-without-asn.mmdb`，覆盖全球，保留上游对中国网段和私有地址的处理。构建时检查文件结构、元数据和样本字段。
- `GeoIP.dat` 使用增强版 `geoip.dat`，保留上游分组、许可和组件署名。构建时检查 protobuf 结构、国家分组和 CIDR 记录。

下载后逐个核对上游提供的 SHA-256。[Geo 构建记录](../Geo/manifest.json) 列出来源提交、上游和本地文件的校验值、大小及解析结果。源站暂时不可用时，只复用来源和提交相同、校验值正确的快照。

### `ASN.mmdb`

`ASN.mmdb` 来自 [DB-IP Lite ASN](https://db-ip.com/db/download/ip-to-asn-lite) 的月度文件。解压后检查 MMDB 元数据、ASN 字段和样本，记录版本号以及压缩包和成品的 SHA-256。平台规则只收录有独立依据的地址，不按整个 ASN 扩展。

### 中国大陆 IPv4 和 IPv6 网段

`China-Native` 和 `China` 都包含 `text/cn.txt` 中的全国网段。构建时核对网段条数、来源提交和 SHA-256。

构建工具逐行检查 CIDR 格式，去重后按 IP 版本、网络地址和前缀长度排序。清单必须同时包含 IPv4 和 IPv6，条数须达到最低要求。若网段数比上次成功快照减少超过 10%，工具会拒绝新快照并重试。重试仍失败时，只能沿用 14 天内且通过校验的缓存。离线构建只读取带有来源提交和 SHA-256 的缓存。

### `GeoSite.dat`

主分类来自本仓库的 sing-box JSON，包括域名、后缀和格式支持的高级域名规则。构建时另从上游引入 `GFW` 和 `GEOLOCATION-!CN` 两个独立分组，保留有来源依据的原生属性。发布前逐组核对域名集合、属性和兼容分组。用法见 [Geo 数据说明](../Geo/README.md)。

## 3. 哪些 IP 会进入订阅

单个 IPv4 地址用 `/32`，单个 IPv6 地址用 `/128`。没有可靠目标地址的服务保留域名匹配。

| 来源 | 采用的范围 | 汇总去向 |
| --- | --- | --- |
| [Apple 企业网络](https://support.apple.com/en-us/101555) | Apple 品牌地址，包括 `17.0.0.0/8` 和三段 IPv6，范围扩大须复核 | Apple、Apple News |
| [APNs](https://support.apple.com/en-us/102266) | 与仓库推送清单逐条核对 | APNs、Apple |
| [Apple Pay](https://developer.apple.com/documentation/applepayontheweb/setting-up-your-server) | 网站服务器访问的生产支付网关，不含测试与商户验证出口 | Apple Pay 和 Apple 收录全球及中国区网关。Payments Intl 只收录全球网关，中国区网关另归 Apple CN 和 Foreign Direct |
| [Google 默认服务地址](https://support.google.com/a/answer/10026322?hl=en) | 同一版本的 [Google 地址](https://www.gstatic.com/ipranges/goog.json) 扣除 [Cloud 租户地址](https://www.gstatic.com/ipranges/cloud.json) | Google、Google News |
| [Google Meet](https://support.google.com/a/answer/1279090?hl=en) | Workspace 和个人用户的媒体服务 | Google Meet、Google、Communication |
| [AWS](https://ip-ranges.amazonaws.com/ip-ranges.json) | 只用 `CHIME_MEETINGS` 服务，排除 EC2 等租户地址 | AWS、Amazon |
| [GitHub](https://api.github.com/meta) | web、api、git、packages，剔除和 Pages 及共享入口重叠的范围 | GitHub、Microsoft、Developer |
| [Microsoft 365](https://learn.microsoft.com/en-us/microsoft-365/enterprise/urls-and-ip-address-ranges) | 全球版端点 1、2、11、12、31、46、56、64，Teams 仅取 11 和 12 | Microsoft、Microsoft Teams、Communication（仅 Teams） |
| [Cisco Webex](https://help.webex.com/en-us/article/WBX000028782/Network-Requirements-for-Webex-Services) | Webex 媒体服务表，含 Teams 互通的专用范围 | Webex、Cisco、Communication |
| [Atlassian](https://ip-ranges.atlassian.com/) | 商业服务入口，排除仅出口的地址 | Atlassian |
| Zoom Meetings [IPv4](https://assets.zoom.us/docs/ipranges/ZoomMeetings.txt) · [IPv6](https://assets.zoom.us/docs/ipranges/ZoomMeetings-IPv6.txt) | 客户端访问会议服务的目标 | Zoom、Communication |
| [Anthropic](https://platform.claude.com/docs/en/api/ip-addresses) | inbound 列表，排除工具出口和退役地址 | Anthropic、AI Intl |
| [Kakao API](https://developers.kakao.com/docs/en/reference/firewall) | 只收录访问官方接口的 IPv4 地址。排除服务器回调来源网段 | Kakao 收录全部目标地址。KakaoTalk 和 Social Intl 只收录聊天通用链接的地址 |
| [Telegram](https://core.telegram.org/resources/cidr.txt) | 官方双栈列表 | Telegram、Social Intl、Communication |
| [Stripe](https://stripe.com/files/ips/ips_api.json) | API 目标，不含 Webhook | Stripe、Payments Intl、Finance |
| 公共 DNS | 国内解析器及 Google、Cloudflare、Quad9、Yandex 的固定地址 | 国内地址归 DNS CN，国际地址归 DNS Intl。除 Yandex 的 9 个备用地址外，国际地址也归 DoH 和 DoT。Google 和 Cloudflare 各自收录自家地址 |

### 地址如何归类

- **直连**　China-Native 收录大陆本土业务域名、全国 IPv4 和 IPv6 网段及本土服务地址。Foreign Direct 收录外企中国区业务域名和已确认的服务地址。China 是两者的并集。
- **品牌与用途**　品牌汇总已登记的产品和地区地址。业务分类只收录对应服务的地址。例如，Communication 包含 Google Meet 的地址，Google 的其他品牌网段不会随之加入。
- **放行与拦截**　共享地址不整段放行或拒绝。`DNS Hijacking` 中的异常应答地址仅供解析器过滤。

### 如何复核候选地址

上游 IP 候选清单 保留来源、提交、类别、原始规则和状态。社区清单提供线索。确认官方用途、服务端点和有效性后，才能将候选地址写入 OpenAI、Anthropic 等平台的规则。

单次 DNS 解析结果只代表当时的观测。`ping` 失败不足以判断 IP 或域名已失效。没有可靠的端口信息和授权时，不做端口扫描。

### 来源暂时不可用时怎么办

平台地址快照 保存整理后的地址、来源 URL、时间以及原文和快照各自的 SHA-256。若拉取失败，或某项服务的 IPv4 或 IPv6 条数减少超过 20%，最多沿用 14 天内校验通过的快照。缓存缺损或过期时停止发布。

## 4. 从来源到客户端文件

1. 按构建清单锁定的提交获取 `text/cn.txt` 和对应的数据库文件。
2. 核对校验值、CIDR 格式、重复项、IPv4 和 IPv6 的完整性及数量变化。校验失败时保留上次成功的缓存。
3. 将全国网段写入 `China-Native`，再与 `Foreign Direct` 合并生成 `China`。平台地址先归入产品细则，再按品牌、用途和地区汇总。域名和 IP 分别计数，合计为规则条数。
4. 在合并两类规则的文件中，域名排在 IP 前面。按客户端格式生成文本、YAML 和 JSON，用 Mihomo 编译 MRS，用 sing-box 编译 SRS。
5. 生成说明文档、文件统计和 Geo 构建记录。发布前核对规则内容及文件完整性。

### 文件形态

| 客户端格式 | 有域名和 IP 时的产物 | 顺序与说明 |
| :---: | :---: | :---: |
| Mihomo / Stash `.mrs` | `名称.mrs`（域名）和 `名称-IP.mrs`（IP）两个订阅文件 | MRS 分开存储域名和网段，客户端页面在同一行提供 `DOMAIN \| IP-CIDR` 链接 |
| Surge / Shadowrocket `.list` | 一个 `.list` 文件 | 域名行在前，IP-CIDR/IP-CIDR6 在后 |
| Loon `.lsr` | 一个 `.lsr` 文件 | 域名行在前，IP-CIDR/IP-CIDR6 在后 |
| Quantumult X `.list` | 一个 `.list` 文件 | 域名与 IP 合并，按规则写入 `direct` 或 `proxy` |
| Egern `.yaml` | 一个 `.yaml` 文件 | `domain_set`、`domain_suffix_set` 在前，`ip_cidr_set` 在后 |
| sing-box `.json` + `.srs` | 一份 JSON 源和一份 SRS 二进制 | 两份都包含域名和 IP。SRS 由 JSON 编译，订阅时二选一 |

例如，APNs 收录精确域名、推送专属后缀和网段。Mihomo 和 Stash 分别提供 `APNs.mrs` 与 `APNs-IP.mrs`，其余客户端在同一份规则中匹配域名和 IP。

## 5. 什么时候设置 `no-resolve`

`no-resolve` 控制客户端匹配 IP 规则时是否为尚未解析的域名发起查询。`China-Native` 和 `China` 的 IP 规则都不带这个选项。匹配到 IP 只表示该地址属于清单，能否直连还取决于实际网络。

平台地址的来源记录保留原始参数。Quantumult X 可以把 `no-resolve` 写在带有策略的规则行中。Mihomo MRS 和 sing-box SRS 只保存匹配条件，需要在客户端引用规则集时设置相应选项。

## 6. 发布前检查

- 逐客户端核对域名、IP、条数、文件数量及规则顺序。单独检查 APNs 的合并和拆分结果、原始条数，以及 MRS 无法表达的条目。
- 核对 Geo 文件的 SHA-256、MMDB 和 DAT 结构、GeoSite 分组及样本。
- 每次完整构建都会运行单元测试，并将新编译的 MRS 和 SRS 解码后与原规则比对。相邻网段可以合并，覆盖范围扩大或缩小都会导致检查失败。

手动和定时构建都要通过上述检查才能发布。

这些检查能发现文件损坏、意外清空和输入输出不一致。判断大陆网络能否直连，仍需在当地网络实测。

## 新闻订阅的共享地址

Apple News 使用苹果企业网络清单，Google News 使用 Google 默认服务地址并排除 Google Cloud 租户网段。两份清单每天与品牌规则使用同一批快照。厂商没有把这些地址限定给新闻服务，登录、支付、推送、会议、DNS 等流量也可能命中。请将需要单独选路的服务放在新闻订阅之前。

Mihomo 和 Stash 分别提供域名和 IP 文件。其余客户端的新闻订阅同时包含域名与 IP。News-Intl 和 GeoSite 不包含这两份共享网段。
