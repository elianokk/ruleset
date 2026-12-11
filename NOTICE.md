# 来源、授权与证据范围

本仓库的脚本、来源数据、Geo 数据和图标分别遵循其适用授权。

| 组件 | 来源与授权 | 当前用途 |
| :---: | :---: | :---: |
| 社区域名数据 | [V2Fly domain-list-community](https://github.com/v2fly/domain-list-community)，[MIT 原文](licenses/v2fly-domain-list-community-MIT.txt) | 社区分类、变化发现及 Ads / Telemetry 属性提取；提交和行号保存在 `.ruleset/` |
| [fastoo](https://www.nodeseek.com/space/6028) | [cn-additional-list.txt](https://static-file-global.353355.xyz/rules/cn-additional-list.txt) | 纯域名直接补全 China-Native，保留下载地址、成功快照和 SHA-256；源未附单独许可证，本仓库不替作者授予额外权利 |
| 变更信号 | [SukkaW/Surge](https://github.com/SukkaW/Surge) | 分类同步读取提交和变更文件记录 |
| 国内 DNS 加速覆盖 | [dnsmasq-china-list](https://github.com/felixonmars/dnsmasq-china-list) | 生成覆盖差集提示，原始加速配置保留其上游授权 |
| Country / ASN | [DB-IP Lite](https://db-ip.com/)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 官方未修改 MMDB，IP Geolocation and ASN data by DB-IP |
| GeoIP | [V2Fly GeoIP](https://github.com/v2fly/geoip)，[上游授权](licenses/v2fly-geoip.txt) | 保留官方原包、摘要和组件归属链，按上游 CC BY-SA 4.0 使用 |
| GeoSite | [本仓库规则](CATALOG.md) | 与八个客户端使用同一份最终集合生成，组件授权分别沿用 |
| PCDN | [组件授权与必要署名](licenses/pcdn/NOTICE.md) | 授权单独保存，不写入订阅规则或执行代码，不以全仓库 MIT 重新授权 |
| 图标 | [图标索引](icons/icons.json) | 各图标权利归权利人；上传者的用途说明见下文 |

图标用途说明：高清图标资源库，主要用于分享与学习交流，切勿用于商业用途。

来源固定版本、字段与血缘见 [source-lock.json](.ruleset/source-lock.json) 和 [all-facts.json](.ruleset/all-facts.json)。同源转抄按同一血缘处理。DNS 存活、IP 国家、备案和业务区域分别判断。
