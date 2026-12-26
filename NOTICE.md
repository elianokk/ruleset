# 来源、授权与证据范围

除另有说明外，本仓库原创代码、原创文档及原创整理内容采用 [GNU General Public License v3.0（GPL-3.0）](LICENSE)，SPDX 标识为 `GPL-3.0-only`。第三方数据、生成产物中的第三方内容、Geo 数据及图标遵循其各自授权，许可原文与必要署名按下表保留。

| 组件 | 来源与授权 | 当前用途 |
| :---: | :---: | :---: |
| 社区域名数据 | [V2Fly domain-list-community](https://github.com/v2fly/domain-list-community)，[MIT 原文](licenses/v2fly-domain-list-community-MIT.txt) | 跟踪分类变化，提取 Ads 和 Telemetry 属性。提交和行号保存在 `.ruleset/` |
| [fastoo](https://www.nodeseek.com/space/6028) | [cn-additional-list.txt](https://static-file-global.353355.xyz/rules/cn-additional-list.txt) | 用于核对和补充域名。保留下载地址、成功快照和 SHA-256。来源未附单独许可证，本仓库不替作者授予额外权利。 |
| 广告与追踪主机 | [Peter Lowe](https://pgl.yoyo.org/adservers/) · [追踪子集说明](https://pgl.yoyo.org/adservers/formats.php#onlytrackers) | 作者允许合并清单并在网上发布。保留来源和署名，按 hosts 精确匹配，全表补充 Ads，仅追踪子集补充 Trackers 与 Privacy。 |
| 私有站点域名 | [pt-plugins/PT-depiler](https://github.com/pt-plugins/PT-depiler) · [MIT 原文](licenses/pt-depiler-MIT.txt) | 仅提取标记为 private 且未标记失效的站点及 Tracker 地址，不含旧址。 |
| 业务放行与追踪信号 | [DMaiGit/agh-rules-cn](https://github.com/DMaiGit/agh-rules-cn) | `user_rules.yaml` 提供 Business Allow 的放行后缀，Ads 排除这些域名及其子域。`rules.txt` 仅采纳符合用途筛选的主机。保留上游权利。 |
| 变更信号 | [SukkaW/Surge](https://github.com/SukkaW/Surge) | 分类同步读取提交和变更文件记录 |
| 国内 DNS 加速覆盖 | [dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) | 生成独立 DNS 加速与异常应答配置，见 [Felix Yan 授权原文](licenses/dnsmasq-china-list.txt) |
| Country.mmdb / GeoIP.dat | [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip)，上游数据与组件许可按其仓库说明执行 | 使用 Country-without-asn.mmdb 和增强版 geoip.dat。提交和校验值见 [Geo 构建记录](Geo/manifest.json) |
| ASN.mmdb | [DB-IP Lite ASN](https://db-ip.com/db/download/ip-to-asn-lite)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 官方月度 ASN Lite 文件。IP Geolocation and ASN data by DB-IP |
| China IPv4/IPv6 CIDR | [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) 的锁定提交 `text/cn.txt` | 全国网段的来源提交与文件 SHA-256 见[快照记录](.ruleset/cache/loyalsoldier-cn-cidrs.json)。China-Native 和 China 订阅另补入[审核通过的大陆网段](.ruleset/registry/china-cidr-additions.json)中尚未覆盖的部分。Country.mmdb 和 GeoIP.dat 保留上游原件。 |
| 服务目标 IP 与产品入口 | [厂商来源与范围](docs/IP-SOURCES.md) · [产品依据](.ruleset/registry/business-catalog.json) | 仅整理服务目标地址及归属依据，第三方资料权利归各自权利人。 |
| GeoSite | [GeoSite 使用说明](Geo/README.md) | 主分类与八款客户端共用域名规则，另附兼容分组和原生属性。各组件沿用原授权。 |
| GeoSite 补充与差异审计 | [Loyalsoldier/v2ray-rules-dat](https://github.com/Loyalsoldier/v2ray-rules-dat) · [GPL v3 许可原文](https://github.com/Loyalsoldier/v2ray-rules-dat/blob/master/LICENSE) · [GFWList](https://github.com/gfwlist/gfwlist) · [domain-list-custom](https://github.com/Loyalsoldier/domain-list-custom) | 缓存[上游原件及校验信息](.ruleset/cache/loyalsoldier-geosite/lock.json)。本仓库独立编译，取 GFW、GEOLOCATION-!CN 和匹配的原生属性，其余差异仅供复核。各组件沿用上游授权。 |
| PCDN | [组件授权与必要署名](licenses/pcdn/NOTICE.md) | 组件许可证与必要署名单独保留。支持注释的文本订阅另列作者、仓库、更新日期和规则条数 |
| 图标 | [图标索引](icons/icons.json) | 各图标的权利归各自权利人。用途说明见下文。 |

图标仅供分享与学习交流，切勿用于商业用途。

来源版本、字段和引用关系见 [source-lock.json](.ruleset/source-lock.json) 和 [all-facts.json](.ruleset/all-facts.json)。同一来源的转载只计一次。DNS 解析状态、IP 所在地、备案和业务区域分别核对。
