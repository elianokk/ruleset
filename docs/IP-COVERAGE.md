# IP 覆盖表

[返回首页](../README.md) · [规则索引](../CATALOG.md) · [来源和筛选依据](IP-SOURCES.md)

每次发布按实际规则重新统计。IPv4 和 IPv6 包含单个地址和网段。「合并后」去掉已包含的子网，并合并可相邻归并的网段，匹配范围保持不变。

数量为 0 的订阅使用域名等条件匹配。共享 CDN、租户网段和一次解析结果不用于补齐地址。不同合集可能重叠，条数不能相加推算覆盖率。

放行和拦截按域名等条件生效。给共享 IP 设置整段放行或拒绝会影响无关业务。解析清单单列在末尾。

## 品牌（8/39 含 IP）

| 规则 | 域名 | IPv4 | IPv6 | IP 合计 | 合并后 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| [Google](../sing-box/Google.json) | 804 | 305 | 103 | 408 | 398 |
| [Apple](../sing-box/Apple.json) | 1,428 | 30 | 7 | 37 | 10 |
| [Amazon](../sing-box/Amazon.json) | 242 | 1 | 1 | 2 | 2 |
| [Microsoft](../sing-box/Microsoft.json) | 642 | 132 | 58 | 190 | 151 |
| [Meta](../sing-box/Meta.json) | 554 | 0 | 0 | 0 | 0 |
| [Sony](../sing-box/Sony.json) | 120 | 0 | 0 | 0 | 0 |
| [Adobe](../sing-box/Adobe.json) | 122 | 0 | 0 | 0 | 0 |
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
| [Fastly](../sing-box/Fastly.json) | 9 | 0 | 0 | 0 | 0 |
| [Yahoo](../sing-box/Yahoo.json) | 170 | 0 | 0 | 0 | 0 |
| [SpaceX](../sing-box/SpaceX.json) | 2 | 0 | 0 | 0 | 0 |

## 八类汇总（3/8 含 IP）

| 规则 | 域名 | IPv4 | IPv6 | IP 合计 | 合并后 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| [AI Intl](../sing-box/AI%20Intl.json) | 330 | 2 | 1 | 3 | 3 |
| [Games Intl](../sing-box/Games%20Intl.json) | 885 | 0 | 0 | 0 | 0 |
| [News-Intl](../sing-box/News-Intl.json) | 1,609 | 0 | 0 | 0 | 0 |
| [Media Intl](../sing-box/Media%20Intl.json) | 1,128 | 0 | 0 | 0 | 0 |
| [Social Intl](../sing-box/Social%20Intl.json) | 852 | 9 | 5 | 14 | 11 |
| [Payments Intl](../sing-box/Payments%20Intl.json) | 689 | 186 | 0 | 186 | 154 |
| [Crypto](../sing-box/Crypto.json) | 315 | 0 | 0 | 0 | 0 |
| [Banks](../sing-box/Banks.json) | 625 | 0 | 0 | 0 | 0 |

## 业务用途（4/26 含 IP）

| 规则 | 域名 | IPv4 | IPv6 | IP 合计 | 合并后 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| [Developer](../sing-box/Developer.json) | 659 | 104 | 1 | 105 | 74 |
| [E-commerce](../sing-box/E-commerce.json) | 1,200 | 0 | 0 | 0 | 0 |
| [Academic](../sing-box/Academic.json) | 464 | 0 | 0 | 0 | 0 |
| [Cloud Storage](../sing-box/Cloud%20Storage.json) | 58 | 0 | 0 | 0 | 0 |
| [Communication](../sing-box/Communication.json) | 184 | 98 | 21 | 119 | 116 |
| [Password Managers](../sing-box/Password%20Managers.json) | 32 | 0 | 0 | 0 | 0 |
| [Speedtest](../sing-box/Speedtest.json) | 308 | 0 | 0 | 0 | 0 |
| [IP Check](../sing-box/IP%20Check.json) | 1,648 | 0 | 0 | 0 | 0 |
| [Remote Control](../sing-box/Remote%20Control.json) | 7 | 0 | 0 | 0 | 0 |
| [Browsers](../sing-box/Browsers.json) | 37 | 0 | 0 | 0 | 0 |
| [Forums](../sing-box/Forums.json) | 112 | 0 | 0 | 0 | 0 |
| [Game Downloads](../sing-box/Game%20Downloads.json) | 467 | 0 | 0 | 0 | 0 |
| [Android Downloads](../sing-box/Android%20Downloads.json) | 11 | 0 | 0 | 0 | 0 |
| [Web Archive](../sing-box/Web%20Archive.json) | 18 | 0 | 0 | 0 | 0 |
| [Containers](../sing-box/Containers.json) | 9 | 0 | 0 | 0 | 0 |
| [Tech Media](../sing-box/Tech%20Media.json) | 25 | 0 | 0 | 0 | 0 |
| [Finance](../sing-box/Finance.json) | 650 | 162 | 0 | 162 | 130 |
| [Antivirus](../sing-box/Antivirus.json) | 67 | 0 | 0 | 0 | 0 |
| [DDNS](../sing-box/DDNS.json) | 111 | 0 | 0 | 0 | 0 |
| [VoIP](../sing-box/VoIP.json) | 7 | 0 | 0 | 0 | 0 |
| [Emby](../sing-box/Emby.json) | 83 | 0 | 0 | 0 | 0 |
| [Certificates](../sing-box/Certificates.json) | 227 | 0 | 0 | 0 | 0 |
| [CDN](../sing-box/CDN.json) | 160 | 0 | 0 | 0 | 0 |
| [DoH](../sing-box/DoH.json) | 118 | 6 | 6 | 12 | 12 |
| [NTP](../sing-box/NTP.json) | 90 | 0 | 0 | 0 | 0 |
| [Organizations](../sing-box/Organizations.json) | 122 | 0 | 0 | 0 | 0 |

## 放行与拦截（0/10 含 IP）

| 规则 | 域名 | IPv4 | IPv6 | IP 合计 | 合并后 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| [Business Allow](../sing-box/Business%20Allow.json) | 28 | 0 | 0 | 0 | 0 |
| [pcdn](../sing-box/pcdn.json) | 170 | 0 | 0 | 0 | 0 |
| [Ads](../sing-box/Ads.json) | 4,485 | 0 | 0 | 0 | 0 |
| [Trackers](../sing-box/Trackers.json) | 1,358 | 0 | 0 | 0 | 0 |
| [Analytics](../sing-box/Analytics.json) | 55 | 0 | 0 | 0 | 0 |
| [Telemetry](../sing-box/Telemetry.json) | 243 | 0 | 0 | 0 | 0 |
| [WinSpy](../sing-box/WinSpy.json) | 7 | 0 | 0 | 0 | 0 |
| [HTTPDNS](../sing-box/HTTPDNS.json) | 47 | 0 | 0 | 0 | 0 |
| [Hijacking](../sing-box/Hijacking.json) | 2 | 0 | 0 | 0 | 0 |
| [Privacy](../sing-box/Privacy.json) | 1,610 | 0 | 0 | 0 | 0 |

## 直连（3/3 含 IP）

| 规则 | 域名 | IPv4 | IPv6 | IP 合计 | 合并后 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| [China](../sing-box/China.json) | 48,144 | 4,150 | 1,296 | 5,446 | 5,431 |
| [China-Native](../sing-box/China-Native.json) | 47,691 | 4,144 | 1,296 | 5,440 | 5,431 |
| [Foreign Direct](../sing-box/Foreign%20Direct.json) | 455 | 6 | 0 | 6 | 6 |

## 网络服务与 DNS（5/7 含 IP）

| 规则 | 域名 | IPv4 | IPv6 | IP 合计 | 合并后 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| [APNs](../sing-box/APNs.json) | 4 | 5 | 4 | 9 | 9 |
| [PrivateTracker](../sing-box/PrivateTracker.json) | 317 | 0 | 0 | 0 | 0 |
| [STUN](../sing-box/STUN.json) | 359 | 0 | 0 | 0 | 0 |
| [DNS CN](../sing-box/DNS%20CN.json) | 10 | 5 | 4 | 9 | 9 |
| [DNS Intl](../sing-box/DNS%20Intl.json) | 118 | 6 | 6 | 12 | 12 |
| [DoH](../sing-box/DoH.json) | 118 | 6 | 6 | 12 | 12 |
| [DoT](../sing-box/DoT.json) | 3 | 6 | 6 | 12 | 12 |

## 其他含 IP 的服务细则（10/10 含 IP）

| 规则 | 域名 | IPv4 | IPv6 | IP 合计 | 合并后 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| [AWS](../sing-box/AWS.json) | 51 | 1 | 1 | 2 | 2 |
| [Anthropic](../sing-box/Anthropic.json) | 24 | 2 | 1 | 3 | 3 |
| [Apple CN](../sing-box/Apple%20CN.json) | 123 | 6 | 0 | 6 | 6 |
| [Apple Pay](../sing-box/Apple%20Pay.json) | 24 | 24 | 0 | 24 | 24 |
| [GitHub](../sing-box/GitHub.json) | 60 | 104 | 1 | 105 | 74 |
| [Google Meet](../sing-box/Google%20Meet.json) | 3 | 3 | 3 | 6 | 6 |
| [Microsoft Teams](../sing-box/Microsoft%20Teams.json) | 2 | 2 | 7 | 9 | 9 |
| [Stripe](../sing-box/Stripe.json) | 8 | 162 | 0 | 162 | 130 |
| [Telegram](../sing-box/Telegram.json) | 19 | 9 | 5 | 14 | 11 |
| [Webex](../sing-box/Webex.json) | 15 | 34 | 3 | 37 | 37 |

## DNS 解析策略

前三份清单按域名选择解析器。DNS Hijacking 中的 IP 只用于识别异常应答。

| 解析清单 | 条数 | 文件 |
| :---: | :---: | :---: |
| DNS Accelerate CN | 107,730 | [TXT](../DNS/DNS%20Accelerate%20CN.txt) · [JSON](../DNS/DNS%20Accelerate%20CN.json) · [MRS](../DNS/DNS%20Accelerate%20CN.mrs) · [SRS](../DNS/DNS%20Accelerate%20CN.srs) |
| Apple DNS CN | 161 | [TXT](../DNS/Apple%20DNS%20CN.txt) · [JSON](../DNS/Apple%20DNS%20CN.json) · [MRS](../DNS/Apple%20DNS%20CN.mrs) · [SRS](../DNS/Apple%20DNS%20CN.srs) |
| Google DNS CN | 70 | [TXT](../DNS/Google%20DNS%20CN.txt) · [JSON](../DNS/Google%20DNS%20CN.json) · [MRS](../DNS/Google%20DNS%20CN.mrs) · [SRS](../DNS/Google%20DNS%20CN.srs) |
| DNS Hijacking | 165 | [CONF](../DNS/DNS%20Hijacking.conf) |

## 覆盖范围

- 只需本土业务和大陆网段直连，选 **China-Native**。同时直连外国企业中国区业务，选 **China**。大陆网段也可能包含外企服务器。要为外企业务单独选线路，请将 **Foreign Direct** 或品牌 CN 细则放在 **China-Native** 前面。
- Apple 的品牌网段覆盖部分 APNs 和支付网关地址。单独分流时先放 APNs、Apple CN、Apple Pay，再放 Apple。Apple Pay 地址用于网站服务端访问生产网关。
- HomeKit 仅覆盖可见的 `_hap._tcp.local` 发现名称。FaceTime 和 iMessage 的共享推送、身份服务和媒体流无法仅凭域名完全拆开。
- Google 扣除 Google Cloud 客户网段。Amazon 当前只收录 AWS Chime 会议地址。Cloudflare 当前只收录公共解析器地址。
- 上游正则单独记录在 [品牌审计](../.ruleset/brand-coverage.json)。两条 Google Play 规则已有品牌后缀覆盖。AWS DNS 的三条模式无法在所有客户端无损表达，未扩大为推测的根域名。
- [品牌与产品核对](../.ruleset/catalog-audit.json) 检查每份已登记的细则是否包含在对应品牌内。未公开地址、动态分配和第三方托管服务可能无法按 IP 识别。
