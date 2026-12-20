# 第十五轮：六个覆盖缺口的发布边界复核

审计日期：2026-12-20。
固定上游：Loyalsoldier tag 202612192203；展开源 v2fly commit eed93f0164d3309ec4e987dbac484223820e1b14。

## 结论

六个分组都已经完成逐项审计，当前状态是“审计完成、发布保持 HOLD”。缺口来自共享父域、动态正则或跨地区父域边界，不能用宽泛后缀补齐。普通品牌规则继续保留已能安全表达的记录；Ads、PCDN、Privacy 和 Business Allow 规则不因本轮缺口改变。

| 上游组 | 源文件 / 行号 | 原始匹配 | 当前覆盖 | 官方证据 | HOLD 原因与处置 |
| --- | --- | --- | --- | --- | --- |
| ALIBABACLOUD | data/alibabacloud: 1-9, 11-14 | domain 9、full 4；`cn` 4、`!cn` 9 | 12/13；普通 12 | [Alibaba Cloud](https://www.alibabacloud.com/)、[Regions and zones](https://www.alibabacloud.com/help/en/regions-and-zones) | `alibabacloud.com` 作为国际父域会覆盖 `cn.alibabacloud.com` 等大陆端点。当前保留 `www.alibabacloud.com` 精确入口和区域细则，不把国际父域扩大为普通后缀。 |
| EPICGAMES | data/epicgames: 3-28, 30-34 | domain 30、regexp 3；`cn` 2 | 30/33；普通 30 | [Epic Games](https://www.epicgames.com/site/en-US/home)、[Epic Store](https://store.epicgames.com/) | 未覆盖的是 `file.myqcloud.com` 与 `akamaized.net` 动态正则。普通 canonical 只接受精确/后缀，不能用共享父域替代正则；继续保留可表达的品牌域和地区记录。 |
| HUAWEICLOUD | data/huaweicloud: 1-96, 99-140, 143-238, 241-277, 280-299 | domain 291；`!cn` 44 | 290/291；普通 290 | [Huawei Cloud International](https://www.huaweicloud.com/intl/en-us/)、[DNS endpoint documentation](https://support.huaweicloud.com/intl/en-us/productdesc-dns/dns_pd_0001.html) | 缺口是 `myhuaweicloud.com` 共享云父域。已有地区端点和精确产品域，直接放入父域会覆盖客户租户；保持 HOLD。 |
| MIHOYO-CN | data/mihoyo-cn: 2-10, 13, 16, 19, 22, 25, 28, 31, 34 | domain 16、regexp 1；`cn` 1、`ads` 1、`telemetry` 1 | 16/17；普通 16，拦截 1 | [miHoYo](https://www.mihoyo.com/)、[HoYoverse](https://www.hoyoverse.com/) | 缺口是 `^.+-mihayo.akamaized.net$` 动态正则。不能扩成 `akamaized.net`，`log-upload.mihoyo.com` 继续留在 Ads/Telemetry，不下放普通规则。 |
| QCLOUD | data/qcloud: 4-215, 218-229, 232-261, 274-406 | domain 357；`!cn` 63 | 340/347；普通 339，拦截专用 1 | [Tencent Cloud](https://www.tencentcloud.com/)、[COS documentation](https://cloud.tencent.com/document/product/436/6224) | 缺口集中在 `qcloud.com`、`myqcloud.com`、`my-qcloud.com`、`tencentcloudapi.com`、`tencentcos.cn`、`tencentcos.com`、`tencentcos.com.cn` 等共享命名空间。国际区域端点可保留，父域和 `cdntips.net` 不下放普通规则；`cdntips.net` 仅按 Ads 处置。 |
| VIU | data/viu: 2-4, 7-10 | full 4、domain 2、regexp 1 | 6/7；普通 6 | [Viu](https://www.viu.com/)、[Viu OTT](https://www.viu.com/ott/) | 缺口是 `^ewcdn[0-9]+.nowe.com$` 动态 CDN 正则。不能用 `nowe.com` 父域替代；继续保留已确认的 Viu/ViuTV 入口和精确 CloudFront 主机。 |

## 发布影响

- 这六项均有固定版本、源行号、原始属性、地区和共享云检查、官方用途证据及发布处置记录。
- `deferred-coverage-gap` 表示有意保留的安全边界，不代表复核未完成，也不允许直接扩大父域。
- 如果未来要支持这些正则，应先增加跨客户端统一的正则表达能力、匹配回归和共享云租户门禁，再迁移对应记录；在此之前保持当前窄范围。
- `fastoo` 快照重复项可跳过重复生命周期核验，但地区、Ads、PCDN、Privacy、Business Allow 和 `user_rules.yaml` 保护仍然有效。
