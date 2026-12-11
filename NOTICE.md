# 来源、授权与证据范围

本仓库的构建脚本、来源数据、生成规则、Geo 数据与图标分别保留其适用授权，不能将一项授权覆盖全部内容。

- **v2fly/domain-list-community**：MIT；原始授权随附于 `licenses/v2fly-domain-list-community-MIT.txt`。当前提交、归属血缘、文件及行号在 `.ruleset/source-lock.json`、`.ruleset/all-facts.json` 中保存。主要用于社区分类及变化发现，不声称每条记录都是厂商声明。
- **国内补充源**：https://static-file-global.353355.xyz/rules/cn-additional-list.txt 。采用提供者自维护的国内主流企业工信部 ICP 备案域名列表，输入为纯域名。保留完整成功快照、下载地址、时间和 SHA-256；直接用于 China-Native 聚合补漏，不推断品牌或企业元数据。源文件未附单独许可证，本站保留来源说明，不宣称替作者授予额外权利。
- **SukkaW/Surge**：常规业务分类只读取 Git 提交和变更文件元数据作为发现及冲突信号，没有把它当成 V2Fly 的独立确认票；本次指定的 PCDN 数据作为独立拦截规则合并，适用授权保存在 `licenses/pcdn/`。
- **felixonmars/dnsmasq-china-list**：国内 DNS 加速覆盖差集提示，不能据此证明可直连或业务归属。保留来源与变更哈希；原始加速配置属于其上游授权。
- **DB-IP Lite Country / ASN**：CC BY 4.0。IP Geolocation and ASN data by DB-IP，https://db-ip.com/ 。使用官方未修改 MMDB；月度版本和下载地址在 `Geo/manifest.json`。授权：https://creativecommons.org/licenses/by/4.0/ 。
- **v2fly/geoip**：CC BY-SA 4.0；保留官方发布原文件、摘要、组件归属链及 `licenses/v2fly-geoip.txt`。发布记录和组件来源：https://github.com/v2fly/geoip 。GeoSite.dat 则由本仓库同一份可移植域名集合生成，来源分别如上，不冒充官方原包。
- **PCDN 数据**：组件授权和必要署名保存在 `licenses/pcdn/`，不写入订阅规则或执行代码；合并数据不以全仓库 MIT 重新授权。
- **图标**：上传者保留各图标权利。「高清图标资源库，主要用于分享与学习交流，切勿用于商业用途。」图标说明不替代其他来源的授权。

blackmatrix7/ios_rule_script 未接入；不读取、备份或迁移 Shunt_Rules。

已校验文件格式、哈希、跨格式集合一致性与来源边界。DNS 存活、GeoIP 的国家归属、工信部备案和厂商业务区域是不同证据，不能相互替代；同源转抄不能相互确权。
