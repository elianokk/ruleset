# 🌍 Geo 数据资源

[返回首页](../README.md) · [版本与来源](manifest.json)

| 资源 | 内容 | 来源 |
| :---: | :---: | :---: |
| [Country.mmdb](Country.mmdb) | 全球国家/地区查询；以 Loyalsoldier 的中国与私网覆盖生成 | [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) 的 Country-without-asn.mmdb，锁定提交并校验上游 SHA-256 |
| [ASN.mmdb](ASN.mmdb) | IP 对应 ASN | [DB-IP Lite ASN](https://db-ip.com/db/download/ip-to-asn-lite) 官方月度原文件 |
| [GeoIP.dat](GeoIP.dat) | 国家、地区与上游 IP 集合 | [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) 的增强版 geoip.dat，和 China CIDR 共用锁定提交 |
| [GeoSite.dat](GeoSite.dat) | 本仓库总类、平台与拦截集合 | 与八个客户端使用相同规则生成 |

Country.mmdb 和 GeoIP.dat 沿用 Loyalsoldier、GeoLite2 及其组件的许可和署名；ASN.mmdb 采用 DB-IP Lite 的 CC BY 4.0。各数据集继续遵循其上游授权，详见[授权与署名](../NOTICE.md)。

GeoSite 的集合名转为大写，空格替换为连字符，例如 `AI-INTL`、`CHINA-NATIVE`、`ADS`。域名、后缀、关键词和正则按本次规则同步编码。原 `GEMINI` 分组已停用，请改用 `GOOGLE-AI`。

`CHINA` 和 `CHINA-NATIVE` 在 GeoSite 中只匹配域名。要同时匹配大陆 IPv4 和 IPv6 网段，请配合 `GeoIP.dat` 的 `CN` 分组。使用其他来源的配置时，请先核对分组名。

资源摘要、结构解析和样本结果在 manifest 中保存。IP 地理位置不能单独证明业务区域或大陆网络可直连。
