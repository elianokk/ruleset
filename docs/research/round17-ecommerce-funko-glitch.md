# 第十七轮：Funko 与 Glitch Productions 电商细则

审计日期：2026-12-20。固定上游：v2fly/domain-list-community@091604b5a3d20aa5793bbb8fc92033f9c9f59208。

## 处理结果

本轮只拆出两个独立细则；其余上游直接列出的电商项目继续保留在 E-commerce 总类，不新增独立订阅。

| 细则 | 规则 | 范围 | 官方依据 |
| --- | --- | --- | --- |
| Funko | funko.com、funko.my.site.com | 商城根域 + 官方支持精确主机 | Funko、Funko Support |
| Glitch Productions | glitchprod.com、glitchproductions.store | 官方品牌站点 + 官方商店根域 | Glitch Productions、Official Store |

## 上游依据与匹配方式

- .ruleset/cache/v2fly/data/category-ecommerce:55-56 提供 Funko 记录，其中 funko.com 使用根域后缀，full:funko.my.site.com 保持精确主机。
- .ruleset/cache/v2fly/data/category-ecommerce:59-60 提供 Glitch Productions 两个官方根域，均使用 DOMAIN-SUFFIX 范围。
- 两个细则与 E-commerce 保持并行重叠；总类中的原始记录不删除。

## 拦截、共享云与 IP/CIDR

- 本轮不修改 Ads、PCDN、Privacy、Telemetry 或 Business Allow 源文件。
- funko.my.site.com 只保留精确主机，不扩大 my.site.com 公共云父域。
- 上游本批只提供域名记录，没有可安全归属到 Funko 或 Glitch Productions 的专属 IP/CIDR；不新增网段。
