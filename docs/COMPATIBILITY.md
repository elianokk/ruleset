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

使用本仓库的广告拦截规则时，Mihomo 请选用 [Ads.yaml](https://raw.githubusercontent.com/elianokk/ruleset/main/Mihomo/Ads.yaml) 并设置 `behavior: classical`，Loon 请选用 [Ads.lsr](https://raw.githubusercontent.com/elianokk/ruleset/main/Loon/Ads.lsr)。

## 订阅迁移

B 站的普通视频节点（如 `cn-gddg-cm-01-02.bilivideo.com`）已移出 **pcdn**。`mcdn.bilivideo.com` 及其子域仍由 **pcdn** 拦截。自行搭配订阅时，请同时启用本仓库的 **Ads**，继续拦截 `data.bilibili.com` 和 `dataflow.biliapi.com` 两个上报地址。

这两条 Ads 规则只匹配上报地址本身。`upos-sz-302kodo.bilivideo.com` 和 `upos-sz-302ppio.bilivideo.com` 仍在 pcdn 中。

如果你用的是下表中的原订阅，请到对应的客户端页面复制新链接。使用 GeoSite 时，请改用表中的新分组名。

| 原订阅 | 新订阅 | 新 GeoSite 分组 | 覆盖范围 |
| :---: | :---: | :---: | :---: |
| 香港单家银行（含 CITIC Bank International 与 CMB Wing Lung） | Banks HK | `BANKS-HK` | 已核实的香港银行入口，含跨地区银行的香港业务 |
| 美国单家银行（含 Varo Bank） | Banks US | `BANKS-US` | 原 12 份订阅及核实过的美国业务入口 |
| BNU MO | Banks MO | `BANKS-MO` | 已核实的澳门银行入口，含跨地区银行的澳门业务 |
| Facebook Messenger | Facebook | `FACEBOOK` | Facebook 主站和 Messenger。Communication 仍只收录其中的 Messenger 域名 |
| Baidu Wenxin | Baidu AI | `BAIDU-AI` | 文心助手、ERNIE 和千帆国际接口 |
| Qwen Intl | Alibaba AI Intl | `ALIBABA-AI-INTL` | 通义千问与阿里云 Model Studio 的国际入口 |
| ByteDance AI Intl | ByteDance AI | `BYTEDANCE-AI` | 原国际服务、BytePlus ModelArk 和 Seed 共享入口 |

Tencent Hunyuan 和 Kling AI 沿用原链接。混元新增国际和共享接口，可灵新增 `kling.ai`。

## YouTube 和百度 AI 怎么分流

已经用 **China** 或 **China-Native** 直连国内服务，就不用再订阅 **AI**。这两份规则都覆盖 **AI** 里的全部域名。想给国内 AI 单独选线路，把 **AI** 放在品牌和直连规则前面。

| 国内 AI 怎么走 | 订阅顺序（从上到下） | 文心助手 `wenxin.baidu.com` | ERNIE 官网 `ernie.baidu.com` |
| :---: | :---: | :---: | :---: |
| 统一直连 | YouTube → AI Intl → China | China | China |
| 单独选线路 | YouTube → AI → AI Intl → China | AI | China |

如果还订阅了 Google 或 Media Intl，把 YouTube 放在它们前面。

两种排法都不用另订 Baidu AI 或 Baidu。如果先匹配 Baidu AI 或 Baidu，并给整份订阅指定同一策略，文心助手和千帆国际接口就会走同一条线路。

Gemini 加载 YouTube 资源时，防火墙需要放行下表中的三个 YouTube 域名，详见 Google 的[Gemini 应用防火墙设置](https://knowledge.workspace.google.com/admin/generative-ai/gemini-app/gemini-app-firewall-settings?hl=zh-cn)。这些请求可以走 YouTube 的线路，无需和 Gemini 共用出口。

AI 只匹配清单里的完整域名。比如 `wenxin.baidu.com` 匹配 AI，它的子域则可由 Baidu AI 的后缀规则匹配。

| 域名或用途 | 可匹配的订阅 |
| :---: | :---: |
| `www.youtube.com`、`i.ytimg.com`、`yt3.ggpht.com`（YouTube 资源） | YouTube、Google、Media Intl |
| `wenxin.baidu.com`、`chat.baidu.com`、`yiyan.baidu.com` | AI、Baidu AI、Baidu、China-Native、China |
| `wenxiaoyan.com`、`www.wenxiaoyan.com`、`xiaoyan.baidu.com`、`yiyanapp.baidu.com`、`prompt.baidu.com`、`agi.baidu.com` | AI、Baidu AI、Baidu、China-Native、China |
| `wenxin.baidu.com` 的子域、`ernie.baidu.com` | Baidu AI、Baidu、China-Native、China |
| `qianfan.baidubce.com`（千帆国内 API） | AI、Baidu Qianfan、Baidu、China-Native、China |
| `qianfan.cloud.baidu.com`、`appbuilder.cloud.baidu.com`、`qianfanmarket.baidu.com` | AI、Baidu Qianfan、Baidu、China-Native、China |
| `api.dumate.cn`（百度搭子 API） | AI、Baidu DuMate、Baidu、China-Native、China |
| `unit.bj.baidubce.com`、`unit.su.baidubce.com`、`unit.gz.baidubce.com`（UNIT 区域接口） | AI、Baidu、China-Native、China |
| `api.baiduqianfan.ai`（千帆国际 API） | AI Intl、Baidu AI、Baidu |
| `yiyanstatic.cdn.bcebos.com`（文心创作者平台与 ERNIE 共用的静态资源） | Baidu AI、Baidu |
| `ernie-blog.cdn.bcebos.com`（ERNIE 博客资源） | AI Intl、Baidu AI |

混元大陆专用接口可用 AI、Tencent Hunyuan、China-Native 或 China 匹配。AI Intl 收录混元的境外和共用接口，以及 Seed、可灵的部分域名。

Quantumult X 示例默认用 China 直连国内服务，用 AI Intl 代理国际 AI 请求。YouTube 和 AI 两行默认关闭。取消注释后，YouTube 用 `proxy`，AI 用 `direct`。要换线路，把 `force-policy` 改成本机的策略名。

示例把 Baidu AI 和 Tencent Hunyuan 放在 AI 前面。启用 Baidu AI 后，文心助手直连，ERNIE 官网和千帆国际接口走代理。启用 Tencent Hunyuan 后，混元大陆专用接口直连，境外和共用接口走代理。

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
| Ads | Mihomo | 4,488 | 4,493 | 0 |
| Ads | Stash | 4,488 | 4,493 | 0 |
| Ads | Surge | 4,488 | 4,492 | 1 |
| Ads | Loon | 4,488 | 4,492 | 1 |
| Ads | Quantumult X | 4,488 | 4,492 | 1 |
| Ads | Egern | 4,488 | 4,493 | 0 |
| Ads | Shadowrocket | 4,488 | 4,492 | 1 |
| Ads | sing-box | 4,488 | 4,493 | 0 |
| Trackers | Mihomo | 1,360 | 1,360 | 0 |
| Trackers | Stash | 1,360 | 1,360 | 0 |
| Trackers | Surge | 1,360 | 1,360 | 0 |
| Trackers | Loon | 1,360 | 1,360 | 0 |
| Trackers | Quantumult X | 1,360 | 1,360 | 0 |
| Trackers | Egern | 1,360 | 1,360 | 0 |
| Trackers | Shadowrocket | 1,360 | 1,360 | 0 |
| Trackers | sing-box | 1,360 | 1,360 | 0 |
| Analytics | Mihomo | 56 | 56 | 0 |
| Analytics | Stash | 56 | 56 | 0 |
| Analytics | Surge | 56 | 56 | 0 |
| Analytics | Loon | 56 | 56 | 0 |
| Analytics | Quantumult X | 56 | 56 | 0 |
| Analytics | Egern | 56 | 56 | 0 |
| Analytics | Shadowrocket | 56 | 56 | 0 |
| Analytics | sing-box | 56 | 56 | 0 |
| Telemetry | Mihomo | 247 | 247 | 0 |
| Telemetry | Stash | 247 | 247 | 0 |
| Telemetry | Surge | 247 | 247 | 0 |
| Telemetry | Loon | 247 | 247 | 0 |
| Telemetry | Quantumult X | 247 | 247 | 0 |
| Telemetry | Egern | 247 | 247 | 0 |
| Telemetry | Shadowrocket | 247 | 247 | 0 |
| Telemetry | sing-box | 247 | 247 | 0 |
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
| Privacy | Mihomo | 1,611 | 1,611 | 0 |
| Privacy | Stash | 1,611 | 1,611 | 0 |
| Privacy | Surge | 1,611 | 1,611 | 0 |
| Privacy | Loon | 1,611 | 1,611 | 0 |
| Privacy | Quantumult X | 1,611 | 1,611 | 0 |
| Privacy | Egern | 1,611 | 1,611 | 0 |
| Privacy | Shadowrocket | 1,611 | 1,611 | 0 |
| Privacy | sing-box | 1,611 | 1,611 | 0 |

## 各客户端订阅中略过的原式

下列原式来自 pcdn 和 Ads。本仓库在对应客户端的订阅中略过这些规则，避免用更宽的关键词误拦其他域名。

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

[查看规则来源](SOURCES.md)
