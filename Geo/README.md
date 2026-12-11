# 🌍 Geo 数据资源

[返回首页](../README.md) · [版本与来源](manifest.json)

| 资源 | 内容 | 来源 |
| :---: | :---: | :---: |
| [Country.mmdb](Country.mmdb) | IP 国家数据库 | [DB-IP Lite](https://db-ip.com/db/download/ip-to-country-lite) 官方月度原文件 |
| [ASN.mmdb](ASN.mmdb) | IP 对应 ASN | [DB-IP Lite ASN](https://db-ip.com/db/download/ip-to-asn-lite) 官方月度原文件 |
| [GeoIP.dat](GeoIP.dat) | 国家、地区及上游 IP 集合 | [V2Fly GeoIP](https://github.com/v2fly/geoip) 官方发布原包 |
| [GeoSite.dat](GeoSite.dat) | 本仓库总类、平台与拦截集合 | 与八个客户端使用相同规则生成 |

DB-IP Lite 采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，数据署名归 DB-IP。GeoIP 沿用上游 CC BY-SA 4.0 和组件署名。各数据集继续遵循其上游授权，详见[授权与署名](../NOTICE.md)。

GeoSite 的集合名转为大写，空格替换为连字符，例如 `AI-INTL`、`CHINA-NATIVE`、`ADS`。域名、后缀、关键词和正则按本次规则同步编码。

资源摘要、结构解析和样本结果在 manifest 中保存。IP 地理位置不能单独证明业务区域或大陆网络可直连。
