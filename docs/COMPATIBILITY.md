# 规则格式与匹配范围

[返回首页](../README.md)

平台细则与分流总类使用精确域名、域名后缀。PCDN、Ads、Telemetry 还可能包含关键词、通配符或正则；按客户端能力转换。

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

Mihomo / Stash 的完整 YAML 使用 classical 类型。通配符在支持正则的目标中转成锚定正则。Surge、Loon、Quantumult X 仅接收可等价转换的通配符；无法等价表达的正则保存在报告里。Shadowrocket 当前按可确认的通用语法输出。

## 当前构建覆盖

| 集合 | 客户端 | 域名条数 | 主订阅总条数 | 未表达原式 |
| :---: | :---: | :---: | :---: | :---: |
| pcdn | Mihomo | 170 | 209 | 0 |
| pcdn | Stash | 170 | 209 | 0 |
| pcdn | Surge | 170 | 208 | 1 |
| pcdn | Loon | 170 | 208 | 1 |
| pcdn | Quantumult X | 170 | 208 | 1 |
| pcdn | Egern | 170 | 209 | 0 |
| pcdn | Shadowrocket | 170 | 170 | 39 |
| pcdn | sing-box | 170 | 209 | 0 |
| Ads | Mihomo | 4,513 | 4,518 | 0 |
| Ads | Stash | 4,513 | 4,518 | 0 |
| Ads | Surge | 4,513 | 4,517 | 1 |
| Ads | Loon | 4,513 | 4,517 | 1 |
| Ads | Quantumult X | 4,513 | 4,517 | 1 |
| Ads | Egern | 4,513 | 4,518 | 0 |
| Ads | Shadowrocket | 4,513 | 4,513 | 5 |
| Ads | sing-box | 4,513 | 4,518 | 0 |
| Trackers | Mihomo | 1,358 | 1,358 | 0 |
| Trackers | Stash | 1,358 | 1,358 | 0 |
| Trackers | Surge | 1,358 | 1,358 | 0 |
| Trackers | Loon | 1,358 | 1,358 | 0 |
| Trackers | Quantumult X | 1,358 | 1,358 | 0 |
| Trackers | Egern | 1,358 | 1,358 | 0 |
| Trackers | Shadowrocket | 1,358 | 1,358 | 0 |
| Trackers | sing-box | 1,358 | 1,358 | 0 |
| Analytics | Mihomo | 55 | 55 | 0 |
| Analytics | Stash | 55 | 55 | 0 |
| Analytics | Surge | 55 | 55 | 0 |
| Analytics | Loon | 55 | 55 | 0 |
| Analytics | Quantumult X | 55 | 55 | 0 |
| Analytics | Egern | 55 | 55 | 0 |
| Analytics | Shadowrocket | 55 | 55 | 0 |
| Analytics | sing-box | 55 | 55 | 0 |
| Telemetry | Mihomo | 243 | 243 | 0 |
| Telemetry | Stash | 243 | 243 | 0 |
| Telemetry | Surge | 243 | 243 | 0 |
| Telemetry | Loon | 243 | 243 | 0 |
| Telemetry | Quantumult X | 243 | 243 | 0 |
| Telemetry | Egern | 243 | 243 | 0 |
| Telemetry | Shadowrocket | 243 | 243 | 0 |
| Telemetry | sing-box | 243 | 243 | 0 |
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
| Privacy | Mihomo | 1,610 | 1,610 | 0 |
| Privacy | Stash | 1,610 | 1,610 | 0 |
| Privacy | Surge | 1,610 | 1,610 | 0 |
| Privacy | Loon | 1,610 | 1,610 | 0 |
| Privacy | Quantumult X | 1,610 | 1,610 | 0 |
| Privacy | Egern | 1,610 | 1,610 | 0 |
| Privacy | Shadowrocket | 1,610 | 1,610 | 0 |
| Privacy | sing-box | 1,610 | 1,610 | 0 |

## 未表达的原式

下列条目保持原始匹配范围，没有用更宽的关键词替代。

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

拦截集合各自去重，分流文件移除明确的拦截条目，保留 Business Allow 对应的业务线路。单独订阅 Ads 即可拦截广告。需要额外保护投放等业务时，可将 Business Allow 放在拦截规则之前，并按业务选择直连或代理。宽泛父域保留正常平台业务，因此拦截订阅要先于总类、平台和直连订阅。总类与细则之间的包含关系保留，便于单独订阅。

品牌集合包含品牌根标签和登记的产品细则。同一客户端配置中，独立产品规则应排在品牌规则前；索引行顺序不会改变客户端的匹配优先级。规则按主机匹配，共用主机或同一主机下的网页路径无法精确分开。Apple CN 与 APNs 继续单独维护，使用品牌集合时应先放置相应地区或直连细则。

关键词和正则可以覆盖很大范围。指定输入中的 `pcdn`、`mcdn`、`hcdn` 关键词会命中 `ipcdn.apple.com`、`tripcdn.cn`、`dmcdn.net` 等普通域名。构建排除不能安全避开放行子域的关键词和模式，原式及原因见各组报告。

DNS CN 用于国内解析端点，DNS Intl 和 DoT 用于国际解析端点。HTTPDNS 是应用内置解析拦截。独立 DNS 配置见 [DNS](../DNS/README.md)。

[PCDN 报告](../.ruleset/pcdn-report.json) · [Ads 报告](../.ruleset/ads-report.json) · [Telemetry 报告](../.ruleset/telemetry-report.json)
