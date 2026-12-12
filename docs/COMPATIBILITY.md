# 规则格式与匹配范围

[返回首页](../README.md)

平台细则与分流总类使用精确域名、域名后缀。PCDN、Ads、Telemetry 还可能包含关键词、通配符或正则；按客户端能力转换。

| 客户端 | 规则格式 | 拦截集合主订阅 |
| :---: | :---: | :---: |
| Mihomo | .mrs | PCDN / Ads 用完整 YAML；Telemetry 用 MRS |
| Stash | .mrs | PCDN / Ads 用完整 YAML；Telemetry 用 MRS |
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
| pcdn | Mihomo | 170 | 272 | 0 |
| pcdn | Stash | 170 | 272 | 0 |
| pcdn | Surge | 170 | 270 | 4 |
| pcdn | Loon | 170 | 270 | 4 |
| pcdn | Quantumult X | 170 | 270 | 4 |
| pcdn | Egern | 170 | 272 | 0 |
| pcdn | Shadowrocket | 170 | 220 | 54 |
| pcdn | sing-box | 170 | 272 | 0 |
| Ads | Mihomo | 983 | 984 | 0 |
| Ads | Stash | 983 | 984 | 0 |
| Ads | Surge | 983 | 983 | 1 |
| Ads | Loon | 983 | 983 | 1 |
| Ads | Quantumult X | 983 | 983 | 1 |
| Ads | Egern | 983 | 984 | 0 |
| Ads | Shadowrocket | 983 | 983 | 1 |
| Ads | sing-box | 983 | 984 | 0 |
| Telemetry | Mihomo | 45 | 45 | 0 |
| Telemetry | Stash | 45 | 45 | 0 |
| Telemetry | Surge | 45 | 45 | 0 |
| Telemetry | Loon | 45 | 45 | 0 |
| Telemetry | Quantumult X | 45 | 45 | 0 |
| Telemetry | Egern | 45 | 45 | 0 |
| Telemetry | Shadowrocket | 45 | 45 | 0 |
| Telemetry | sing-box | 45 | 45 | 0 |

## 未表达的原式

下列条目保持原始匹配范围，没有用更宽的关键词替代。

<details>
<summary>pcdn · Surge：4 条</summary>

```text
DOMAIN-REGEX,.*p2p.*qq.com
DOMAIN-REGEX,.*pcdn.*biliapi.net
DOMAIN-REGEX,.*pcdn.*youku.com
DOMAIN-REGEX,trk-([0-9\-]+)\.douyucdn\.cn
```

</details>

<details>
<summary>pcdn · Loon：4 条</summary>

```text
DOMAIN-REGEX,.*p2p.*qq.com
DOMAIN-REGEX,.*pcdn.*biliapi.net
DOMAIN-REGEX,.*pcdn.*youku.com
DOMAIN-REGEX,trk-([0-9\-]+)\.douyucdn\.cn
```

</details>

<details>
<summary>pcdn · Quantumult X：4 条</summary>

```text
DOMAIN-REGEX,.*p2p.*qq.com
DOMAIN-REGEX,.*pcdn.*biliapi.net
DOMAIN-REGEX,.*pcdn.*youku.com
DOMAIN-REGEX,trk-([0-9\-]+)\.douyucdn\.cn
```

</details>

<details>
<summary>pcdn · Shadowrocket：54 条</summary>

```text
DOMAIN-REGEX,.*p2p.*qq.com
DOMAIN-REGEX,.*pcdn.*biliapi.net
DOMAIN-REGEX,.*pcdn.*youku.com
DOMAIN-REGEX,trk-([0-9\-]+)\.douyucdn\.cn
DOMAIN-WILDCARD,*-p2p-*.chat.bilibili.com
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
DOMAIN-WILDCARD,*cn-*.bilivideo.cn*
DOMAIN-WILDCARD,*cn-*.bilivideo.com*
DOMAIN-WILDCARD,*p2p*douyucdn.cn
DOMAIN-WILDCARD,*p2p*douyucdn.cn*
DOMAIN-WILDCARD,*p2p*gslb*
DOMAIN-WILDCARD,*p2p*qq.com
DOMAIN-WILDCARD,*p2p*qq.com*
DOMAIN-WILDCARD,*pcdn*.xxpkg.com
DOMAIN-WILDCARD,*pcdn*biliapi.net
DOMAIN-WILDCARD,*pcdn*biliapi.net*
DOMAIN-WILDCARD,*pcdn*youku.com
DOMAIN-WILDCARD,*pcdn*youku.com*
DOMAIN-WILDCARD,?*-p2p-?*.pull.yximgs.com
DOMAIN-WILDCARD,?*-p2p-pull.live-voip.com
DOMAIN-WILDCARD,?*-p2p-pull.video-voip.com
DOMAIN-WILDCARD,?*-p2p.pull.yximgs.com
DOMAIN-WILDCARD,apd-*.teg.tencent-cloud.net
DOMAIN-WILDCARD,config-p2p-*.vcloud.ks-live.com
DOMAIN-WILDCARD,dyp2p-*.douyucdn.cn
DOMAIN-WILDCARD,dyp2p-*.douyucdn2.cn
DOMAIN-WILDCARD,p2p*.qq.com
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
<summary>Ads · Shadowrocket：1 条</summary>

```text
DOMAIN-REGEX,^speed\.(coe|open)\.ad\.[a-z]{2,6}\.prod\.hosts\.ooklaserver\.net$
```

</details>

## 去重与规则顺序

相同明确域名及被明确拦截后缀覆盖的子域，依次保留在 PCDN、Ads、Telemetry；分流文件移除这些明确条目。宽泛父域保留正常平台业务，因此拦截订阅要先于总类、平台和直连订阅。总类与细则之间的包含关系保留，便于单独订阅。

关键词和正则可以覆盖很大范围。指定输入中的 `pcdn`、`mcdn`、`hcdn` 关键词会命中 `ipcdn.apple.com`、`tripcdn.cn`、`dmcdn.net` 等普通域名。构建保留输入范围，跨文件清理只使用明确域名与后缀。

PCDN 包含 `*.mountaintoys.cn`、`*.szbdyd.com`、`mcdn.bilivideo.net` 和 `(cn-.*\.bilivideo\.(com|cn))`。正则的外层 `/.../` 是输入分隔符，输出保存其内部表达式。

[PCDN 报告](../.ruleset/pcdn-report.json) · [Ads 报告](../.ruleset/ads-report.json) · [Telemetry 报告](../.ruleset/telemetry-report.json)
