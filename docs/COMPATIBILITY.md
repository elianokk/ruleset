# 规则格式与匹配范围

[返回首页](../README.md)

平台细则和汇总规则按完整域名或域名后缀匹配。pcdn、Ads 和 Telemetry 还可能使用关键词、通配符或正则表达式，各客户端支持的范围见下表。

| 客户端 | 规则格式 | 拦截集合主订阅 |
| :---: | :---: | :---: |
| Mihomo | .mrs | 提供 YAML 时使用完整 YAML，其余使用 MRS |
| Stash | .mrs | 提供 YAML 时使用完整 YAML，其余使用 MRS |
| Surge | .list | .list |
| Loon | .lsr | .lsr |
| Quantumult X | .list | .list |
| Egern | .yaml | .yaml |
| Shadowrocket | .list | .list |
| sing-box | .srs / .json | SRS / JSON |

Mihomo 和 Stash 的完整 YAML 使用 `classical` 类型。客户端支持正则表达式时，构建工具会把通配符转成带锚点的正则表达式。Surge、Loon 和 Quantumult X 只接收能等价转换的通配符。Shadowrocket 使用已确认支持的通用语法。

## 订阅迁移

如果你用的是下表中的原订阅，请到对应的客户端页面复制新链接。使用 GeoSite 时，请改用表中的新分组名。

| 原订阅 | 新订阅 | 新 GeoSite 分组 | 覆盖范围 |
| :---: | :---: | :---: | :---: |
| Facebook Messenger | Facebook | `FACEBOOK` | Facebook 主站和 Messenger。Communication 仍只收录其中的 Messenger 域名 |
| Baidu Wenxin | Baidu AI | `BAIDU-AI` | 文心一言、ERNIE 和千帆国际接口 |
| Qwen Intl | Alibaba AI Intl | `ALIBABA-AI-INTL` | 通义千问与阿里云 Model Studio 的国际入口 |
| ByteDance AI Intl | ByteDance AI | `BYTEDANCE-AI` | 原国际服务、BytePlus ModelArk 和 Seed 共享入口 |

Tencent Hunyuan 和 Kling AI 沿用原链接，匹配范围有所扩大。混元新增国际和共享接口，可灵新增 `kling.ai`。Baidu AI 收录文心和千帆国际服务的入口。

AI Intl 完整收录 Alibaba AI Intl、Tencent Hunyuan、ByteDance AI、Baidu AI 和 Kling AI。如果这五个平台和其他 AI 服务使用同一条线路，订阅 AI Intl 即可。它也会匹配混元国内接口、Seed、文心和可灵的共享入口。

在 Quantumult X 中，AI Intl 默认使用 `proxy`。要让混元国内接口或文心一言直连，请将 Tencent Hunyuan 或 Baidu AI 放在 AI Intl 前，不设置 `force-policy`。Baidu AI 仅对 `yiyan.baidu.com` 及其子域使用 `direct`。

## 各客户端收录了多少条规则

| 集合 | 客户端 | 域名条数 | 主订阅总条数 | 未收录原式 |
| :---: | :---: | :---: | :---: | :---: |
| pcdn | Mihomo | 170 | 209 | 0 |
| pcdn | Stash | 170 | 209 | 0 |
| pcdn | Surge | 170 | 208 | 1 |
| pcdn | Loon | 170 | 208 | 1 |
| pcdn | Quantumult X | 170 | 208 | 1 |
| pcdn | Egern | 170 | 209 | 0 |
| pcdn | Shadowrocket | 170 | 170 | 39 |
| pcdn | sing-box | 170 | 209 | 0 |
| Ads | Mihomo | 4,522 | 4,527 | 0 |
| Ads | Stash | 4,522 | 4,527 | 0 |
| Ads | Surge | 4,522 | 4,526 | 1 |
| Ads | Loon | 4,522 | 4,526 | 1 |
| Ads | Quantumult X | 4,522 | 4,526 | 1 |
| Ads | Egern | 4,522 | 4,527 | 0 |
| Ads | Shadowrocket | 4,522 | 4,522 | 5 |
| Ads | sing-box | 4,522 | 4,527 | 0 |
| Trackers | Mihomo | 1,365 | 1,365 | 0 |
| Trackers | Stash | 1,365 | 1,365 | 0 |
| Trackers | Surge | 1,365 | 1,365 | 0 |
| Trackers | Loon | 1,365 | 1,365 | 0 |
| Trackers | Quantumult X | 1,365 | 1,365 | 0 |
| Trackers | Egern | 1,365 | 1,365 | 0 |
| Trackers | Shadowrocket | 1,365 | 1,365 | 0 |
| Trackers | sing-box | 1,365 | 1,365 | 0 |
| Analytics | Mihomo | 55 | 55 | 0 |
| Analytics | Stash | 55 | 55 | 0 |
| Analytics | Surge | 55 | 55 | 0 |
| Analytics | Loon | 55 | 55 | 0 |
| Analytics | Quantumult X | 55 | 55 | 0 |
| Analytics | Egern | 55 | 55 | 0 |
| Analytics | Shadowrocket | 55 | 55 | 0 |
| Analytics | sing-box | 55 | 55 | 0 |
| Telemetry | Mihomo | 245 | 245 | 0 |
| Telemetry | Stash | 245 | 245 | 0 |
| Telemetry | Surge | 245 | 245 | 0 |
| Telemetry | Loon | 245 | 245 | 0 |
| Telemetry | Quantumult X | 245 | 245 | 0 |
| Telemetry | Egern | 245 | 245 | 0 |
| Telemetry | Shadowrocket | 245 | 245 | 0 |
| Telemetry | sing-box | 245 | 245 | 0 |
| WinSpy | Mihomo | 7 | 7 | 0 |
| WinSpy | Stash | 7 | 7 | 0 |
| WinSpy | Surge | 7 | 7 | 0 |
| WinSpy | Loon | 7 | 7 | 0 |
| WinSpy | Quantumult X | 7 | 7 | 0 |
| WinSpy | Egern | 7 | 7 | 0 |
| WinSpy | Shadowrocket | 7 | 7 | 0 |
| WinSpy | sing-box | 7 | 7 | 0 |
| HTTPDNS | Mihomo | 47 | 47 | 0 |
| HTTPDNS | Stash | 47 | 47 | 0 |
| HTTPDNS | Surge | 47 | 47 | 0 |
| HTTPDNS | Loon | 47 | 47 | 0 |
| HTTPDNS | Quantumult X | 47 | 47 | 0 |
| HTTPDNS | Egern | 47 | 47 | 0 |
| HTTPDNS | Shadowrocket | 47 | 47 | 0 |
| HTTPDNS | sing-box | 47 | 47 | 0 |
| Hijacking | Mihomo | 2 | 2 | 0 |
| Hijacking | Stash | 2 | 2 | 0 |
| Hijacking | Surge | 2 | 2 | 0 |
| Hijacking | Loon | 2 | 2 | 0 |
| Hijacking | Quantumult X | 2 | 2 | 0 |
| Hijacking | Egern | 2 | 2 | 0 |
| Hijacking | Shadowrocket | 2 | 2 | 0 |
| Hijacking | sing-box | 2 | 2 | 0 |
| Privacy | Mihomo | 1,617 | 1,617 | 0 |
| Privacy | Stash | 1,617 | 1,617 | 0 |
| Privacy | Surge | 1,617 | 1,617 | 0 |
| Privacy | Loon | 1,617 | 1,617 | 0 |
| Privacy | Quantumult X | 1,617 | 1,617 | 0 |
| Privacy | Egern | 1,617 | 1,617 | 0 |
| Privacy | Shadowrocket | 1,617 | 1,617 | 0 |
| Privacy | sing-box | 1,617 | 1,617 | 0 |

## 无法等价转换的规则

下列原式只保存在报告里。用更宽的关键词替代会扩大拦截范围。

<details>
<summary>pcdn · Surge：1 条</summary>

```text
DOMAIN-REGEX,trk-([0-9\-]+)\.douyucdn\.cn$
```

</details>

<details>
<summary>pcdn · Loon：1 条</summary>

```text
DOMAIN-REGEX,trk-([0-9\-]+)\.douyucdn\.cn$
```

</details>

<details>
<summary>pcdn · Quantumult X：1 条</summary>

```text
DOMAIN-REGEX,trk-([0-9\-]+)\.douyucdn\.cn$
```

</details>

<details>
<summary>pcdn · Shadowrocket：39 条</summary>

```text
DOMAIN-REGEX,trk-([0-9\-]+)\.douyucdn\.cn$
DOMAIN-WILDCARD,*-p2p-*.chat.bilibili.com
DOMAIN-WILDCARD,*-p2p-v2.pull.yximgs.com
DOMAIN-WILDCARD,*-p2p.pull.yximgs.com
DOMAIN-WILDCARD,*-pcdn-*.biliapi.net
DOMAIN-WILDCARD,*.apd-*.teg.tencent-cloud.net
DOMAIN-WILDCARD,*.config-p2p-*.vcloud.ks-live.com
DOMAIN-WILDCARD,*.dyp2p-*.douyucdn2.cn
DOMAIN-WILDCARD,*.gslb.ubeethiesemo.com
DOMAIN-WILDCARD,*.mountaintoys.cn
DOMAIN-WILDCARD,*.p2p-punch-*.xxpkg.com
DOMAIN-WILDCARD,*.p2p.huya.com
DOMAIN-WILDCARD,*.p2pable-*.douyucdn.cn
DOMAIN-WILDCARD,*.p2pchunk-*.douyucdn.cn
DOMAIN-WILDCARD,*.p2ptun.qq.com
DOMAIN-WILDCARD,*.pcdn.yximgs.com
DOMAIN-WILDCARD,*.seeds*-darwin.xycdn.com
DOMAIN-WILDCARD,*.stun*.chat.bilibili.com
DOMAIN-WILDCARD,*.stun*.douyucdn.cn
DOMAIN-WILDCARD,*.stun*.qvb.qcloud.com
DOMAIN-WILDCARD,*.stun.yfp2p.net
DOMAIN-WILDCARD,*.szbdyd.com
DOMAIN-WILDCARD,*pcdn*.xxpkg.com
DOMAIN-WILDCARD,?*-p2p-?*.pull.yximgs.com
DOMAIN-WILDCARD,?*-p2p.pull.yximgs.com
DOMAIN-WILDCARD,apd-*.teg.tencent-cloud.net
DOMAIN-WILDCARD,config-p2p-*.vcloud.ks-live.com
DOMAIN-WILDCARD,dyp2p-*.douyucdn.cn
DOMAIN-WILDCARD,dyp2p-*.douyucdn2.cn
DOMAIN-WILDCARD,p2p-*.douyucdn.cn
DOMAIN-WILDCARD,p2p-punch-*.xxpkg.com
DOMAIN-WILDCARD,p2pable-*.douyucdn.cn
DOMAIN-WILDCARD,p2pchunk-*.douyucdn.cn
DOMAIN-WILDCARD,p2plive-*.douyucdn.cn
DOMAIN-WILDCARD,seeds*-darwin.xycdn.com
DOMAIN-WILDCARD,stun*.chat.bilibili.com
DOMAIN-WILDCARD,stun*.douyucdn.cn
DOMAIN-WILDCARD,stun*.qvb.qcloud.com
DOMAIN-WILDCARD,upos-sz-302*.bilivideo.com
```

</details>

<details>
<summary>Ads · Surge：1 条</summary>

```text
DOMAIN-REGEX,^speed\.(coe|open)\.ad\.[a-z]{2,6}\.prod\.hosts\.ooklaserver\.net$
```

</details>

<details>
<summary>Ads · Loon：1 条</summary>

```text
DOMAIN-REGEX,^speed\.(coe|open)\.ad\.[a-z]{2,6}\.prod\.hosts\.ooklaserver\.net$
```

</details>

<details>
<summary>Ads · Quantumult X：1 条</summary>

```text
DOMAIN-REGEX,^speed\.(coe|open)\.ad\.[a-z]{2,6}\.prod\.hosts\.ooklaserver\.net$
```

</details>

<details>
<summary>Ads · Shadowrocket：5 条</summary>

```text
DOMAIN-REGEX,^speed\.(coe|open)\.ad\.[a-z]{2,6}\.prod\.hosts\.ooklaserver\.net$
DOMAIN-WILDCARD,*-ad-sign.byteimg.com
DOMAIN-WILDCARD,*-tos.pstatp.com
DOMAIN-WILDCARD,*pangolin.snssdk.com
DOMAIN-WILDCARD,*video-cn.snssdk.com
```

</details>

## 去重与规则顺序

**Business Allow** 是业务名单，用于保障广告主后台、支付、登录等功能正常运行。**Ads** 已包含名单中的全部域名及其子域。如果启用 Ads 后这些功能受到影响，请把 **Business Allow** 放在 **Ads** 前，按业务需要选择直连或代理。

拦截规则放在平台、品牌和直连规则前。每个拦截集合单独去重。分流文件移除已确认的拦截项，保留业务放行规则和正常使用的父域名。

客户端按配置中的先后顺序匹配。需要单独分流的产品或地区细则应排在品牌前，例如先匹配 Apple CN 和 APNs，再匹配 Apple。域名规则无法区分同一主机上的不同网页路径。

关键词和正则可以覆盖很大范围。指定输入中的 `pcdn`、`mcdn`、`hcdn` 关键词会命中 `ipcdn.apple.com`、`tripcdn.cn`、`dmcdn.net` 等普通域名。构建时会排除可能误拦放行子域的关键词和模式，原式和原因见各组报告。

DNS CN 和 DNS Intl 分别匹配国内和国际解析器。DoH 和 DoT 匹配已知的加密解析服务，HTTPDNS 用于拦截应用内置的解析服务。详见 [DNS 设置](../DNS/README.md)。

[PCDN 报告](../.ruleset/pcdn-report.json) · [Ads 报告](../.ruleset/ads-report.json) · [Telemetry 报告](../.ruleset/telemetry-report.json)
