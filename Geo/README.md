# 🌍 Geo 数据资源

[返回首页](../README.md) · [版本与来源](manifest.json)

| 资源 | 内容 | 来源 |
| :---: | :---: | :---: |
| [Country.mmdb](Country.mmdb) | 全球国家/地区查询；以 Loyalsoldier 的中国与私网覆盖生成 | [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) 的 Country-without-asn.mmdb，锁定提交并校验上游 SHA-256 |
| [ASN.mmdb](ASN.mmdb) | IP 对应 ASN | [DB-IP Lite ASN](https://db-ip.com/db/download/ip-to-asn-lite) 官方月度原文件 |
| [GeoIP.dat](GeoIP.dat) | 国家、地区与上游 IP 集合 | [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) 的增强版 geoip.dat，和 China CIDR 共用锁定提交 |
| [GeoSite.dat](GeoSite.dat) | 本仓库分类、原生属性与兼容分组 | 八客户端共用的规则范围，另附 [Loyalsoldier](https://github.com/Loyalsoldier/v2ray-rules-dat) 的两个独立分组 |

Country.mmdb 和 GeoIP.dat 沿用 Loyalsoldier、GeoLite2 及其组件的许可和署名；ASN.mmdb 采用 DB-IP Lite 的 CC BY 4.0。各数据集继续遵循其上游授权，详见[授权与署名](../NOTICE.md)。

## GeoSite 使用方法

GeoSite 的集合名转为大写，空格替换为连字符，例如 `AI-INTL`、`CHINA-NATIVE`、`ADS`。域名、后缀、关键词和正则按本次规则同步编码。原 `GEMINI` 分组已停用，请改用 `GOOGLE-AI`。

| 常用写法 | 匹配范围 |
| :---: | :---: |
| `geosite:cn` | 与 `CHINA` 一致，含本土和外企中国区直连域名 |
| `geosite:category-ads-all` | 与 `ADS` 一致，默认包含 Business Allow 的所有域名和子域 |
| `geosite:category-ai-!cn` | 与本仓库 `AI-INTL` 一致 |
| `geosite:gfw`、`geosite:geolocation-!cn` | 两个独立的上游分组，按需启用。品牌中国区和直连例外应放在它们之前 |
| `geosite:google@cn`、`geosite:apple@cn` | 在对应品牌范围内只选带 `cn` 属性的记录。需要本仓库中国区细则时使用 `GOOGLE-CN`、`APPLE-CN` |

普通使用时将 `ADS` 设为拒绝并排在品牌和直连汇总之前。需要投放或相关登录服务时，先匹配 `BUSINESS-ALLOW` 并指定正常业务线路，再匹配 `ADS`。同一行的兼容名称和本仓库名称选一个即可。

原生属性取自 V2Fly 及对应的上游分组。只恢复现有匹配范围内有来源的标签，保留 `@cn`、`@!cn`、`@ads`、`@telemetry` 的原始记录范围。部分子域会单独出现，便于按标签筛选。品牌的属性子集和本仓库维护的地区细则可能不同。

[品牌与分类差异表](DIFFERENCES.md) · [完整报告](../.ruleset/geosite-audit.json) · [下载差异明细](../.ruleset/geosite-differences.tsv.gz) · [版本与校验值](../.ruleset/cache/loyalsoldier-geosite/lock.json)

`CHINA` 和 `CHINA-NATIVE` 在 GeoSite 中只匹配域名。要同时匹配大陆 IPv4 和 IPv6 网段，请配合 `GeoIP.dat` 的 `CN` 分组。使用其他来源的配置时，请先核对分组名。

资源摘要、结构解析和样本结果在 manifest 中保存。IP 地理位置不能单独证明业务区域或大陆网络可直连。
