# 第十六轮：E-commerce 第一批扩充

审计日期：2026-12-20。固定上游：v2fly/domain-list-community@091604b5a3d20aa5793bbb8fc92033f9c9f59208。

## 批次结果

本批新增 10 个国际电商平台的 84 条域名记录，并生成对应的平台细则。平台根域采用 DOMAIN-SUFFIX，官方明确的独立服务主机采用 DOMAIN。根域规则会覆盖该注册根域下的官方子域；共享云、公共 CDN 和支付服务没有证据时不扩大父域。

| 平台 | 记录数 | 处理范围 | 官方依据 |
| --- | ---: | --- | --- |
| Amazon Marketplace | 22 | 官方商城根域；保留各地区独立后缀 | [Amazon Global Selling](https://sell.amazon.com/global-selling) |
| Temu | 1 | temu.com 及其官方子域 | [Partner with Temu](https://www.temu.com/partner-with-temu.html) |
| SHEIN | 4 | shein.com；3 个 Open Platform 精确主机 | [SHEIN Open Platform](https://open.sheincorp.com/) |
| Mercado Libre | 8 | 平台根域和拉美地区根域 | [Global Selling](https://global-selling.mercadolibre.com/) |
| Etsy | 1 | etsy.com 及站点、API 子域 | [Etsy Open API](https://developers.etsy.com/documentation/) |
| Zalando | 28 | 各国商城根域及 zalando-lounge.com | [Partner Program Markets](https://partner.zalando.com/university/article/zalando-partner-program-markets) |
| Vinted | 1 | vinted.com 及 Pro/API 子域 | [Vinted Pro Integrations](https://developer.vinted.com/) |
| Allegro | 5 | 4 个市场根域；1 个官方图片主机 | [Allegro API](https://developer.allegro.pl/en/api/) |
| Tokopedia | 1 | tokopedia.com 及官方子域 | [Tokopedia](https://www.tokopedia.com/) |
| TikTok Shop | 13 | Shop 根域、卖家入口和 API 主机 | [TikTok Shop Partner Center](https://partner.tiktokshop.com/) |

Amazon 的 amazon.com.co、amazon.com.ng、amazon.cl、amazon.lu 目前没有对应的官方本地商城依据，本批不放入 Amazon Marketplace。它们仍可由 Amazon 品牌的上游记录覆盖，不作为电商用途细则发布。

## 上游与子域边界

- Amazon 使用固定上游文件 .ruleset/cache/v2fly/data/amazon 的实际行号记录；中国区 amazon.cn 及其他带 @cn 的条目不复制到国际电商规则。
- TikTok Shop 的 tiktokglobalshopv.com 和 tiktokshop.com 来自上游 data/tiktok:14,17，均带 @!cn。analytics.tiktok.com 带 @ads，继续只留在 Ads；不会因为 TikTok Shop 而扩大 tiktok.com，避免把 TikTok Media 一并纳入。
- SHEIN 的 openapi.sheincorp.com 和 openapi.sheincorp.cn 只收录精确主机；不使用 sheincorp.com 后缀。Allegro 的 a.allegroimg.com 也只收录精确主机。
- 各平台的官方子域由其注册根域后缀覆盖。跨注册根域的卖家、图片、登录和 API 主机单独记录，不能用相似名称推断归属。

## IP/CIDR

本批没有新增 IP/CIDR。仓库现有 category-ecommerce 与这 10 个平台的官方资料没有提供稳定、专属于平台业务的公开网段。Amazon 的 AWS 网段承载公共云租户，不能当作 Amazon Marketplace 网段；其他平台使用的 CDN、云服务或支付网络也没有足够证据直接归属。

## 拦截与发布边界

- 新增域名未命中 Ads、PCDN、Privacy 或 Telemetry。ebayadvertising.com 是现有 E-commerce 来源中的 Ads 命中，仍从普通 E-commerce 发布结果排除；本批没有改变 Ads 或 PCDN 源文件。
- Business Allow 的优先级和 user_rules.yaml 保持不变。普通品牌、平台、地区和用途订阅之间有独立用途依据时继续保留重叠。
- 生成后应满足：E-commerce 规范集合比发布集合多 1 条，差异只允许是被 Ads 拦截的 ebayadvertising.com；10 个平台细则在 8 个客户端中使用同一组域名。
