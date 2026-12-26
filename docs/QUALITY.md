# 规则质量报告

[返回首页](../README.md) · [构建流程](PIPELINE.md) · [逐项结果](../.ruleset/quality-report.json)

本次核对 8 款客户端的 1,999 份订阅。65 个品牌涵盖登记的 148 项关联产品和区域细则。检查范围包括域名、IPv4 和 IPv6 网段。

## 哪条规则先匹配

八类汇总之间有 23 处域名重叠，与两份直连规则另有 32 处重叠。下表按[订阅示例](../Quantumult-X/订阅示例.conf)中启用的顺序核对。示例用 `China` 覆盖 `China-Native`。

| 订阅 | 同时匹配 | 优先匹配 | 重叠数 |
| :--- | :--- | :--- | ---: |
| AI Intl | China-Native | AI Intl | 15 |
| AI Intl | Foreign Direct | AI Intl | 2 |
| AI Intl | Media Intl | AI Intl | 3 |
| AI Intl | Social Intl | AI Intl | 5 |
| Banks | China-Native | Banks | 1 |
| Games Intl | Media Intl | Games Intl | 5 |
| Games Intl | News-Intl | Games Intl | 1 |
| Media Intl | China-Native | Media Intl | 1 |
| Media Intl | Foreign Direct | Foreign Direct | 6 |
| Media Intl | News-Intl | Media Intl | 6 |
| Media Intl | Social Intl | Media Intl | 2 |
| News-Intl | Social Intl | News-Intl | 1 |
| Social Intl | China-Native | Social Intl | 7 |

例如，`iosapps.itunes.apple.com` 同时匹配外企中国区和媒体规则。示例先匹配 `Foreign Direct`，下载走直连。把 `Media Intl` 放在前面，下载就会走媒体线路。

普通分流订阅之间的重叠命中会保留在每一份适用订阅中；此表只决定首匹配优先级。先移除命中已核实正常服务的拦截规则。仅有品牌或地域收录的域名仍须避开拦截规则。
每处重叠都须有[审核记录](../.ruleset/registry/overlap-policy.json)。精确域名和后缀分别核对。发现未登记的重叠或示例顺序不符时，发布会停止。

## 放行与误拦

- 已从 Ads 排除 Business Allow 的 28 个业务后缀，分别检查原域名、一级和二级子域名。无需启用可选的业务分流名单即可避开 Ads 拦截。
- Google 官方 Gemini 防火墙清单的 34 个主机都在 Google AI、Google 和 AI Intl 中。
- 使用 2196 个正常业务样本检查 9 份拦截规则，均未命中。测试包含关键词和正则表达式，未实际登录或交易。
- 301 组分流测试核对产品、品牌、业务汇总和直连的匹配顺序。例如，多邻国考试中国站 `englishtest.duolingo.cn` 走外企直连，国际站 `englishtest.duolingo.com` 保留在 Duolingo。
- 示例中的拦截规则先匹配 9 个统计和追踪主机。例如，`metrics.icloud.com` 命中 Ads，`icloud.com` 仍可正常匹配 iCloud。
- 单独核对共享托管平台上的 22 个业务主机。把整个平台的后缀加入订阅会中止发布。

## 本次发布的变化

[订阅变更明细](../.ruleset/publication-changes.json)与上一次完整发布对比。域名和 IP 分别计数，条数相同但内容不同的替换也会列出。

## 新品牌收录范围

Kakao 的共享登录和 API 归品牌总订阅。KakaoTalk 通用链接归社交，银行、支付、游戏和音乐分别归入对应汇总。Intuit 收录 QuickBooks 接口、TurboTax 和 Mailchimp 等服务。Pearson 和 Acer 各有一份中国区细则。

[品牌审核记录](../.ruleset/registry/brand-reviews.json)涵盖 16 个品牌。原有目录收录 96 个后缀。另从 298 条上游记录中核实了 323 个具体主机。9 条沿用原有主机范围，1 条已有后缀覆盖，12 条排除。

另有 **891 条**缺少依据，暂缓收录。[对照审核记录](../.ruleset/brand-coverage.json)，上游新增 7 条，变更 0 条，移除 0 条。只有来源、归属、匹配范围或属性变化时，已登记的记录才会重新进入复核清单。

`Volvo CN` 和 `Bridgestone CN` 分别匹配 `www.volvotrucks.com.cn` 和 `www.bridgestone.com.cn`。两站均归入对应的品牌总订阅、`Foreign Direct` 和 `China`。

罗技和 BMW 的中国站分别归入 `Logitech CN`、`BMW CN`。`Razer CN` 只匹配 `cn.razerzone.com`。全球站也在使用 `assets2.razerzone.com`，这个主机仍按品牌分流。`MINI` 可在 `BMW` 前单独指定线路。

`Zotero` 同时收录在 `Academic`。`Khan Academy` 对托管在 Amazon S3 的课程音频只匹配具体主机。`Udemy` 收录 `udemy.com` 和 `udemycdn.com`，`udemylabs.com` 的用途待核实。

## 待复核域名

按[逐组登记资料](../.ruleset/registry/registration-evidence.json)核对至 2026-12-25，已有 208 个域名按注册主体确认现有服务归属，列在 `registered_services`。这项确认只适用于登记的来源、属性、后缀和订阅组合。单凭注册信息不会新增产品、直连或业务放行。当前有 0 个域名因来源、属性或匹配范围改变需要重审。

下列订阅仍有名称候选待审，按订阅统计。补查到持有人后，登录或支付等用途仍需单独核对。Facebook 8 个、Instagram 1 个、PayPal 44 个。

[Meta 已停用 CrowdTangle](https://about.fb.com/news/2023/11/new-tools-to-support-independent-research/)。[Workplace 已于 2026 年 5 月 31 日关闭](https://about.fb.com/news/2021/10/workplace-fifth-birthday/)。`Facebook`、`Meta` 和 `Social Intl` 已移除这两项服务的后缀。[Google 宣布停用 iGoogle](https://blog.google/company-news/inside-google/company-announcements/spring-cleaning-in-summer/)和[消费者版 Google+](https://blog.google/technology/safety-security/expediting-changes-google-plus/)。`igoogle.com` 保持原有范围，继续复核。Google+ 只保留跳转到 Google Workspace 公告的 `googleplus.com` 和 `www.googleplus.com` 两个精确入口，其他子域不再随父域归入 `Google`。

[GitHub 支持邮件](https://docs.github.com/en/support/learning-about-github-support/about-github-support)使用 `githubsupport.com`，[iCloud 邮件](https://support.apple.com/en-us/118230)仍支持 `me.com`。

[分类时暂缓](../.ruleset/quality-held.json) 45 条来源记录。[大陆补充清单](../region-conflicts.json)另有 173 个域名暂缓加入本土直连，其中 0 个因名称需要核实。

人工复核清单暂时跳过 fastoo 当前快照中的同名域名。区域冲突和拦截规则仍照常核对。目前有 85 个域名因近似拼写、账户或服务名称、历史产品等原因待核对。其中 8 个见于 Facebook。名称相似只能作为复核线索。

本次风险门禁识别 85 条候选，较上次发布新增 0 条。新增或范围变化的候选不会自动进入发布结果，须先完成来源、用途和匹配范围复核。

[Apple 网络说明](https://support.apple.com/en-us/101555)列出了账户认证、iCloud 和中国区服务的地址。`iCloud` 移出 43 个用途未明的后缀，`Apple Account` 移出 11 个。这些后缀保留在 `Apple`，详见 `apple_brand_only`。其中 7 个仍缺主体或用途证据，且未计入前面的名称复核数，另列在 `icloud_usage_review`。

`iCloud` 覆盖 CloudKit、Live Photos、iWork 和相关 DNS。CloudKit 也用于 macOS 应用公证。`Apple Account` 只匹配五个登录主机。中国区 iCloud 仍归 `Apple CN`，共用下载域名 `cdn-apple.com` 继续单独分流。

## IP 网段交叉

`China-Native` 和 `China` 都保留了来源清单的 4,111 段 IPv4 和 1,293 段 IPv6。本次另外补入 2 段经地域核验且尚未覆盖的地址，详见[补充依据](../.ruleset/registry/china-cidr-additions.json)。`China` 等于 `China-Native` 与 `Foreign Direct` 的并集。

39 份订阅含有 IP，共有 66 对订阅的地址范围相交。其中 5 对按继承关系核准，其余按[登记的用途和服务范围](../.ruleset/registry/ip-overlap-policy.json)核对。

下表列出与 China-Native 网段相交的其他订阅，汇总规则 China 除外。

| 另一份订阅 | IPv4 交集 | IPv6 交集 | 示例 |
| :--- | ---: | ---: | :--- |
| Apple | 6 | 0 | `60.29.205.104/32` |
| Apple CN | 6 | 0 | `60.29.205.104/32` |
| Apple Pay | 6 | 0 | `60.29.205.104/32` |
| Communication | 10 | 0 | `101.36.167.0/24` |
| DNS CN | 5 | 4 | `119.29.29.29/32` |
| Foreign Direct | 6 | 0 | `60.29.205.104/32` |
| Tencent | 40 | 10 | `58.246.163.67/32` |
| WeChat | 40 | 10 | `58.246.163.67/32` |
| Zoom | 10 | 0 | `101.36.167.0/24` |

交集按合并相邻网段后的 CIDR 数量统计。相同地址可能出现在多行。如需把某项服务分到其他线路，请把它放在全国网段之前。[查看各订阅的 IP 覆盖](IP-COVERAGE.md)

## 上游分组还有哪些缺口

Loyalsoldier `202612252203` 中有 600 个分组在本仓库没有同名订阅或兼容映射。将每组规则与所有客户端订阅的并集比较，得到下表。

本次核对了 1,572 个上游分组，每组都记录了处理决定。其中 522 个分组的复核资料齐全，1,050 个仍需补充来源、匹配范围或官方用途等证据。现有订阅即使覆盖了全部上游规则，也不能据此确认这些地址的官方用途。

另按发布决定统计，205 个分组暂缓发布，其中 0 个尚未登记官方用途证据。[查看上游分组逐项台账](../.ruleset/registry/upstream-group-review.json)。

| 覆盖情况 | 分组数 |
| :--- | ---: |
| 全部覆盖 | 159 |
| 部分覆盖 | 109 |
| 仅覆盖更小范围 | 22 |
| 仅放行或拦截规则匹配部分主机 | 12 |
| 未覆盖 | 298 |
| 空分组 | 0 |

其中 1,696 条记录只在拦截规则中匹配，按上游分组分别计数。表中“仅覆盖更小范围”表示业务或直连规则只匹配部分主机。仅放行或拦截的主机另计。逐项结果中的 `routed` 只统计被业务和直连订阅完整匹配的上游记录。关键词和正则只比较同类型的原文。[查看 GeoSite 差异](../Geo/DIFFERENCES.md)

另有 966 个同名分组。逐组对照对应订阅，完整覆盖 754 组，部分覆盖 173 组，仅覆盖更小范围 39 组，未覆盖 0 组，空分组 0 个。详见 `upstream.same_name`。例如 `Heroku` 只收录选定的官网、控制台和资源主机，未收录整个 `herokuapp.com`。

同名分组共有 2,987 条差异。每条只计一次，按下表从上到下归类。同一域名在不同分组分别计数。`upstream.gaps` 列出分组和匹配方式，fastoo 只计数量。

| 差异原因 | 条数 |
| :--- | ---: |
| 关键词或正则，需单独比较 | 23 |
| fastoo 快照，跳过归属复核 | 208 |
| 已停用 | 4 |
| 业务放行名单 | 12 |
| 拦截规则已覆盖 | 220 |
| 直连规则已覆盖 | 191 |
| 其他业务订阅已覆盖 | 479 |
| 同名订阅只收录部分主机 | 419 |
| 共享托管平台 | 12 |
| 不同地区共用入口 | 3 |
| 品牌审核已排除 | 11 |
| 品牌审核暂缓收录 | 1,091 |
| 其他订阅只收录部分主机 | 73 |
| 其余待核实记录 | 241 |

按待核实记录数排序，优先检查`EBAY`（38 条）、`ALIBABA`（24 条）、`ALIYUN`（16 条）、`NINTENDO`（10 条）、`HEROKU`（9 条）。

同名分组的待查记录、正常业务主机、服务入口和补充网段的变动见[发布对比](../.ruleset/publication-changes.json)。对比范围包括订阅归属、匹配方式和资料链接。网站内容是否仍然有效，需要另行核实。

[PayPal Developer](https://developer.paypal.com/community/videos/watch/?videoId=GWqy2R-0sbY) 列出的收款技术支持入口为 `www.paypal-support.com`。`PayPal` 和 `Payments Intl` 只匹配该主机，不包含 `paypal-support.com` 裸域及其他子域。

`PayPal CN` 收录中国区入口，`paypalbeacon.com` 归入 `Telemetry` 和 `Privacy`。[Braintree 两个支付接口](https://developer.paypal.com/braintree/graphql/guides/making_api_calls/)按完整主机名收录在 `Braintree`、`PayPal` 和 `Payments Intl`。

`Air China Intl` 和 `Trip.com` 分别收录国航海外站和携程国际站。国内站沿用原有直连规则。`Ebay` 只补入[香港卖家中心](https://pages.ebay.com.hk/sellercenter/)列出的 `community.ebay.cn`。

`Tailscale` 保留官网、登录、控制和状态页。[不同网络共用 `ts.net`](https://tailscale.com/docs/concepts/tailnet-name)，订阅不匹配整个后缀。`EasyList` 只匹配网站和论坛，不会导入广告过滤列表。

渣打银行的[中国大陆站](https://www.sc.com/cn/)和[香港站](https://www.sc.com/hk/)都用 `www.sc.com`。域名规则无法区分这两个路径，因此 `Banks` 不收录整个 `sc.com`。`doubleclick.net` 下的不同主机分别用于广告和业务放行，不能用整段后缀替代。

V2Fly `2c22408bf551` · 全国网段 `59a496cc9dcc` · 最近一次[生命周期检查](../.ruleset/lifecycle-report.json) 2026-12-26
