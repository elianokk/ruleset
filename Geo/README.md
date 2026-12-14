# 🌍 Geo 数据资源

[返回首页](../README.md) · [版本与来源](manifest.json)

| 资源 | 内容 | 来源 |
| :---: | :---: | :---: |
| [Country.mmdb](Country.mmdb) | 查询全球 IP 所在的国家或地区，含 Loyalsoldier 对中国网段和私有地址的处理 | [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) 的 Country-without-asn.mmdb，锁定提交并校验上游 SHA-256 |
| [ASN.mmdb](ASN.mmdb) | IP 对应 ASN | [DB-IP Lite ASN](https://db-ip.com/db/download/ip-to-asn-lite) 官方月度原文件 |
| [GeoIP.dat](GeoIP.dat) | 国家、地区与上游 IP 集合 | [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) 的增强版 geoip.dat，和 China CIDR 共用锁定提交 |
| [GeoSite.dat](GeoSite.dat) | 本仓库分类、原生属性与兼容分组 | 八客户端共用的规则范围，另附 [Loyalsoldier](https://github.com/Loyalsoldier/v2ray-rules-dat) 的两个独立分组 |

Country.mmdb 和 GeoIP.dat 沿用 Loyalsoldier、GeoLite2 及其组件的许可和署名。ASN.mmdb 采用 DB-IP Lite 的 CC BY 4.0。详见[授权与署名](../NOTICE.md)。

## GeoSite 使用方法

GeoSite 分组名使用大写字母，空格换成连字符。例如，Google AI 对应 `GOOGLE-AI`，AI Intl 对应 `AI-INTL`。每次构建都会同步域名、后缀、关键词和正则表达式。

原 `FACEBOOK-MESSENGER` 已并入 `FACEBOOK`，原 `BAIDU-WENXIN` 已并入 `BAIDU-AI`。请在配置中替换旧分组名。

| 常用写法 | 匹配范围 |
| :---: | :---: |
| `geosite:cn` | 与 `CHINA` 一致，含本土和外企中国区直连域名 |
| `geosite:category-ads-all` | 与 `ADS` 一致，默认包含 Business Allow 的所有域名和子域 |
| `geosite:category-ai-!cn` | 与本仓库 `AI-INTL` 一致，包含混元等平台的国内和共享入口 |
| `geosite:gfw`、`geosite:geolocation-!cn` | 两个独立的上游分组，按需启用。品牌中国区和直连例外应放在它们之前 |
| `geosite:google@cn`、`geosite:apple@cn` | 在对应品牌范围内只选带 `cn` 属性的记录。需要本仓库中国区细则时使用 `GOOGLE-CN`、`APPLE-CN` |

选用 `ADS` 时，将它设为拒绝，放在品牌和直连汇总之前。`ADS` 已包含业务名单中的域名及其子域。若广告主后台、支付或登录受影响，请把 `BUSINESS-ALLOW` 放在 `ADS` 前，按业务选择直连或代理。同一组的两个名称选一个即可。

`@cn`、`@!cn`、`@ads`、`@telemetry` 来自 V2Fly 和对应的上游分组。只有已收录且有来源依据的记录才保留标签。部分子域会单独列出，便于按标签筛选。按品牌属性筛选的结果可能与本仓库的地区细则不同。

[品牌与分类差异表](DIFFERENCES.md) · [完整报告](../.ruleset/geosite-audit.json) · [下载差异明细](../.ruleset/geosite-differences.tsv.gz) · [版本与校验值](../.ruleset/cache/loyalsoldier-geosite/lock.json)

`CHINA` 和 `CHINA-NATIVE` 在 GeoSite 中只匹配域名。要同时匹配大陆 IPv4 和 IPv6 网段，请配合 `GeoIP.dat` 的 `CN` 分组。使用其他来源的配置时，请先核对分组名。

文件校验值、结构检查和样本结果见 [manifest.json](manifest.json)。仅凭 IP 所在地，无法判断业务区域或大陆网络能否直连。
