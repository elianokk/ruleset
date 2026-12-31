# IP 覆盖表

[返回首页](../README.md) · [来源和筛选依据](IP-SOURCES.md)

每次发布时重新统计 IPv4 和 IPv6 地址及网段。“合并后”一列剔除了已被覆盖的子网，并合并了能用同一段 CIDR 表示的相邻网段，匹配范围不变。

IP 合计为 0 时，订阅仍可按域名等条件匹配。统计排除共享 CDN、租户网段和单次解析结果。各集合可能重叠，直接相加会重复计数。

放行和拦截按域名等条件生效。给共享 IP 设置整段放行或拒绝会影响无关业务。解析清单单列在末尾。

## 品牌（9/65 含 IP）

| 规则 | 域名 | IPv4 | IPv6 | IP 合计 | 合并后 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| [Google](../sing-box/Google.json) | 822 | 304 | 103 | 407 | 397 |
| [Apple](../sing-box/Apple.json) | 1,430 | 30 | 7 | 37 | 10 |
| [Amazon](../sing-box/Amazon.json) | 241 | 1 | 1 | 2 | 2 |
| [Microsoft](../sing-box/Microsoft.json) | 644 | 132 | 58 | 190 | 151 |
| [Meta](../sing-box/Meta.json) | 551 | 0 | 0 | 0 | 0 |
| [Sony](../sing-box/Sony.json) | 120 | 0 | 0 | 0 | 0 |
| [Adobe](../sing-box/Adobe.json) | 119 | 0 | 0 | 0 | 0 |
| [Mozilla](../sing-box/Mozilla.json) | 67 | 0 | 0 | 0 | 0 |
| [Atlassian](../sing-box/Atlassian.json) | 10 | 22 | 4 | 26 | 10 |
| [Cisco](../sing-box/Cisco.json) | 121 | 34 | 3 | 37 | 37 |
| [Oracle](../sing-box/Oracle.json) | 17 | 0 | 0 | 0 | 0 |
| [IBM](../sing-box/IBM.json) | 20 | 0 | 0 | 0 | 0 |
| [Broadcom](../sing-box/Broadcom.json) | 105 | 0 | 0 | 0 | 0 |
| [Samsung](../sing-box/Samsung.json) | 25 | 0 | 0 | 0 | 0 |
| [Intel](../sing-box/Intel.json) | 287 | 0 | 0 | 0 | 0 |
| [NVIDIA](../sing-box/NVIDIA.json) | 62 | 0 | 0 | 0 | 0 |
| [AMD](../sing-box/AMD.json) | 5 | 0 | 0 | 0 | 0 |
| [Dell](../sing-box/Dell.json) | 209 | 0 | 0 | 0 | 0 |
| [HP](../sing-box/HP.json) | 158 | 0 | 0 | 0 | 0 |
| [Tesla](../sing-box/Tesla.json) | 11 | 0 | 0 | 0 | 0 |
| [Canon](../sing-box/Canon.json) | 71 | 0 | 0 | 0 | 0 |
| [ASUS](../sing-box/ASUS.json) | 4 | 0 | 0 | 0 | 0 |
| [LG](../sing-box/LG.json) | 10 | 0 | 0 | 0 | 0 |
| [Qualcomm](../sing-box/Qualcomm.json) | 49 | 0 | 0 | 0 | 0 |
| [Synology](../sing-box/Synology.json) | 20 | 0 | 0 | 0 | 0 |
| [QNAP](../sing-box/QNAP.json) | 8 | 0 | 0 | 0 | 0 |
| [Cloudflare](../sing-box/Cloudflare.json) | 70 | 2 | 2 | 4 | 4 |
| [Zoom](../sing-box/Zoom.json) | 3 | 50 | 3 | 53 | 53 |
| [Notion](../sing-box/Notion.json) | 7 | 0 | 0 | 0 | 0 |
| [Zoho](../sing-box/Zoho.json) | 13 | 0 | 0 | 0 | 0 |
| [Salesforce](../sing-box/Salesforce.json) | 41 | 0 | 0 | 0 | 0 |
| [Autodesk](../sing-box/Autodesk.json) | 558 | 0 | 0 | 0 | 0 |
| [DigitalOcean](../sing-box/DigitalOcean.json) | 6 | 0 | 0 | 0 | 0 |
| [Vultr](../sing-box/Vultr.json) | 1 | 0 | 0 | 0 | 0 |
| [Hetzner](../sing-box/Hetzner.json) | 14 | 0 | 0 | 0 | 0 |
| [Akamai](../sing-box/Akamai.json) | 80 | 0 | 0 | 0 | 0 |
| [Fastly](../sing-box/Fastly.json) | 8 | 0 | 0 | 0 | 0 |
| [Yahoo](../sing-box/Yahoo.json) | 170 | 0 | 0 | 0 | 0 |
| [SpaceX](../sing-box/SpaceX.json) | 2 | 0 | 0 | 0 | 0 |
| [Figma](../sing-box/Figma.json) | 1 | 0 | 0 | 0 | 0 |
| [Evernote](../sing-box/Evernote.json) | 1 | 0 | 0 | 0 | 0 |
| [Coursera](../sing-box/Coursera.json) | 4 | 0 | 0 | 0 | 0 |
| [edX](../sing-box/edX.json) | 2 | 0 | 0 | 0 | 0 |
| [Duolingo](../sing-box/Duolingo.json) | 2 | 0 | 0 | 0 | 0 |
| [Mapbox](../sing-box/Mapbox.json) | 2 | 0 | 0 | 0 | 0 |
| [CloudConvert](../sing-box/CloudConvert.json) | 1 | 0 | 0 | 0 | 0 |
| [Kakao](../sing-box/Kakao.json) | 27 | 16 | 0 | 16 | 16 |
| [Intuit](../sing-box/Intuit.json) | 9 | 0 | 0 | 0 | 0 |
| [Pearson](../sing-box/Pearson.json) | 45 | 0 | 0 | 0 | 0 |
| [Acer](../sing-box/Acer.json) | 3 | 0 | 0 | 0 | 0 |
| [Logitech](../sing-box/Logitech.json) | 6 | 0 | 0 | 0 | 0 |
| [Razer](../sing-box/Razer.json) | 4 | 0 | 0 | 0 | 0 |
| [Zotero](../sing-box/Zotero.json) | 1 | 0 | 0 | 0 | 0 |
| [Khan Academy](../sing-box/Khan%20Academy.json) | 4 | 0 | 0 | 0 | 0 |
| [Udemy](../sing-box/Udemy.json) | 2 | 0 | 0 | 0 | 0 |
| [Blender](../sing-box/Blender.json) | 1 | 0 | 0 | 0 | 0 |
| [Zscaler](../sing-box/Zscaler.json) | 7 | 0 | 0 | 0 | 0 |
| [BMW](../sing-box/BMW.json) | 147 | 0 | 0 | 0 | 0 |
| [Volvo](../sing-box/Volvo.json) | 114 | 0 | 0 | 0 | 0 |
| [Bridgestone](../sing-box/Bridgestone.json) | 57 | 0 | 0 | 0 | 0 |
| [Vercel](../sing-box/Vercel.json) | 12 | 0 | 0 | 0 | 0 |
| [Zendesk](../sing-box/Zendesk.json) | 7 | 0 | 0 | 0 | 0 |
| [Disney](../sing-box/Disney.json) | 221 | 0 | 0 | 0 | 0 |
| [McDonalds](../sing-box/McDonalds.json) | 43 | 0 | 0 | 0 | 0 |
| [Starbucks](../sing-box/Starbucks.json) | 67 | 0 | 0 | 0 | 0 |

## 八类汇总（3/8 含 IP）

| 规则 | 域名 | IPv4 | IPv6 | IP 合计 | 合并后 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| [AI Intl](../sing-box/AI%20Intl.json) | 420 | 2 | 1 | 3 | 3 |
| [Games Intl](../sing-box/Games%20Intl.json) | 946 | 0 | 0 | 0 | 0 |
| [News-Intl](../sing-box/News-Intl.json) | 1,488 | 0 | 0 | 0 | 0 |
| [Media Intl](../sing-box/Media%20Intl.json) | 1,015 | 0 | 0 | 0 | 0 |
| [Social Intl](../sing-box/Social%20Intl.json) | 854 | 11 | 5 | 16 | 13 |
| [Payments Intl](../sing-box/Payments%20Intl.json) | 704 | 191 | 0 | 191 | 159 |
| [Crypto](../sing-box/Crypto.json) | 316 | 0 | 0 | 0 | 0 |
| [Banks](../sing-box/Banks.json) | 851 | 0 | 0 | 0 | 0 |

## 业务用途（3/25 含 IP）

DoH 的 IP 覆盖见[网络服务与 DNS](#network)。

| 规则 | 域名 | IPv4 | IPv6 | IP 合计 | 合并后 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| [Developer](../sing-box/Developer.json) | 815 | 104 | 1 | 105 | 74 |
| [E-commerce](../sing-box/E-commerce.json) | 1,308 | 0 | 0 | 0 | 0 |
| [Academic](../sing-box/Academic.json) | 482 | 0 | 0 | 0 | 0 |
| [Cloud Storage](../sing-box/Cloud%20Storage.json) | 59 | 0 | 0 | 0 | 0 |
| [Communication](../sing-box/Communication.json) | 187 | 98 | 21 | 119 | 116 |
| [Password Managers](../sing-box/Password%20Managers.json) | 32 | 0 | 0 | 0 | 0 |
| [Speedtest](../sing-box/Speedtest.json) | 308 | 0 | 0 | 0 | 0 |
| [IP Check](../sing-box/IP%20Check.json) | 1,650 | 0 | 0 | 0 | 0 |
| [Remote Control](../sing-box/Remote%20Control.json) | 7 | 0 | 0 | 0 | 0 |
| [Browsers](../sing-box/Browsers.json) | 37 | 0 | 0 | 0 | 0 |
| [Forums](../sing-box/Forums.json) | 116 | 0 | 0 | 0 | 0 |
| [Game Downloads](../sing-box/Game%20Downloads.json) | 467 | 0 | 0 | 0 | 0 |
| [Android Downloads](../sing-box/Android%20Downloads.json) | 12 | 0 | 0 | 0 | 0 |
| [Web Archive](../sing-box/Web%20Archive.json) | 18 | 0 | 0 | 0 | 0 |
| [Containers](../sing-box/Containers.json) | 9 | 0 | 0 | 0 | 0 |
| [Tech Media](../sing-box/Tech%20Media.json) | 31 | 0 | 0 | 0 | 0 |
| [Finance](../sing-box/Finance.json) | 1,225 | 162 | 0 | 162 | 130 |
| [Antivirus](../sing-box/Antivirus.json) | 69 | 0 | 0 | 0 | 0 |
| [DDNS](../sing-box/DDNS.json) | 111 | 0 | 0 | 0 | 0 |
| [VoIP](../sing-box/VoIP.json) | 3 | 0 | 0 | 0 | 0 |
| [Emby](../sing-box/Emby.json) | 83 | 0 | 0 | 0 | 0 |
| [Certificates](../sing-box/Certificates.json) | 227 | 0 | 0 | 0 | 0 |
| [CDN](../sing-box/CDN.json) | 159 | 0 | 0 | 0 | 0 |
| [NTP](../sing-box/NTP.json) | 90 | 0 | 0 | 0 | 0 |
| [Organizations](../sing-box/Organizations.json) | 137 | 0 | 0 | 0 | 0 |

## 放行与拦截（0/10 含 IP）

| 规则 | 域名 | IPv4 | IPv6 | IP 合计 | 合并后 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| [Business Allow](../sing-box/Business%20Allow.json) | 28 | 0 | 0 | 0 | 0 |
| [pcdn](../sing-box/pcdn.json) | 182 | 0 | 0 | 0 | 0 |
| [Ads](../sing-box/Ads.json) | 4,488 | 0 | 0 | 0 | 0 |
| [Trackers](../sing-box/Trackers.json) | 1,360 | 0 | 0 | 0 | 0 |
| [Analytics](../sing-box/Analytics.json) | 56 | 0 | 0 | 0 | 0 |
| [Telemetry](../sing-box/Telemetry.json) | 247 | 0 | 0 | 0 | 0 |
| [WinSpy](../sing-box/WinSpy.json) | 7 | 0 | 0 | 0 | 0 |
| [HTTPDNS](../sing-box/HTTPDNS.json) | 47 | 0 | 0 | 0 | 0 |
| [Hijacking](../sing-box/Hijacking.json) | 2 | 0 | 0 | 0 | 0 |
| [Privacy](../sing-box/Privacy.json) | 1,611 | 0 | 0 | 0 | 0 |

## 直连（3/3 含 IP）

| 规则 | 域名 | IPv4 | IPv6 | IP 合计 | 合并后 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| [China](../sing-box/China.json) | 48,611 | 4,157 | 1,320 | 5,477 | 5,411 |
| [China-Native](../sing-box/China-Native.json) | 48,135 | 4,151 | 1,320 | 5,471 | 5,411 |
| [Foreign Direct](../sing-box/Foreign%20Direct.json) | 478 | 6 | 0 | 6 | 6 |

<a name="network"></a>

## 网络服务与 DNS（6/8 含 IP）

| 规则 | 域名 | IPv4 | IPv6 | IP 合计 | 合并后 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| [APNs](../sing-box/APNs.json) | 4 | 5 | 4 | 9 | 9 |
| [LAN](../sing-box/LAN.json) | 124 | 14 | 4 | 18 | 18 |
| [PrivateTracker](../sing-box/PrivateTracker.json) | 322 | 0 | 0 | 0 | 0 |
| [STUN](../sing-box/STUN.json) | 359 | 0 | 0 | 0 | 0 |
| [DNS CN](../sing-box/DNS%20CN.json) | 10 | 5 | 4 | 9 | 9 |
| [DNS Intl](../sing-box/DNS%20Intl.json) | 118 | 12 | 12 | 24 | 23 |
| [DoH](../sing-box/DoH.json) | 118 | 9 | 6 | 15 | 15 |
| [DoT](../sing-box/DoT.json) | 6 | 9 | 6 | 15 | 15 |

## 其他含 IP 的服务细则（17/17 含 IP）

| 规则 | 域名 | IPv4 | IPv6 | IP 合计 | 合并后 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| [AWS](../sing-box/AWS.json) | 50 | 1 | 1 | 2 | 2 |
| [Adyen](../sing-box/Adyen.json) | 8 | 11 | 0 | 11 | 11 |
| [Anthropic](../sing-box/Anthropic.json) | 24 | 2 | 1 | 3 | 3 |
| [Apple CN](../sing-box/Apple%20CN.json) | 128 | 6 | 0 | 6 | 6 |
| [Apple News](../sing-box/Apple%20News.json) | 4 | 1 | 3 | 4 | 4 |
| [Apple Pay](../sing-box/Apple%20Pay.json) | 24 | 24 | 0 | 24 | 24 |
| [Apple Pay Intl](../sing-box/Apple%20Pay%20Intl.json) | 23 | 18 | 0 | 18 | 18 |
| [GitHub](../sing-box/GitHub.json) | 180 | 104 | 1 | 105 | 74 |
| [Google Meet](../sing-box/Google%20Meet.json) | 3 | 3 | 3 | 6 | 6 |
| [Google News](../sing-box/Google%20News.json) | 190 | 299 | 98 | 397 | 397 |
| [KakaoTalk](../sing-box/KakaoTalk.json) | 2 | 2 | 0 | 2 | 2 |
| [Microsoft Teams](../sing-box/Microsoft%20Teams.json) | 2 | 2 | 7 | 9 | 9 |
| [Stripe](../sing-box/Stripe.json) | 8 | 162 | 0 | 162 | 130 |
| [Telegram](../sing-box/Telegram.json) | 20 | 9 | 5 | 14 | 11 |
| [Tencent](../sing-box/Tencent.json) | 624 | 42 | 11 | 53 | 50 |
| [WeChat](../sing-box/WeChat.json) | 48 | 42 | 11 | 53 | 50 |
| [Webex](../sing-box/Webex.json) | 15 | 34 | 3 | 37 | 37 |

## DNS 解析策略

前三份清单按域名选择解析器。DNS Hijacking 中的 IP 只用于识别异常应答。

| 解析清单 | 条数 | 文件 |
| :---: | :---: | :---: |
| DNS Accelerate CN | 107,471 | [TXT](../DNS/DNS%20Accelerate%20CN.txt) · [JSON](../DNS/DNS%20Accelerate%20CN.json) · [MRS](../DNS/DNS%20Accelerate%20CN.mrs) · [SRS](../DNS/DNS%20Accelerate%20CN.srs) |
| Apple DNS CN | 161 | [TXT](../DNS/Apple%20DNS%20CN.txt) · [JSON](../DNS/Apple%20DNS%20CN.json) · [MRS](../DNS/Apple%20DNS%20CN.mrs) · [SRS](../DNS/Apple%20DNS%20CN.srs) |
| Google DNS CN | 70 | [TXT](../DNS/Google%20DNS%20CN.txt) · [JSON](../DNS/Google%20DNS%20CN.json) · [MRS](../DNS/Google%20DNS%20CN.mrs) · [SRS](../DNS/Google%20DNS%20CN.srs) |
| DNS Hijacking | 165 | [CONF](../DNS/DNS%20Hijacking.conf) |

## 覆盖范围

- 只直连大陆本土业务和全国 IPv4、IPv6 网段时，选 **China-Native**。还要直连外企中国区业务和国外厂商要求直连的服务时，选 **China**。**Foreign Direct** 可单独订阅。
- Apple 的品牌网段覆盖部分 APNs 和支付网关地址。单独分流时先放 APNs、Apple CN、Apple Pay，再放 Apple。Apple Pay 地址用于网站服务端访问生产网关。
- Payments Intl 排除 Apple Pay 中国区网关及其专用 IP。Apple Pay 保留全球和中国区网关。Adyen 网段来自官方服务清单。
- AI Intl 保留混元境外接口。混元大陆地区专用的腾讯云 API 由 Tencent Hunyuan 和大陆直连规则覆盖。混元共用接口和 ERNIE 历史博客主机按逐条审核结果保留。产品合并不自动赋予国内或共享成员国际分流资格。
- 如果 AI Intl 和 China 或 China-Native 都能匹配同一域名，排在前面的规则生效。要给某个平台单独选线路，请把该平台的细则放在汇总前。模型共用同一接口时，域名规则无法区分具体模型。
- HomeKit 仅覆盖可见的 `_hap._tcp.local` 发现名称。FaceTime 和 iMessage 的共享推送、身份服务和媒体流无法仅凭域名完全拆开。
- Google 的 IP 清单排除 Google Cloud 客户网段。Amazon 目前仅收录 AWS Chime 会议地址，Cloudflare 仅收录公共解析器地址。
- Kakao 使用[官方服务地址表](https://developers.kakao.com/docs/en/reference/firewall)中的单个 IPv4 地址。KakaoTalk 和 Social Intl 只收录其中用于聊天通用链接的地址。回调来源网段不参与分流。
- 上游正则单独记录在 品牌审计。两条 Google Play 规则已有品牌后缀覆盖。AWS DNS 的三条模式无法在所有客户端无损表达，未扩大为推测的根域名。
- 品牌与产品核对 检查每份已登记的细则是否包含在对应品牌内。未公开地址、动态分配和第三方托管服务可能无法按 IP 识别。
