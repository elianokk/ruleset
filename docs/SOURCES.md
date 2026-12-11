# 来源与标签

[返回首页](../README.md) · [全部标签索引](UPSTREAM-TAGS.md)

| 来源 | 当前用途 | 标签或内容 |
| :---: | :---: | :---: |
| [V2Fly domain-list-community](https://github.com/v2fly/domain-list-community) | 社区分类、变化发现、品牌细则及拦截标签 | `category-*`、服务文件、`@cn`、`@!cn`、`@ads`、`@telemetry` |
| [fastoo](https://www.nodeseek.com/space/6028) | 交叉验证补全 | 纯域名，无品牌或属性标签 |
| [SukkaW/Surge](https://github.com/SukkaW/Surge) | 提交与变更文件的发现、冲突信号 | 读取提交与变更文件记录 |
| [dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) | 国内 DNS 加速覆盖差集提示 | `accelerated-domains.china.conf` |
| [DB-IP Lite](https://db-ip.com/db/download/ip-to-country-lite) | Country / ASN MMDB | 国家和 ASN 字段 |
| [V2Fly GeoIP](https://github.com/v2fly/geoip) | 官方 GeoIP.dat 原包 | 国家、地区与上游集合 |
| [MetaCubeX/mihomo](https://github.com/MetaCubeX/mihomo) / [SagerNet/sing-box](https://github.com/SagerNet/sing-box) | 二进制格式编译器 | MRS / SRS，参与格式转换 |

## V2Fly 的文件标签与属性

当前固定提交 [`af726614e140`](https://github.com/v2fly/domain-list-community/tree/af726614e140010acaafbc8f2c26899ba048de1e/data) 解析出 1,561 个文件或关联标签、122 个 category-* 分类，以及 41,522 条原始记录。全部 category-* 都参与解析。实际生成哪些业务规则，取决于分类注册表和边界映射。

| 标记 | 含义与本仓库用法 | 原始记录数 |
| :---: | :---: | :---: |
| `@ads` | 广告属性，生成 Ads | 845 |
| `@telemetry` | 遥测属性，生成 Telemetry；与 Ads 重复时保留在 Ads | 243 |
| `@cn` | 条目的大陆区域属性，配合业务边界分类 | 1235 |
| `@!cn` | 名为 !cn 的海外区域属性 | 406 |
| `@-!cn` | include 过滤时排除带 !cn 属性的记录 | — |

`category-*` 是包含其他文件的分类清单；服务文件是平台规则；`@...` 是条目属性，三者用途不同。Ads 只取实际带 @ads 的记录，不把整个广告行业总类当成广告拦截表。

## 国内补充与业务边界

[fastoo](https://www.nodeseek.com/space/6028) 维护的[域名清单](https://static-file-global.353355.xyz/rules/cn-additional-list.txt) 用于交叉验证补全 China-Native，当前成功快照含 44,611 个唯一域名。清单仅含域名；构建时与已有规则和国际业务例外对照，冲突条目暂缓并入，其余补齐 China-Native。平台细则沿用服务分类，冲突见[清单](../region-conflicts.json)。

例如 `z.ai` 的国际业务与 `zchat.z.ai` 的大陆业务分别处理。域名注册主体、备案、IP 所在地和实际业务区域分别记录，不能用其中一项替代全部判断。

## 变化发现与证据

[SukkaW/Surge](https://github.com/SukkaW/Surge) 同步时读取提交与变更文件记录；[dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) 用于加速覆盖差集。两者产生发现和复核信号，不自动覆盖既有业务边界。

上游提交、哈希和血缘保存在 [.ruleset/source-lock.json](../.ruleset/source-lock.json)。同源转抄按同一 lineage_group 统计。官方声明、技术关联与受控实测按证据强度复核；社区分类本身不等于逐域名官方确权。

编译器仓库只负责格式转换；MetaCubeX 聚合数据不参与独立归属确认。

[授权与署名](../NOTICE.md) · [PCDN 组件授权](../licenses/pcdn/NOTICE.md)
