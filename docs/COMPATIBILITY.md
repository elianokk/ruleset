# 规则格式与匹配范围

[返回首页](../README.md)

域名规则可按完整域名或后缀匹配。例如，Google AI 和 AI Intl 都保留了 `generativelanguage.googleapis.com` 等 8 个接口的后缀规则。假设请求发往 `test.generativelanguage.googleapis.com`，后缀规则能匹配它，精确规则只匹配 `generativelanguage.googleapis.com` 本身。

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

Mihomo 和 Stash 的 Ads、pcdn 提供两种格式。完整 YAML 使用 `classical`，保留关键词、通配符和正则表达式。MRS 只收录精确域名和域名后缀。

Egern 分别保存关键词、通配符和正则表达式。生成 sing-box 订阅时，工具把通配符转成正则。生成 Surge、Loon、Quantumult X 和 Shadowrocket 订阅时，工具尝试把正则转成通配符。同一条正则可能展开为多条规则，因此各客户端的条数会有差异。

[Profiles](../Profiles/) 中的两份 Mihomo 示例和 Loon 示例沿用第三方 AdRules，并单独匹配下文的两个 B 站上报地址。Mihomo 按 Ads 组的选择处理，Loon 用本地规则拒绝。要使用本仓库的业务放行名单，Mihomo 请选用 [Ads.yaml](https://raw.githubusercontent.com/elianokk/ruleset/main/Mihomo/Ads.yaml) 并设置 `behavior: classical`，Loon 请选用 [Ads.lsr](https://raw.githubusercontent.com/elianokk/ruleset/main/Loon/Ads.lsr)。

## 订阅迁移

B 站的普通视频节点（如 `cn-gddg-cm-01-02.bilivideo.com`）已移出 **pcdn**。`mcdn.bilivideo.com` 及其子域仍由 **pcdn** 拦截。自行搭配订阅时，请同时启用本仓库的 **Ads**，继续拦截 `data.bilibili.com` 和 `dataflow.biliapi.com` 两个上报地址。

这两条 Ads 规则只匹配上报地址本身。`upos-sz-302kodo.bilivideo.com` 和 `upos-sz-302ppio.bilivideo.com` 仍在 pcdn 中。

如果你用的是下表中的原订阅，请到对应的客户端页面复制新链接。使用 GeoSite 时，请改用表中的新分组名。

| 原订阅 | 新订阅 | 新 GeoSite 分组 | 覆盖范围 |
| :---: | :---: | :---: | :---: |
| Facebook Messenger | Facebook | `FACEBOOK` | Facebook 主站和 Messenger。Communication 仍只收录其中的 Messenger 域名 |
| Baidu Wenxin | Baidu AI | `BAIDU-AI` | 文心一言、ERNIE 和千帆国际接口 |
| Qwen Intl | Alibaba AI Intl | `ALIBABA-AI-INTL` | 通义千问与阿里云 Model Studio 的国际入口 |
| ByteDance AI Intl | ByteDance AI | `BYTEDANCE-AI` | 原国际服务、BytePlus ModelArk 和 Seed 共享入口 |

Tencent Hunyuan 和 Kling AI 沿用原链接，匹配范围有所扩大。混元新增国际和共享接口，可灵新增 `kling.ai`。Baidu AI 收录文心和千帆国际服务的入口。

AI Intl 完整收录 Alibaba AI Intl、Tencent Hunyuan、ByteDance AI、Baidu AI 和 Kling AI。如果这五个平台和其他 AI 服务使用同一条线路，订阅 AI Intl 即可。它也会匹配混元国内接口、Seed、文心和可灵的共享入口。

在 Quantumult X 中，AI Intl 默认使用 `proxy`。要让混元国内接口或文心一言直连，请将 Tencent Hunyuan 或 Baidu AI 放在 AI Intl 前，不设置 `force-policy`。Baidu AI 仅对 `wenxin.baidu.com` 及其子域使用 `direct`。

## 各客户端收录了多少条规则

| 集合 | 客户端 | 域名条数 | 主订阅总条数 | 未收录原式 |
| :---: | :---: | :---: | :---: | :---: |
| pcdn | Mihomo | 182 | 272 | 0 |
| pcdn | Stash | 182 | 272 | 0 |
| pcdn | Surge | 182 | 331 | 0 |
| pcdn | Loon | 182 | 331 | 0 |
| pcdn | Quantumult X | 182 | 272 | 1 |
| pcdn | Egern | 182 | 272 | 0 |
| pcdn | Shadowrocket | 182 | 272 | 1 |
| pcdn | sing-box | 182 | 272 | 0 |
| Ads | Mihomo | 4,495 | 4,500 | 0 |
| Ads | Stash | 4,495 | 4,500 | 0 |
| Ads | Surge | 4,495 | 4,499 | 1 |
| Ads | Loon | 4,495 | 4,499 | 1 |
| Ads | Quantumult X | 4,495 | 4,499 | 1 |
| Ads | Egern | 4,495 | 4,500 | 0 |
| Ads | Shadowrocket | 4,495 | 4,499 | 1 |
| Ads | sing-box | 4,495 | 4,500 | 0 |
| Trackers | Mihomo | 1,362 | 1,362 | 0 |
| Trackers | Stash | 1,362 | 1,362 | 0 |
| Trackers | Surge | 1,362 | 1,362 | 0 |
| Trackers | Loon | 1,362 | 1,362 | 0 |
| Trackers | Quantumult X | 1,362 | 1,362 | 0 |
| Trackers | Egern | 1,362 | 1,362 | 0 |
| Trackers | Shadowrocket | 1,362 | 1,362 | 0 |
| Trackers | sing-box | 1,362 | 1,362 | 0 |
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
| Privacy | Mihomo | 1,615 | 1,615 | 0 |
| Privacy | Stash | 1,615 | 1,615 | 0 |
| Privacy | Surge | 1,615 | 1,615 | 0 |
| Privacy | Loon | 1,615 | 1,615 | 0 |
| Privacy | Quantumult X | 1,615 | 1,615 | 0 |
| Privacy | Egern | 1,615 | 1,615 | 0 |
| Privacy | Shadowrocket | 1,615 | 1,615 | 0 |
| Privacy | sing-box | 1,615 | 1,615 | 0 |

## 各客户端订阅中略过的原式

下列原式来自 [pcdn](../.ruleset/pcdn.txt) 和 [Ads](../.ruleset/Ads.txt)。本仓库在对应客户端的订阅中略过这些规则，避免用更宽的关键词误拦其他域名。

<details>
<summary>pcdn · Quantumult X：1 条</summary>

```text
DOMAIN-REGEX,trk-([0-9\-]+)\.douyucdn\.cn
```

</details>

<details>
<summary>pcdn · Shadowrocket：1 条</summary>

```text
DOMAIN-REGEX,trk-([0-9\-]+)\.douyucdn\.cn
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

**Business Allow** 收录用户指定的业务必需域名，涵盖广告主后台、支付、登录等服务。即使不启用 **Business Allow**，**Ads** 也不会拦截名单覆盖的域名及其子域。如需单独分流，可启用这份名单，按业务需要选择直连或代理。

有证据表明主机用于正常业务时，保留该主机的普通分流规则。仅凭地域或品牌名单不能撤销拦截。在 Ads、pcdn、Privacy 等订阅中，凡是命中该主机的拦截规则都整条移除，包括精确域名、域名后缀、关键词、通配符和正则表达式。未命中受保护主机的独立子域拦截规则仍然保留。

例如，若已确认 `login.example.com` 用于登录，就移除会拦截它的整条 `DOMAIN-SUFFIX,example.com` 规则。单独拦截 `ads.example.com` 的规则仍然生效。

每个拦截集合单独去重。将拦截规则放在平台、品牌和直连规则前，让独立的子域拦截先于普通父域规则生效。

客户端按配置中的先后顺序匹配。需要单独分流的产品或地区细则应排在品牌前，例如先匹配 Apple CN 和 APNs，再匹配 Apple。域名规则无法区分同一主机上的不同网页路径。

DNS CN 和 DNS Intl 分别匹配国内和国际解析器。DoH 和 DoT 匹配已知的加密解析服务，HTTPDNS 用于拦截应用内置的解析服务。详见 [DNS 设置](../DNS/README.md)。

[PCDN 报告](../.ruleset/pcdn-report.json) · [Ads 报告](../.ruleset/ads-report.json) · [Telemetry 报告](../.ruleset/telemetry-report.json)
