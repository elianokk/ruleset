# 第十四轮品牌批次只读审计

审计日期：2026-12-20  
审计工作树：~/.codex/worktrees/ruleset-main/ruleset
审计边界：只读核查；本文件是旁路研究记录。没有修改 .ruleset/registry、canonical、客户端产物、工作流或锁文件，也没有推送。

## 0. 审计口径

固定上游版本：Loyalsoldier/v2ray-rules-dat tag 202612192203，GeoSite SHA256 为 5432e15b638ea2a1166afe87ffe14deacec2ad221871a1a1aab2594da56bf28b；展开源为 v2fly/domain-list-community commit eed93f0164d3309ec4e987dbac484223820e1b14。账本文件是 .ruleset/registry/upstream-group-review.json。

覆盖数字来自当前账本。普通路由表示当前规则集合的 routed 计数，拦截专用表示 Ads、Telemetry 等 blocker-only 计数，总覆盖是账本的 covered/total。账本没有给出每条记录命中的具体 canonical 文件，因此无法把 covered 直接写成某一个客户端订阅的精确清单；这种归属在本报告中标为 HOLD，不能伪造为已核实。

本轮采用八项固定标准：

1. 固定上游版本。
2. 源文件和上游行号。
3. 原始匹配类型与属性。
4. 当前各订阅覆盖。
5. 逐域官方用途证据。
6. 地区与共享云边界。
7. 建议处置。
8. 发布影响。

规则边界：Ads、PCDN、Privacy、Telemetry 等拦截内容继续留在专用规则；只有 Business Allow 可以作为普通规则的例外。普通品牌、产品、用途、地区和直连规则之间有独立依据的重叠继续保留。上游标签本身只证明收录关系，不证明官方所有权。

判定词：CONFIRMED 表示官方页面直接支持同一主机或明确产品命名空间；BLOCKER 表示必须留在拦截专用订阅；HOLD 表示产品身份或间接关联已经知道，但逐域用途、所有权、历史生命周期或共享云边界还不能确认；KEEP-CURRENT 表示现有独立规则可以保留，但本轮不扩大范围。

## 1. 批次总表

| 上游组 | 固定源文件/行号 | 原始匹配与属性 | 当前覆盖 | 账本状态 | 建议 |
|---|---|---|---|---|---|
| ADOBE-ACTIVATION | adobe-activation: 10-143 | full 134；无属性 | 131/134；普通 131；拦截 0 | incomplete | HOLD |
| ALPHABET | alphabet: 6-15 | domain 899、full 245、regexp 2；cn 126、!cn 7、ads 55、telemetry 5 | 963/980；普通 891；拦截 72 | incomplete | SPLIT-FIRST/HOLD |
| AMPLITUDE | amplitude: 2-23 | domain 22；ads 21、telemetry 21 | 21/22；普通 0；拦截 21 | incomplete | 保留拦截，普通 HOLD |
| ANEXIA | anexia: 3-11 | domain 33；含 netcup include | 0/33；普通 0；拦截 0 | incomplete | 拆分 Netcup，HOLD |
| ATT | att: 4-64、67-70、75-138、141 | domain 135；cn 2 | 5/135；普通 5；拦截 0 | complete / hold | 拆 DirectTV，HOLD |
| BANDWAGONHOST | bandwagonhost: 1-7 | domain 7 | 0/7；普通 0；拦截 0 | incomplete | HOLD |
| CANVA | canva: 2-5、7-8 | domain 6 | 2/6；普通 2；拦截 0 | complete / hold | Canva 与 Affinity 拆分，HOLD |
| CARROTQUEST | carrotquest: 1-12、15-25 | full 11、domain 12；ads 11 | 11/23；普通 0；拦截 11 | incomplete | 拆 Dashly，保留 Ads |
| CLOUDCONE | cloudcone: 1-4 | domain 4 | 0/4；普通 0；拦截 0 | incomplete | HOLD |
| DUCKDUCKGO | duckduckgo: 1-44 | domain 44 | 1/44；普通 1；拦截 0 | incomplete | 仅确认核心域，其他 HOLD |
| FANDOM | fandom: 1-4、7、10、13、16、19、22、24-25 | domain 11、full 1 | 1/12；普通 1；拦截 0 | incomplete | 拆产品与 Zendesk，HOLD |
| GIGABYTE | gigabyte: 1-4、6-8 | domain 4、full 3；cn 2 | 1/7；普通 1；拦截 0 | incomplete | 保留 CN，CDN 精确 HOLD |
| GOOGLE-REGISTRY | google-registry: 1-3、5-14 | domain 13 | 已有 Google Registry 独立规则 | complete | KEEP-CURRENT |
| GOOGLE-REGISTRY-TLD | google-registry-tld: 4-23 | domain 20 | 1/20；普通 1；拦截 0 | incomplete | 只作 TLD 数据，HOLD 普通品牌 |
| GROUP-IB | group-ib: 1-24、27-32 | domain 30 | 0/30；普通 0；拦截 0 | incomplete | 拆 F.A.C.C.T.，HOLD |
| HPE | hpe: 2-16、18 | domain 15、full 1 | 1/16；普通 1；拦截 0 | complete / hold | HPE 精确保留，S3 不扩展 |
| MAILRU / VK | mailru: include-only；mailru-group: 6-38、41-42、45-48、51-104、107-121、126-130、133-136、139-153、156-160、163-218、221-224、227-228、231-236、239-241、244-245、250-255、258、261-262、265-266、269-271、274-275 | domain 253、full 48；ads 70、telemetry 14 | 126/299；普通 73；拦截 53 | incomplete / hold | 拆 VK、Dzen、OK、云与广告 |
| NAVER | naver: 5-11、15-19、23、27-29、33-37、41-49 | domain 50 | 21/49；普通 21；拦截 0 | complete / hold | LINE 单独拆出，HOLD |
| NETLIFY | netlify: 1-7、9-11 | domain 7、full 3 | 3/10；普通 3；拦截 0 | incomplete | AWS 主机只保留精确，HOLD |
| NEURALINK | neuralink: 1 | domain 1 | 0/1；普通 0；拦截 0 | incomplete | 可作候选，发布 HOLD |
| PCCW | pccw: 6、8-10、13 | domain 26、full 4、regexp 1 | 12/30；普通 12；拦截 0 | complete / hold | 拆 HKT、NOW、Viu |
| REGRU | regru: 1-3 | domain 3 | 0/3；普通 0；拦截 0 | incomplete | 只确认 REG.RU 核心 |
| ROSTELECOM | rostelecom: 3-9、12 | domain 12、full 1；ads 1、telemetry 1 | 6/13；普通 5；拦截 1 | incomplete | Wink 单独拆，保留拦截 |
| SELECTEL | selectel: 1-24 | domain 24 | 0/24；普通 0；拦截 0 | complete / hold | 只纳入控制面，HOLD |
| SKYPERFECT | skyperfect: 2、5、8、11-12、15、18 | domain 7 | 0/7；普通 0；拦截 0 | incomplete | 可作候选，发布 HOLD |
| SMARTONE | smartone: 1-15 | domain 15 | 0/15；普通 0；拦截 0 | incomplete | 只确认 SmarTone 核心 |
| SNAP | snap: 1、3-9、11 | domain 8、full 1；ads 1 | 9/9；普通 8；拦截 1 | complete | KEEP-CURRENT |
| SPACESHIP | spaceship: 3 | domain 2；含 spacemail include | 0/2；普通 0；拦截 0 | incomplete | Spaceship 与 SpaceMail 同属产品组，发布 HOLD |
| THEBORINGCOMPANY | theboringcompany: 1 | domain 1 | 0/1；普通 0；拦截 0 | incomplete | 可作候选，发布 HOLD |
| TIMEWEB | timeweb: 1-10 | domain 10 | 0/10；普通 0；拦截 0 | incomplete | 只纳入控制面，HOLD |
| UBER | uber: 1-3 | domain 3 | narrower 0/3；普通 0；拦截 0 | complete / hold | 资产域精确审查，HOLD |
| UBIQUITI | ubiquiti: 1-13 | domain 13；cn 7 | 8/13；普通 8；拦截 0 | incomplete | 保留 CN，云端精确审查 |
| UCOZ | ucoz: 3-24、27-28、31-32、35-38、41-47 | domain 37 | policy_only 0/37；普通 0；拦截 0 | incomplete | 用户站点空间不进入品牌总包 |
| VERISIGN | verisign: 1-33 | domain 33 | narrower 0/33；普通 0；拦截 0 | complete / hold | 与 Verisign PKI 分开，HOLD |
| VERIZON | verizon: 2-16 | domain 15 | narrower 0/15；普通 0；拦截 0 | complete / hold | 清理历史 Oath/Media 记录，HOLD |
| WESTERNDIGITAL | westerndigital: 1-23 | domain 23；cn 1 | narrower 0/23；普通 0；拦截 0 | complete / hold | WD 与 SanDisk 分拆，HOLD |
| XTOM | xtom: 1-12 | domain 12 | 0/12；普通 0；拦截 0 | incomplete | 只确认服务商核心，HOLD |
| YANDEX | yandex: 4、7、9-117、120-140、143-162 | domain 139、full 18；cn 1、ads 41、telemetry 18 | 46/155；普通 5；拦截 41 | complete / hold | 拆 Kinopoisk、云、广告与遥测 |

## 2. 逐组八项审计

### 2.1 Adobe Activation

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/adobe-activation: 10-143；来源注释明确写明该文件用于破解许可证验证，并因项目立场冻结。
3. 原始匹配类型/属性：full 134；没有 cn、ads、telemetry 属性。
4. 当前各订阅覆盖：账本为 131/134，普通路由 131，专用拦截 0；没有 Adobe Activation 独立本地规则。
5. 逐域官方用途证据：Adobe 企业网络文档可以证明 Creative Cloud 的网络与许可服务存在，但没有逐一证明这 134 个旧版、WIP、VIP 和激活主机仍是当前官方要求。唯一可作为候选锚点的是 lm.licenses.adobe.com；其余未逐域确认，全部 HOLD。
6. 地区与共享云边界：无可靠地区属性；ood.opsource.net 是第三方命名空间，crl.versign.net 还存在拼写可疑问题；Adobe 根域下的 WIP/VIP 历史主机也不能用父域替代逐域证据。
7. 建议处置：不新建普通订阅，不把上游“激活”标签当作 Adobe 品牌完整覆盖；保留审计记录，等 Adobe 当前官方网络清单或逐域 DNS/证书归属证据后再决定。
8. 发布影响：HOLD；不能作为本轮新增发布内容，也不能借 131 条当前覆盖把剩余 3 条自动放宽。

### 2.2 Alphabet

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/alphabet: 6-15；包含 include:google 以及 Alphabet 子公司根域。
3. 原始匹配类型/属性：domain 899、full 245、regexp 2；cn 126、!cn 7、ads 55、telemetry 5。
4. 当前各订阅覆盖：963/980；普通路由 891，拦截专用 72；没有 Alphabet 独立订阅，Google 及各产品规则承接了其中一部分。
5. 逐域官方用途证据：Alphabet 官方公司页支持 abc.xyz、calicolabs.com、capitalg.com、gfiber.com、gv.com、isomorphiclabs.com、verily.com、waymo.com、webpass.net、wing.com 这些集团或子公司命名空间。include:google、YouTube、Firebase、Google Play、Google Registry 等必须以各自品牌或产品证据核实，不能由 Alphabet 父级标签替代。
6. 地区与共享云边界：同组混有 @cn、@!cn、广告、遥测、Google 共享基础设施和多个产品；不能生成一个宽泛 Alphabet 后缀。Google Registry、Firebase、Google Video 等共享入口要按产品保留。
7. 建议处置：SPLIT-FIRST。保留 Google、YouTube、Google Registry、Firebase、Google Play 等现有细分；仅对十个 Alphabet 子公司根域逐域建立证据，不复制 include:google 的全部内容。
8. 发布影响：HOLD；目前 891 条普通覆盖不能证明 Alphabet 总包可发布，广告/遥测 72 条继续留在专用规则。

### 2.3 Amplitude

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/amplitude: 2-23。
3. 原始匹配类型/属性：domain 22；除 amplitude.com 外，其余 21 条均带 @ads、@telemetry。
4. 当前各订阅覆盖：21/22；普通路由 0，拦截专用 21；没有独立 Amplitude 普通订阅。
5. 逐域官方用途证据：Amplitude 官方产品页和开发者文档支持 amplitude.com 及 API、CDN、regionconfig、实验和 SDK 端点属于分析服务；但这些用途本身就是广告/分析/遥测性质，不能下放普通品牌规则。
6. 地区与共享云边界：同时存在 api.amplitude.com 与 api.eu.amplitude.com 等区域入口；区域不同不改变拦截属性，也不能把任意客户数据端点扩成 Amplitude 自有域。
7. 建议处置：保留 21 条 Ads/Telemetry；amplitude.com 可以作为独立产品候选，但在没有专门路由需求和完整 host matrix 前保持 HOLD。
8. 发布影响：拦截内容 KEEP；普通 Amplitude 订阅 HOLD，不能因 21 条已覆盖而生成普通品牌文件。

### 2.4 Anexia

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/anexia: 3-11；含 include:netcup。
3. 原始匹配类型/属性：domain 33；无属性。
4. 当前各订阅覆盖：0/33；普通路由 0，拦截专用 0；没有 Anexia 独立规则。
5. 逐域官方用途证据：Anexia 官方站可确认 anexia.at、anexia.com 及公司服务身份；anexia-engine.com、anexia-it.com 可作为公司关联候选。firstns.cc、secondns.at、thirdns.de、fourthns.systems、fifthns.com 的现行自用用途没有官方逐域说明；全部 HOLD。include:netcup 必须按 Netcup 独立服务商审计。
6. 地区与共享云边界：AT、DE 等域名带地区线索，但 DNS/NS 服务域可能服务客户租户；不能因 Anexia 是托管商就把客户空间整体纳入。
7. 建议处置：拆出 Netcup；Anexia 只保留官方明确的控制面或公司站点候选，其他名称服务器域名先 HOLD。
8. 发布影响：HOLD；不新增普通订阅，不把 33 条全部放入直连或国外直连。

### 2.5 AT&T

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/att: 4-64、67-70、75-138、141；含 include:attwatchtv。
3. 原始匹配类型/属性：domain 135；att.cn、attcorp.cn 带 @cn。
4. 当前各订阅覆盖：5/135；普通路由 5，拦截专用 0；没有 AT&T 独立规则，部分命中来自已有直连或其他普通集合。
5. 逐域官方用途证据：AT&T 官方公司资料支持 atandt.com、att.com、att.net、attbusiness.net、uverse.com、currently.com、bellsouth.net 等品牌或历史服务族；不能仅凭名字确认所有促销、招聘、DNS、合作和历史域名。Direct TV 注释已经明确写出两家公司已分离，必须单独审计。
6. 地区与共享云边界：att.cn、attcorp.cn 保留中国地区属性；att-idns、attdns 等 DNS 主机是基础设施，不能自动等于用户业务；DIRECTV 相关域名不并入 AT&T 品牌总包。
7. 建议处置：拆 DirectTV，保留 AT&T 现行核心站点和经过官方资料确认的服务域；对历史、营销、合作和 DNS 域逐域 HOLD。
8. 发布影响：HOLD；当前 5 条覆盖不足以批准 135 条全部新增，不能扩大到 DirectTV 或共享基础设施。

### 2.6 BandwagonHost

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/bandwagonhost: 1-7。
3. 原始匹配类型/属性：domain 7；无属性。
4. 当前各订阅覆盖：0/7；普通路由 0，拦截专用 0；没有独立订阅。
5. 逐域官方用途证据：BandwagonHost 官方站支持 bandwagonhost.com 的主机品牌；bwhstatus.com 可作为状态页候选。bwh1.net、bwh8.net、bwh81.net、bwh88.net、bwh89.net 未在当前官方文档中逐域确认，保持 HOLD。
6. 地区与共享云边界：这是 VPS/主机服务商，实例、客户站点、共享 IP 和状态服务不能按服务商父级整体放行。
7. 建议处置：只审查官方控制面和状态页，不把实例或客户命名空间并入品牌规则。
8. 发布影响：HOLD；不新建普通品牌订阅。

### 2.7 Canva

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/canva: 2-5、7-8。
3. 原始匹配类型/属性：domain 6；无属性。
4. 当前各订阅覆盖：2/6；普通路由 2，拦截专用 0；没有 Canva 独立本地组。
5. 逐域官方用途证据：Canva 官方 allowlist、状态页和 Affinity 官方站支持 canva.com、canvastatus.com、affinity.studio 以及 Affinity 的产品端点。affinity-beta.s3.amazonaws.com、affinity-lessons.s3.amazonaws.com 属 AWS S3 共享命名空间；只能保留上游给出的精确主机，不能扩大到 s3.amazonaws.com。
6. 地区与共享云边界：Canva 与 Affinity 是同一集团下的不同产品；serifservices.com、S3 和状态服务必须逐域处理，不把 Affinity 自动复制成 Canva 全量。
7. 建议处置：Canva 与 Affinity 分细则；确认的核心域可作候选，第三方托管精确保留或 HOLD。
8. 发布影响：HOLD；不因 2/6 的现有命中扩大为六条普通品牌规则。

### 2.8 CarrotQuest

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/carrotquest: 1-12、15-25。
3. 原始匹配类型/属性：full 11、domain 12；11 条 full 记录带 @ads。
4. 当前各订阅覆盖：11/23；普通路由 0，拦截专用 11；没有普通 CarrotQuest 订阅。
5. 逐域官方用途证据：Carrot quest 官方站支持 carrotquest.io 及客户沟通、自动化、分析产品；Dashly 是同一源文件中的另一产品品牌，dashly.app、dashly.help、dashly.io、dashly.me、dashlytrack.app 不能直接归入 CarrotQuest。api-* 和 api.* 主机按源属性保留为 Ads。
6. 地区与共享云边界：api-eu 与 api-ru 是区域入口；区域标签不能消除 Ads 属性。营销追踪 API 属用途拦截，不能下放普通规则。
7. 建议处置：拆 Dashly；普通产品域与 tracking API 分开；Ads 11 条保持完整。
8. 发布影响：Ads KEEP；普通品牌 HOLD；不能把 11 条拦截命中当作普通覆盖。

### 2.9 CloudCone

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/cloudcone: 1-4。
3. 原始匹配类型/属性：domain 4；无属性。
4. 当前各订阅覆盖：0/4；普通路由 0，拦截专用 0；没有独立规则。
5. 逐域官方用途证据：CloudCone 官方站确认 cloudcone.com 云服务身份；cloudcone.net、cloudc.one、clco.cc 的当前官方用途未在官方文档逐域确认，全部 HOLD。
6. 地区与共享云边界：云厂商根域与客户 VPS、对象存储、反向 DNS、共享 IP 不是同一归属；不能把云供应商域名作为客户业务品牌。
7. 建议处置：先只保留 cloudcone.com 候选；其余短域和历史域等官方证据，不生成宽父域。
8. 发布影响：HOLD；不新增普通订阅。

### 2.10 DuckDuckGo

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/duckduckgo: 1-44。
3. 原始匹配类型/属性：domain 44；无属性。
4. 当前各订阅覆盖：1/44；普通路由 1，拦截专用 0；没有独立 DuckDuckGo 订阅。
5. 逐域官方用途证据：官方站支持 duckduckgo.com、duck.ai、duck.com 与 Spread Privacy 的服务或品牌入口；其余地区域名、营销域、历史项目域和相似拼写域没有逐域官方证据，全部 HOLD。
6. 地区与共享云边界：DuckDuckGo 的搜索与隐私产品不等于 Privacy 拦截规则；源中没有 Ads/Telemetry 属性的域不得凭品牌名移入 Privacy，反之亦然。
7. 建议处置：只把官方当前核心入口列为候选；相似域、活动域和历史域逐域确认后再处理。
8. 发布影响：HOLD；当前 1/44 不能支持整组发布。

### 2.11 Fandom

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/fandom: 1-4、7、10、13、16、19、22、24-25。
3. 原始匹配类型/属性：domain 11、full 1；无属性。
4. 当前各订阅覆盖：1/12；普通路由 1，拦截专用 0；没有独立 Fandom 规则。
5. 逐域官方用途证据：Fandom 官方站支持 fandom.com；wikia.com、wikia.org 和 wikia.nocookie.net 是历史品牌或资源空间候选。dndbeyond.com、futhead.com、gamepedia.com、muthead.com、cortexrpg.com、fanatical.com 是不同产品或历史收购关系，fandom.zendesk.com 是 Zendesk 租户，不能自动并入。
6. 地区与共享云边界：cursecdn.com 是 CDN 命名空间；Zendesk 是共享 SaaS；用户创建的 Wiki 内容和图片资源不能因 Fandom 平台归属而整体放行。
7. 建议处置：Fandom 核心、游戏产品、支持平台、CDN 分开；只对官方当前页面直接支持的主机建立候选。
8. 发布影响：HOLD；不扩大 1/12 的现有覆盖。

### 2.12 GIGABYTE

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/gigabyte: 1-4、6-8。
3. 原始匹配类型/属性：domain 4、full 3；aoruszone.cn、gigabyte.cn 带 @cn。
4. 当前各订阅覆盖：1/7；普通路由 1，拦截专用 0；没有独立 GIGABYTE 规则。
5. 逐域官方用途证据：GIGABYTE 与 AORUS 官方站支持 gigabyte.com、gigabyte.cn、aorus.com、aoruszone.cn 的品牌或地区用途。gigabyte2.azureedge.net、sa78gs.wpc.edgecastcdn.net、sni1dcb6gl.wpc.edgecastcdn.net 是共享 CDN 的精确主机，不能用 Azure/Edgecast 父域证明品牌所有权。
6. 地区与共享云边界：两个 @cn 记录保持中国地区属性；CDN 主机只允许精确、来源可追溯的资产用途，不扩宽到 CDN 父域。
7. 建议处置：保留 GIGABYTE/AORUS 与 CN 细则候选；第三方 CDN 精确 HOLD。
8. 发布影响：HOLD；不把 1/7 推成完整品牌规则。

### 2.13 Google Registry

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/google-registry: 1-3、5-14。
3. 原始匹配类型/属性：domain 13；无属性。
4. 当前各订阅覆盖：账本已映射到 Google Registry 独立订阅；不把它的覆盖数字和 GOOGLE-REGISTRY-TLD 的 1/20 混用。
5. 逐域官方用途证据：Google Registry 官方合作伙伴页面支持 registry.google 及其注册局/TLD 产品；get.app、get.dev、get.how、get.new、get.page、get.rsvp、hey.boo、iam.soy、new.day 等促销入口可以作为官方候选，但历史或缩写域 charlestonroadregistry.com、crr.com 仍需逐域验证。
6. 地区与共享云边界：注册局拥有 TLD 服务，不等于拥有这些 TLD 下的所有客户域名；不能把 .app、.dev 等客户空间转成 Google 普通品牌后缀。
7. 建议处置：现有 Google Registry 独立规则 KEEP-CURRENT；补证据时只增加逐域官方页面，不合并到 Google 的全部域名。
8. 发布影响：当前规则不需要撤回；本轮不扩大范围。

### 2.14 Google Registry TLD

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/google-registry-tld: 4-23。
3. 原始匹配类型/属性：domain 20；内容是 TLD 词条，不是普通主机名集合。
4. 当前各订阅覆盖：1/20；普通路由 1，拦截专用 0；没有独立订阅覆盖其全部词条。
5. 逐域官方用途证据：Google Registry 官方 TLD 列表可证明 .app、.dev、.page、.new、.how、.foo、.zip、.mov 等注册局管理关系，但不能证明每个二级域名属于 Google。
6. 地区与共享云边界：TLD 词条不能按 DOMAIN-SUFFIX 直接下发到普通品牌订阅；客户注册域、托管站点和 CDN 都是外部归属。
7. 建议处置：保留为 GeoSite/TLD 审计数据，禁止直接生成 Google Registry 普通订阅；对 1/20 的现有命中做来源追踪。
8. 发布影响：HOLD；没有证据前不新增或扩大客户端规则。

### 2.15 Group-IB

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/group-ib: 1-24、27-32。
3. 原始匹配类型/属性：domain 30；无属性。
4. 当前各订阅覆盖：0/30；普通路由 0，拦截专用 0；没有独立 Group-IB 规则。
5. 逐域官方用途证据：Group-IB 官方站支持 group-ib.com 及网络安全服务；f6.dev、f6.ru、f6.security、facct.email、facct.ru、future-cs.ru 属 F.A.C.C.T. 体系或其项目候选，不能在当前公司变更后自动并入 Group-IB。其余 antiphishing、cert、gibdev、conference 域未被官方逐域确认，全部 HOLD。
6. 地区与共享云边界：俄罗斯、欧洲、新加坡和阿联酋区域域名混杂；客户报告、证书、反钓鱼项目和遥测端点用途不同，不能用 group-ib.com 父域代替。
7. 建议处置：拆分 Group-IB 与 F.A.C.C.T.；只对官方当前产品或公司入口建立候选。
8. 发布影响：HOLD；不把 30 条全部加入普通品牌规则。

### 2.16 HPE

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/hpe: 2-16、18。
3. 原始匹配类型/属性：domain 15、full 1；无属性。
4. 当前各订阅覆盖：1/16；普通路由 1，拦截专用 0；没有独立 HPE 规则。
5. 逐域官方用途证据：HPE 官方站支持 hpe.com、GreenLake 服务和 Hewlett-Packard 历史区域站点；hpefonts.s3.amazonaws.com 只得到 AWS S3 虚拟主机文档支持为共享 S3 租户，不得到 HPE 专属父域证明。
6. 地区与共享云边界：hewlett-packard.com.cn、.co.uk、.co.il 等地区域名保留地区信息；hpefonts.s3.amazonaws.com 必须 exact-only，不能扩展到 s3.amazonaws.com 或其他 S3 租户。
7. 建议处置：HPE 核心和 GreenLake 作为候选；S3 主机精确 HOLD；继续与 HP 旧品牌细则分开。
8. 发布影响：HOLD；保留当前命中，不扩大为完整 HPE 总包。

### 2.17 Mail.ru / VK

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：mailru 只有 include 兼容入口；实际审计源为 mailru-group: 6-38、41-42、45-48、51-104、107-121、126-130、133-136、139-153、156-160、163-218、221-224、227-228、231-236、239-241、244-245、250-255、258、261-262、265-266、269-271、274-275；包含 dzen、ok、vk。
3. 原始匹配类型/属性：domain 253、full 48；ads 70、telemetry 14。
4. 当前各订阅覆盖：126/299；普通路由 73，拦截专用 53；mailru 是兼容入口，没有独立的 Mail.ru 总包。
5. 逐域官方用途证据：VK 官方公司页支持 VK、Mail.ru Group 历史关系及 Dzen、OK、RuStore、VK Play 等产品族。mail.ru、vk.com、dzen.ru、ok.ru 等核心产品域可以分别建立证据；vkcs.cloud 属共享云/平台边界，yclients、my.com、rustore 广告与追踪主机、DGA/未知用途域必须逐域 HOLD。Ads/Telemetry 记录不能下放普通订阅。
6. 地区与共享云边界：俄语区服务、云平台、广告网络和第三方租户混在一个上游组；VK Cloud、对象存储、客户站点不能按 VK 品牌整体放行。地区标记和广告属性必须原样保留。
7. 建议处置：保留 mailru 兼容入口；细分 VK、Dzen、OK、RuStore、VK Play、VK Cloud；blocker 继续完整保留；未知域不因集团关系自动纳入。
8. 发布影响：HOLD；普通路由只能按已确认产品逐步补入，53 条拦截不得移动到普通品牌规则。

### 2.18 NAVER

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/naver: 5-11、15-19、23、27-29、33-37、41-49；含 include:line。
3. 原始匹配类型/属性：domain 50；无属性。
4. 当前各订阅覆盖：21/49；普通路由 21，拦截专用 0；没有 NAVER 独立规则。
5. 逐域官方用途证据：NAVER 官方资料支持 naver.com、navercorp.com、pstatic.net、Naver Cloud、Clova、Snow、Webtoon 等产品域；LY Corporation 官方资料支持 LINE 体系。include:line 及 lin.ee、line-apps、line-beta 等必须从 NAVER 拆到 LINE/LY，不能因历史股权或合作关系归入 NAVER。
6. 地区与共享云边界：ncloud.com、naverncp.com、pstatic.net 是云/CDN 或平台命名空间；Wattpad、Webtoon、Band、Prism 等子品牌和共享资源需要独立证据。
7. 建议处置：NAVER 与 LINE 分开；先保留官方当前核心产品域候选，所有 include:line 记录和未逐域确认的子品牌 HOLD。
8. 发布影响：HOLD；当前 21/49 不足以发布完整 NAVER 规则。

### 2.19 Netlify

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/netlify: 1-7、9-11。
3. 原始匹配类型/属性：domain 7、full 3；无属性。
4. 当前各订阅覆盖：3/10；普通路由 3，拦截专用 0；没有独立 Netlify 规则。
5. 逐域官方用途证据：Netlify 官网和文档支持 netlify.com、netlify.app、netlifydns.com、netlifyusercontent.com、netlifystatus.com、ntl.fyi 等平台服务空间。acd89244c803f7181.awsglobalaccelerator.com、afa7f374f51cc8991.awsglobalaccelerator.com、d33wubrfki0l68.cloudfront.net 是共享云/CDN 的精确主机，不能扩展到 AWS 或 CloudFront 父域。
6. 地区与共享云边界：Netlify 的客户站点、构建产物和 CDN 资源共享平台空间；netlify.app 与 netlifyusercontent.com 只能按官方平台用途处理，不能把客户站点内容归为 Netlify 品牌业务。
7. 建议处置：控制面和官方平台根域候选；三条云/CDN exact-only；逐域核对 Netlify 文档后再决定。
8. 发布影响：HOLD；保留 3 条当前覆盖，不扩大 10 条总包。

### 2.20 Neuralink

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/neuralink: 1。
3. 原始匹配类型/属性：domain 1；无属性。
4. 当前各订阅覆盖：0/1；普通路由 0，拦截专用 0；没有独立规则。
5. 逐域官方用途证据：Neuralink 官方站直接支持 neuralink.com 的公司与产品身份；单条主机可以确认品牌归属，但不能从一个根域推导未列出的相似域。
6. 地区与共享云边界：当前没有地区属性，也没有共享云记录；仍应保持精确源范围。
7. 建议处置：可作为新增品牌候选，建立只含 neuralink.com 的独立规则；不扩展相似注册域。
8. 发布影响：本轮只记录候选，发布 HOLD，等 registry、官方 evidence 和客户端产物同批次生成。

### 2.21 PCCW / HKT / NOW / Viu

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/pccw: 6、8-10、13；含 include:hkt、include:now、include:viu。
3. 原始匹配类型/属性：domain 26、full 4、regexp 1；无属性。原始 31 条与覆盖分母 30 不一致，regexp 或展开去重必须单独追踪。
4. 当前各订阅覆盖：12/30；普通路由 12，拦截专用 0；没有 PCCW 独立规则。
5. 逐域官方用途证据：PCCW 官方站支持 pccw.com、pccwglobal.com、pccwsolutions.com；HKT、NOW 和 Viu 官方站分别支持各自产品。moov.hk、hkt 子公司、NOWE CDN 和 Viu 资源必须按子品牌或 CDN 逐域处理。
6. 地区与共享云边界：香港电信、企业网络、电视、流媒体和第三方视频资源混在同一标签；不能把 PCCW 父域或 HKT/CDN 空间整体放行。
7. 建议处置：拆 PCCW、HKT、NOW、Viu；对 regexp 只保留客户端可无损表达的精确结果；共享 CDN 继续 HOLD。
8. 发布影响：HOLD；12/30 只能作为现有覆盖记录，不能直接生成 PCCW 总包。

### 2.22 REGRU

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/regru: 1-3。
3. 原始匹配类型/属性：domain 3；无属性。
4. 当前各订阅覆盖：0/3；普通路由 0，拦截专用 0；没有独立规则。
5. 逐域官方用途证据：REG.RU 官方站直接支持 reg.ru；其云服务页面可以支持 reg.cloud 的产品关系。reg.com 的当前官方用途未在同一官方资料中逐域确认，保持 HOLD。
6. 地区与共享云边界：注册商、云主机、客户域名和托管站点属于不同范围；不能把 reg.ru 的客户域名当作 REG.RU 自有业务。
7. 建议处置：核心入口和云控制面可作候选；reg.com 需补官方证据后再处理。
8. 发布影响：HOLD；不新增三条完整品牌规则。

### 2.23 Rostelecom

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/rostelecom: 3-9、12；含 include:wink。
3. 原始匹配类型/属性：domain 12、full 1；sentry.iptv.rt.ru 带 @ads、@telemetry。
4. 当前各订阅覆盖：6/13；普通路由 5，拦截专用 1；没有独立 Rostelecom 规则。
5. 逐域官方用途证据：Rostelecom 官方站支持 rostelecom.ru、rt.ru、onlime.ru 和集团服务；Wink 是独立媒体产品，应使用 wink.ru 或其官方产品资料确认。azbukainterneta.ru、o7.com、rostelecom-rb.ru 需要逐域确认，不能仅凭名字并入。
6. 地区与共享云边界：俄罗斯地区门户和宽带/媒体产品混合；sentry.iptv.rt.ru 是遥测/广告属性，必须留在专用拦截规则。
7. 建议处置：Rostelecom 与 Wink 分开；普通核心域逐域候选；保留 Ads/Telemetry 原始属性。
8. 发布影响：普通规则 HOLD；拦截 1 条 KEEP；不把 6/13 当作完整品牌覆盖。

### 2.24 Selectel

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/selectel: 1-24。
3. 原始匹配类型/属性：domain 24；无属性。
4. 当前各订阅覆盖：0/24；普通路由 0，拦截专用 0；没有独立 Selectel 规则。
5. 逐域官方用途证据：Selectel 官方站和对象存储文档支持 selectel.ru、selectel.com、selcdn.net 等控制面/内容分发空间；VScale 官方站支持 vscale.io、vscale.ru 和相关产品关系。servercore.com、servercore.live、tehnodom.com、chipcore.*、haicom*、itirex.ru、slc.tl 等不能仅凭上游标签归入 Selectel。
6. 地区与共享云边界：Selectel、VScale、Servercore、Haicom 等是不同服务或历史关联；对象存储、CDN、bucket 和客户租户必须保持共享云边界。
7. 建议处置：NARROW-FIRST；只收录官方控制面、文档和经过证实的 CDN 域；其余按独立服务商或 HOLD 处理。
8. 发布影响：HOLD；不生成 24 条宽品牌规则。

### 2.25 SKY Perfect

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/skyperfect: 2、5、8、11-12、15、18。
3. 原始匹配类型/属性：domain 7；无属性。
4. 当前各订阅覆盖：0/7；普通路由 0，拦截专用 0；没有独立规则。
5. 逐域官方用途证据：SKY Perfect JSAT 官方资料支持 skyperfectv.co.jp、skyperfectjsat.space、sptvbroadcast.com、spcc-sp.com、hominis.media、jsati.com、jsatmobile.com 等集团或子公司服务；本批次可把它们作为逐域候选，但仍需在 registry 中登记每条主机的产品关系。
6. 地区与共享云边界：这是日本卫星通信、广播、移动和媒体多业务集团；频道、支付、视频 CDN 和合作站点不能统一扩为一个父域。
7. 建议处置：可作 ADD-CANDIDATE，但按公司/产品细分；不扩大未列出的相似域。
8. 发布影响：本轮只写证据，不发布；等独立规则和客户端编译验证。

### 2.26 SmarTone

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/smartone: 1-15。
3. 原始匹配类型/属性：domain 15；无属性。
4. 当前各订阅覆盖：0/15；普通路由 0，拦截专用 0；没有独立规则。
5. 逐域官方用途证据：SmarTone 官方站直接支持 smartone.com；集团资料可支持 smartoneholdings.com。healthreach.hk、hkcircleapp.com、homephoneplus.com、s-rewards.hk、sahabatsetiasmartone.com、smartonerobotics.com、smartonesolutions.*、wise-research.com 等尚无同等级官方逐域证据，全部 HOLD。
6. 地区与共享云边界：香港业务入口与合作/子项目混杂；不能把名称含 SmartOne 的域都判为 SmarTone 自有，也不能从香港地区后缀推导官方归属。
7. 建议处置：先只建立 smartone.com 与 smartoneholdings.com 候选；其余逐域补证据。
8. 发布影响：HOLD；不新增 15 条完整规则。

### 2.27 Snap

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/snap: 1、3-9、11。
3. 原始匹配类型/属性：domain 8、full 1；snapads.com 带 @ads。
4. 当前各订阅覆盖：9/9；普通路由 8，拦截专用 1；账本已判断为 published-detail。
5. 逐域官方用途证据：Snap 官方公司、Snap Kit 开发者文档和 Snap Pixel 文档支持 snap.com、snapchat.com、snapkit.co、sc-static.net、sc-cdn.net、sc-gw.com、snap-dev.net 的产品或开发服务关系；snapads.com 保持 Ads；impala-media-production.s3.amazonaws.com 是共享 S3 精确主机，不能扩大父域。
6. 地区与共享云边界：广告资源与普通产品同时存在；S3 租户必须 exact-only。普通品牌规则与 Ads 的同时命中按既有重叠策略保留，但 Ads 内容不能下放。
7. 建议处置：KEEP-CURRENT；不新增共享云父域，不把 snapads.com 移入普通 Snap。
8. 发布影响：当前 9/9 继续保留；本轮不改生产内容。

### 2.28 Spaceship / SpaceMail

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/spaceship: 3；含 include:spacemail。
3. 原始匹配类型/属性：domain 2；无属性。
4. 当前各订阅覆盖：0/2；普通路由 0，拦截专用 0；没有独立规则。
5. 逐域官方用途证据：Spaceship 官方站支持 spaceship.com 的域名注册/托管服务；官方 SpaceMail 产品页支持 spacemail.com。两者可以同组审计，但不能扩展到客户注册域或共享托管空间。
6. 地区与共享云边界：注册商、邮件服务和客户域名是不同范围；客户域名不因注册在 Spaceship 而成为品牌域名。
7. 建议处置：可建立 Spaceship 与 SpaceMail 的细分候选；保持客户空间排除。
8. 发布影响：HOLD；等独立规则、来源证据和构建验证完成后再发布。

### 2.29 The Boring Company

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/theboringcompany: 1。
3. 原始匹配类型/属性：domain 1；无属性。
4. 当前各订阅覆盖：0/1；普通路由 0，拦截专用 0；没有独立规则。
5. 逐域官方用途证据：The Boring Company 官方站直接支持 boringcompany.com 的公司用途。
6. 地区与共享云边界：单一公司根域，无已知共享云记录；仍不扩展相似域或历史域。
7. 建议处置：可作为单域品牌候选。
8. 发布影响：本轮只记录证据，发布 HOLD。

### 2.30 Timeweb

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/timeweb: 1-10。
3. 原始匹配类型/属性：domain 10；无属性。
4. 当前各订阅覆盖：0/10；普通路由 0，拦截专用 0；没有独立规则。
5. 逐域官方用途证据：Timeweb 官方站支持 timeweb.com、timeweb.cloud 及其托管产品；timeweb.org、timeweb.tech、timewebcloud.kz、tw1.ru、tw1.su、twc1.net、twcstorage.ru、webtm.ru 未在当前官方文档逐域确认，全部 HOLD。
6. 地区与共享云边界：云主机、对象存储、客户站点和 CDN 是共享租户空间；不能用 Timeweb 父级把客户内容放入普通品牌规则。
7. 建议处置：NARROW-FIRST；先建立控制面/官方产品域，再对其他域逐域核实。
8. 发布影响：HOLD；不生成 10 条宽品牌规则。

### 2.31 Uber

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/uber: 1-3。
3. 原始匹配类型/属性：domain 3；无属性。
4. 当前各订阅覆盖：narrower 0/3；普通路由 0，拦截专用 0；没有独立 Uber 规则。
5. 逐域官方用途证据：Uber 与 Uber Eats 官方站支持 uber.com、ubereats.com；uber-assets.com 可视为资产 CDN 候选，但当前官方资料没有逐域用途清单，保持 HOLD。
6. 地区与共享云边界：Uber 业务、Uber Eats 和资产 CDN 是不同用途；不能把第三方地图、支付、CDN 或客户供应商域归入 Uber。
7. 建议处置：Uber 与 Uber Eats 分细则；uber-assets.com exact-only，等网络证据后再纳入。
8. 发布影响：HOLD；不把 narrower 状态当作已覆盖。

### 2.32 Ubiquiti

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/ubiquiti: 1-13。
3. 原始匹配类型/属性：domain 13；amplifi.com.cn、frontrow.com.cn、ubnt.com、ubnt.com.cn、ui.com.cn、uum.com.cn、uwn.com 带 @cn，共 7 条。
4. 当前各订阅覆盖：8/13；普通路由 8，拦截专用 0；没有独立 Ubiquiti 规则。
5. 逐域官方用途证据：Ubiquiti 官方 UI 站和帮助文档支持 ui.com、ubnt.com、uisp.com、wifiman.com、amplifi.com、frontrow.com、ubncloud.com 的设备或云服务关系；含 @cn 的域保留中国地区属性，不能被国外直连规则覆盖。
6. 地区与共享云边界：ubncloud.com 是云控制面，设备更新、登录、UniFi/UISP 和 WiFiman 产品用途不同；不要从 ui.com 父域扩大到客户或第三方资源。
7. 建议处置：按 Ubiquiti、UniFi/UISP、AmpliFi、WiFiman 细分；CN 记录保持 CN；云端精确审查。
8. 发布影响：HOLD；当前 8/13 不足以扩展完整品牌，7 条 CN 属性不能丢失。

### 2.33 uCoz

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/ucoz: 3-24、27-28、31-32、35-38、41-47。
3. 原始匹配类型/属性：domain 37；无属性。
4. 当前各订阅覆盖：policy_only 0/37；普通路由 0，拦截专用 0；没有独立规则。
5. 逐域官方用途证据：uCoz 官方站支持 ucoz.com 及平台产品；uKit 可由其官方站单独证明；ucoz.* 多地区入口、ucozmedia、uguide、ukit、narod、at.ua、uweb 等混合了平台、旧产品和用户站点空间，不能全部视作 uCoz 官方业务。
6. 地区与共享云边界：免费建站平台的用户站点、脚本、模板和邮件空间是共享租户；父域放行会覆盖大量第三方内容。
7. 建议处置：保留为用途分类或平台候选，不把用户站点空间写入品牌总包；逐产品和控制面拆分。
8. 发布影响：HOLD；policy_only 不是普通规则覆盖，不新增 37 条。

### 2.34 Verisign

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/verisign: 1-33；Verisign PKI 在另一个 verisign-pki 组中。
3. 原始匹配类型/属性：domain 33；无属性。
4. 当前各订阅覆盖：narrower 0/33；普通路由 0，拦截专用 0；Verisign Pki 是现有独立本地组，不能混为本组已覆盖。
5. 逐域官方用途证据：Verisign 官方公司与产品页支持 verisign.com 及其区域根域、注册局、DNS 和安全服务身份；每个地区域仍应保留精确根域，不从 verisign.com 推导外部客户域。
6. 地区与共享云边界：注册局和 PKI 服务是不同用途；区域站点、证书状态服务和客户注册域边界必须分开。
7. 建议处置：与 Verisign Pki 保持两组；逐域确认地区根域后再建立品牌候选。
8. 发布影响：HOLD；narrower 不等于已发布覆盖，本轮不扩大。

### 2.35 Verizon

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/verizon: 2-16。
3. 原始匹配类型/属性：domain 15；无属性。
4. 当前各订阅覆盖：narrower 0/15；普通路由 0，拦截专用 0；没有独立 Verizon 规则。
5. 逐域官方用途证据：Verizon 官方公司资料支持 verizon.com、verizonbusinessfios.com、verizonenterprise.com、verizonfios.com、verizonwireless.com、vzw.com 等现行电信服务族。oath.cloud、oath.com、ouroath.com、uplynk.com、verizondigitalmedia.com、verizonmedia.com 是历史 Verizon Media/Oath 或独立业务线，不能直接并入当前 Verizon；verizon.net 的邮箱服务注释也明确指向 Yahoo 运营边界。
6. 地区与共享云边界：历史资产、内容分发、媒体平台和电信网络混合；不以 Verizon 名称覆盖旧品牌或第三方媒体服务。
7. 建议处置：拆现行 Verizon、Verizon Media/Oath、Yahoo 邮箱历史记录；只保留官方当前电信域候选。
8. 发布影响：HOLD；不把 0/15 的 narrower 记录当作已覆盖。

### 2.36 Western Digital / SanDisk

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/westerndigital: 1-23。
3. 原始匹配类型/属性：domain 23；sandisk.cn 带 @cn。
4. 当前各订阅覆盖：narrower 0/23；普通路由 0，拦截专用 0；没有独立 Western Digital 规则。
5. 逐域官方用途证据：Western Digital 投资者资料支持 WDC/Western Digital 公司与历史品牌；SanDisk 官方站支持 sandisk.com 及其区域站。Western Digital 与 SanDisk 的公司关系已经发生分拆变化，不能把所有 sandisk.* 自动并入 Western Digital。
6. 地区与共享云边界：sandisk.cn 保留中国地区属性；g-technology.com、wd.com、wdc.com 和 SanDisk 区域根域要按现行公司/品牌关系分别审查。
7. 建议处置：WD、Western Digital、SanDisk 分细则；CN 记录保持地区属性；未确认的历史品牌域 HOLD。
8. 发布影响：HOLD；不扩大 0/23 的 narrower 记录。

### 2.37 xTom

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/xtom: 1-12。
3. 原始匹配类型/属性：domain 12；无属性。
4. 当前各订阅覆盖：0/12；普通路由 0，拦截专用 0；没有独立规则。
5. 逐域官方用途证据：xTom 官方站支持 xtom.com 及服务商身份；xtom.au、xtom.de、xtom.ee、xtom.hk、xtom.jp、xtom.nl、xtom.sg、xtom.social、xtom.us 可作为地区站点候选。v.ps、vps.hosting 的现行归属未被官方逐域确认，保持 HOLD。
6. 地区与共享云边界：主机商、VPS、IP 和客户租户是不同边界；不能把服务商域名扩展为客户业务或共享 IP 规则。
7. 建议处置：只确认官方控制面和明确区域站点；VPS/租户命名空间 exact-only 或 HOLD。
8. 发布影响：HOLD；不生成 12 条宽品牌规则。

### 2.38 Yandex

1. 固定上游版本：202612192203；展开源 commit eed93f0164d3309ec4e987dbac484223820e1b14。
2. 源文件/行号：v2fly data/yandex: 4、7、9-117、120-140、143-162；含 include:kinopoisk。
3. 原始匹配类型/属性：domain 139、full 18；cn 1、ads 41、telemetry 18。
4. 当前各订阅覆盖：账本原始记录 157，覆盖分母 155；覆盖 46；普通路由 5，拦截专用 41；没有 Yandex 独立总包。
5. 逐域官方用途证据：Yandex 官方资料支持 yandex.com、yandex.ru、yandex.cloud、yandex.market、yandex-team、Metrica 等产品族；Kinopoisk 应单独处理。yandex-ad.cn 保留 @cn；Ads/Telemetry 记录继续专用。support-uber.com、my-manager-account.com、cabconnect.org、taxaid.org、taxiguru.org、taxitax.org 等相似或历史域不能因出现在 Yandex 标签而视为官方，逐域确认前全部 HOLD。
6. 地区与共享云边界：俄语区服务、云、市场、银行、媒体、出租车、广告和遥测混合；clstorage.net、akamaized.net、S3、static-storage.net 等共享平台只允许精确主机，不扩父域。
7. 建议处置：拆 Yandex 核心、Kinopoisk、Cloud、Market、Bank、Metrica、Ads、Telemetry；保留 @cn；未知与疑似仿冒域不进入普通规则。
8. 发布影响：普通规则 HOLD；41 条 Ads 和 18 条 Telemetry KEEP；不能以 46/155 作为完整 Yandex 发布依据。

## 3. 逐域证据的统一结论

对每个组，官方 URL 只证明该品牌或产品存在，以及少数明确主机的用途。没有被本文件明确列为“已确认核心/产品域”或“源属性明确为 blocker”的源值，均按 HOLD 处理；这包括历史域、营销域、共享 CDN、AWS/Azure/CloudFront/S3 主机、用户租户、DGA/相似域、跨品牌 include 和无法从官方资料逐域确认的短域。

本轮没有把 HOLD 条目写入普通规则，也没有删除当前普通规则中的独立重叠。发布前还必须执行 Ads、PCDN、Privacy、Business Allow、user_rules.yaml、地区和同批次 provenance 检查。

## 4. 官方 URL 索引

下列 URL 均为品牌官方站、官方帮助中心、官方开发者文档或官方投资者资料。URL 证明范围按对应组的第 5 项解释，不替代逐域证据。

| 编号 | 适用组 | 官方 URL |
|---|---|---|
| U01 | Adobe / Adobe Activation | <https://helpx.adobe.com/business/enterprise/manage-services/configure-services/network-endpoints.html> · <https://www.adobe.com/creativecloud.html> |
| U02 | Alphabet | https://abc.xyz/ |
| U03 | Amplitude | <https://amplitude.com/> · <https://www.docs.developers.amplitude.com/> |
| U04 | Anexia | https://www.anexia.com/ |
| U05 | AT&T | https://about.att.com/newsroom/ |
| U06 | BandwagonHost | https://bandwagonhost.com/ |
| U07 | Canva / Affinity | <https://www.canva.com/help/allowlist-domains/> · <https://www.canvastatus.com/> · <https://www.affinity.studio/> |
| U08 | Carrot quest | <https://www.carrotquest.io/> · <https://help.carrotquest.io/> |
| U09 | CloudCone | https://cloudcone.com/ |
| U10 | DuckDuckGo | <https://duckduckgo.com/> · <https://duck.ai/> · <https://spreadprivacy.com/> |
| U11 | Fandom | https://www.fandom.com/ |
| U12 | GIGABYTE / AORUS | <https://www.gigabyte.com/> · <https://www.aorus.com/> |
| U13 | Google Registry | https://www.registry.google/for-partners/ |
| U14 | Group-IB / F.A.C.C.T. 边界 | <https://www.group-ib.com/> · <https://www.facct.ru/> |
| U15 | HPE / AWS 共享云说明 | <https://www.hpe.com/us/en/home.html> · <https://docs.aws.amazon.com/AmazonS3/latest/userguide/VirtualHosting.html> |
| U16 | VK / Mail.ru Group | <https://vk.company/en/> · <https://vk.company/en/products/> |
| U17 | NAVER / LINE 边界 | <https://www.navercorp.com/en/> · <https://www.lycorp.co.jp/en/ir/> |
| U18 | Netlify | <https://www.netlify.com/> · <https://docs.netlify.com/> |
| U19 | Neuralink | https://neuralink.com/ |
| U20 | PCCW / HKT / NOW / Viu | <https://www.pccw.com/> · <https://www.hkt.com/> · <https://www.now.com/> · <https://www.viu.com/> |
| U21 | REG.RU | <https://www.reg.ru/> · <https://www.reg.ru/cloud/> |
| U22 | Rostelecom / Wink | <https://www.rostelecom.ru/> · <https://wink.ru/> |
| U23 | Selectel / VScale | <https://selectel.ru/> · <https://docs.selectel.ru/cloud/object-storage/> · <https://vscale.io/> |
| U24 | SKY Perfect JSAT | <https://www.skyperfectv.co.jp/> · <https://www.skyperfectjsat.space/> |
| U25 | SmarTone | <https://www.smartone.com/> · <https://smartoneholdings.com/> |
| U26 | Snap | <https://snap.com/> · <https://developers.snap.com/snap-kit/> · <https://forbusiness.snapchat.com/advertising/snap-pixel> |
| U27 | Spaceship / SpaceMail | https://www.spaceship.com/ |
| U28 | The Boring Company | https://www.boringcompany.com/ |
| U29 | Timeweb | <https://timeweb.com/> · <https://timeweb.cloud/> |
| U30 | Uber | <https://www.uber.com/> · <https://www.ubereats.com/> |
| U31 | Ubiquiti | <https://ui.com/> · <https://help.ui.com/> |
| U32 | uCoz / uKit | <https://www.ucoz.com/> · <https://www.ukit.com/> |
| U33 | Verisign | <https://www.verisign.com/> · <https://www.verisign.com/domain-name-services/> |
| U34 | Verizon | <https://www.verizon.com/about/> · <https://www.verizon.com/about/news/> |
| U35 | Western Digital / SanDisk | <https://investor.wdc.com/news-events/news-releases> · <https://www.sandisk.com/> |
| U36 | xTom | https://xtom.com/ |
| U37 | Yandex | <https://yandex.com/> · <https://yandex.com/company/> · <https://yandex.com/support/metrica/en/> |

## 5. 可直接合并的 evidence JSON 片段

以下片段只是一份待审核的 registry patch；本轮没有写入 .ruleset/registry/upstream-evidence.json。note 中明确了拆分、共享云和 HOLD 边界，避免把官方品牌页误读成逐域所有权证明。

~~~json
{
  "adobe-activation": {
    "urls": ["https://helpx.adobe.com/business/enterprise/manage-services/configure-services/network-endpoints.html", "https://www.adobe.com/creativecloud.html"],
    "note": "Adobe 官方网络资料只支持当前产品网络要求；上游文件自称用于许可证破解并已冻结。lm.licenses.adobe.com 可作为精确候选，其余旧版/WIP/VIP、第三方或未逐域确认主机保持 HOLD，不生成普通总包。"
  },
  "alphabet": {
    "urls": ["https://abc.xyz/"],
    "note": "Alphabet 官方公司页支持集团与子公司根域。include:google、YouTube、Firebase、Google Play、Google Registry 等必须留在各自细分；@cn、@!cn、Ads、Telemetry 和共享 Google 基础设施保持原属性。"
  },
  "amplitude": {
    "urls": ["https://amplitude.com/", "https://www.docs.developers.amplitude.com/"],
    "note": "Amplitude 官方资料支持产品和 API/CDN 命名空间；源中 21 条带 Ads/Telemetry，必须留在拦截订阅，不能下放普通 Amplitude。"
  },
  "anexia": {
    "urls": ["https://www.anexia.com/"],
    "note": "Anexia 官方站支持公司核心域。include:netcup 单独审计；名称服务器、客户租户和未逐域确认的短域保持 HOLD。"
  },
  "att": {
    "urls": ["https://about.att.com/newsroom/"],
    "note": "AT&T 官方资料支持现行品牌和部分服务根域。DirectTV 已分离；att.cn/attcorp.cn 保留 CN；促销、历史、DNS 和未逐域确认域保持 HOLD。"
  },
  "bandwagonhost": {
    "urls": ["https://bandwagonhost.com/"],
    "note": "官方站支持 BandwagonHost 主品牌；bwh*.net 和状态/实例命名空间未逐域确认，客户主机与共享基础设施保持 HOLD。"
  },
  "canva": {
    "urls": ["https://www.canva.com/help/allowlist-domains/", "https://www.canvastatus.com/", "https://www.affinity.studio/"],
    "note": "Canva 与 Affinity 分细则。AWS S3、serifservices 和 CDN 只保留官方明确的精确主机，禁止扩展共享父域。"
  },
  "carrotquest": {
    "urls": ["https://www.carrotquest.io/", "https://help.carrotquest.io/"],
    "note": "Carrot quest 与 Dashly 拆分。api-*、api.* 等带 Ads 的端点完整留在 Ads；普通产品域逐域确认后再决定。"
  },
  "cloudcone": {
    "urls": ["https://cloudcone.com/"],
    "note": "官方站支持 cloudcone.com 云服务身份；cloudcone.net、cloudc.one、clco.cc 和客户租户未逐域确认，保持 HOLD。"
  },
  "duckduckgo": {
    "urls": ["https://duckduckgo.com/", "https://duck.ai/", "https://spreadprivacy.com/"],
    "note": "只确认官方核心和隐私产品入口；地区、活动、历史和相似拼写域逐域确认前保持 HOLD，不与 Privacy 拦截规则混用。"
  },
  "fandom": {
    "urls": ["https://www.fandom.com/"],
    "note": "Fandom、Wikia、游戏子品牌、Zendesk 和 CDN 分开。fandom.zendesk.com、cursecdn.com、AWS/第三方资源不能因平台关系整体放行。"
  },
  "gigabyte": {
    "urls": ["https://www.gigabyte.com/", "https://www.aorus.com/"],
    "note": "gigabyte.cn/aoruszone.cn 保留 CN；Azure Edgecast 主机只 exact-only，不能扩共享 CDN 父域。"
  },
  "google-registry-tld": {
    "urls": ["https://www.registry.google/for-partners/"],
    "note": "TLD 词条只作为注册局/GeoSite 数据，不直接生成普通 Google Registry 规则；客户注册域和托管站点保持外部归属。"
  },
  "group-ib": {
    "urls": ["https://www.group-ib.com/", "https://www.facct.ru/"],
    "note": "Group-IB 与 F.A.C.C.T. 拆分。f6/facct、反钓鱼、证书、会议和报告域未逐域确认前保持 HOLD。"
  },
  "hpe": {
    "urls": ["https://www.hpe.com/us/en/home.html", "https://docs.aws.amazon.com/AmazonS3/latest/userguide/VirtualHosting.html"],
    "note": "HPE/GreenLake 与 Hewlett-Packard 地区站点逐域审查；hpefonts.s3.amazonaws.com 是共享 S3 精确主机，禁止扩展 S3 父域。"
  },
  "mailru-group": {
    "urls": ["https://vk.company/en/", "https://vk.company/en/products/"],
    "note": "Mail.ru 兼容入口、VK、Dzen、OK、RuStore、VK Play、云和广告/遥测拆分。Ads/Telemetry 完整保留；VK Cloud、租户、DGA 和未知用途域保持 HOLD。"
  },
  "naver": {
    "urls": ["https://www.navercorp.com/en/", "https://www.lycorp.co.jp/en/ir/"],
    "note": "NAVER 与 LINE/LY 拆分；Naver Cloud、Webtoon、Snow、Band 和共享 CDN 逐域核实，include:line 不直接并入 NAVER。"
  },
  "netlify": {
    "urls": ["https://www.netlify.com/", "https://docs.netlify.com/"],
    "note": "Netlify 平台域可逐项候选；AWS Global Accelerator 和 CloudFront 主机只 exact-only，不能扩到共享云父域或客户站点。"
  },
  "neuralink": {
    "urls": ["https://neuralink.com/"],
    "note": "单域官方公司证据成立，可作为 Neuralink 候选；不扩展相似注册域，发布前需补 registry 和构建产物。"
  },
  "pccw": {
    "urls": ["https://www.pccw.com/", "https://www.hkt.com/", "https://www.now.com/", "https://www.viu.com/"],
    "note": "PCCW、HKT、NOW、Viu、Moov 和 CDN 分细则；regexp 和共享媒体资源必须逐域核实。"
  },
  "regru": {
    "urls": ["https://www.reg.ru/", "https://www.reg.ru/cloud/"],
    "note": "reg.ru 与 reg.cloud 有官方产品证据；reg.com 和客户域名保持 HOLD。"
  },
  "rostelecom": {
    "urls": ["https://www.rostelecom.ru/", "https://wink.ru/"],
    "note": "Rostelecom 与 Wink 拆分；sentry.iptv.rt.ru 的 Ads/Telemetry 属性完整保留，地区门户和历史域逐域确认。"
  },
  "selectel": {
    "urls": ["https://selectel.ru/", "https://docs.selectel.ru/cloud/object-storage/", "https://vscale.io/"],
    "note": "只确认 Selectel/VScale 控制面和产品域；Servercore、Haicom、Chipcore、Tehnodom、客户 bucket/CDN 不按父域整体并入。"
  },
  "skyperfect": {
    "urls": ["https://www.skyperfectv.co.jp/", "https://www.skyperfectjsat.space/"],
    "note": "集团/子公司站点可作候选，但广播、卫星、移动、媒体和支付用途仍按产品细分；未列出的合作或 CDN 域保持 HOLD。"
  },
  "smartone": {
    "urls": ["https://www.smartone.com/", "https://smartoneholdings.com/"],
    "note": "只确认 SmarTone 核心和集团域；其他名称相似或合作项目域逐域补官方证据前保持 HOLD。"
  },
  "snap": {
    "urls": ["https://snap.com/", "https://developers.snap.com/snap-kit/", "https://forbusiness.snapchat.com/advertising/snap-pixel"],
    "note": "Snap 普通产品与 snapads.com Ads 分开；impala-media-production.s3.amazonaws.com 只保留精确主机，不扩 S3。"
  },
  "spaceship": {
    "urls": ["https://www.spaceship.com/"],
    "note": "Spaceship 与 SpaceMail 可同批次细分；客户注册域、邮件租户和共享托管空间不归入品牌总包。"
  },
  "theboringcompany": {
    "urls": ["https://www.boringcompany.com/"],
    "note": "boringcompany.com 有直接官方公司证据；只保留单域候选，不扩相似或历史域。"
  },
  "timeweb": {
    "urls": ["https://timeweb.com/", "https://timeweb.cloud/"],
    "note": "先收录控制面和官方产品域；客户站点、对象存储、共享 CDN 和未逐域确认的 tw*/webtm 域保持 HOLD。"
  },
  "uber": {
    "urls": ["https://www.uber.com/", "https://www.ubereats.com/"],
    "note": "Uber 与 Uber Eats 分细则；uber-assets.com 只作为 exact-only 候选，不能由资产域扩宽。"
  },
  "ubiquiti": {
    "urls": ["https://ui.com/", "https://help.ui.com/"],
    "note": "Ubiquiti/UniFi/UISP/AmpliFi/WiFiman 分细则；7 条 @cn 原样保留；ubncloud 等云端按共享边界 exact-only。"
  },
  "ucoz": {
    "urls": ["https://www.ucoz.com/", "https://www.ukit.com/"],
    "note": "uCoz、uKit、uCozmedia、旧产品和用户站点空间拆开；policy_only 不作为普通品牌覆盖。"
  },
  "verisign": {
    "urls": ["https://www.verisign.com/", "https://www.verisign.com/domain-name-services/"],
    "note": "Verisign 公司/注册局与 Verisign PKI 分开；地区根域逐域确认，客户注册域不自动并入。"
  },
  "verizon": {
    "urls": ["https://www.verizon.com/about/", "https://www.verizon.com/about/news/"],
    "note": "只确认当前电信品牌；Oath/Verizon Media/Uplynk 历史资产和 Verizon.net 邮箱运营边界不自动并入。"
  },
  "westerndigital": {
    "urls": ["https://investor.wdc.com/news-events/news-releases", "https://www.sandisk.com/"],
    "note": "Western Digital/WD 与 SanDisk 分拆审计；sandisk.cn 保留 CN；历史品牌和第三方托管域保持 HOLD。"
  },
  "xtom": {
    "urls": ["https://xtom.com/"],
    "note": "xTom 官方站支持服务商核心和地区站点候选；v.ps、vps.hosting、客户 VPS/IP 空间保持 HOLD。"
  },
  "yandex": {
    "urls": ["https://yandex.com/", "https://yandex.com/company/", "https://yandex.com/support/metrica/en/"],
    "note": "Yandex、Kinopoisk、Cloud、Market、Bank、Metrica、Ads、Telemetry 拆分；@cn、Ads、Telemetry 原样保留；相似或疑似仿冒域不进入普通规则。"
  }
}
~~~

## 6. 旁路结论与后续合并条件

- 本批次没有把 38 个组全部判为可发布。可以直接合并到 evidence registry 的是官方 URL 和审计说明；不能直接合并的是普通 canonical 规则、客户端产物和 publication 状态。
- 最接近可新增候选的是 Neuralink、The Boring Company、SKY Perfect、Snap 现有规则、Verisign 的官方核心域、GIGABYTE/AORUS 核心域和 SmarTone 核心域，但仍需逐域 registry 记录与同批次构建。
- 必须继续 HOLD 的高风险组是 Adobe Activation、Alphabet、Mail.ru/VK、NAVER、PCCW、Selectel、Timeweb、uCoz、Yandex，以及所有含共享云/历史资产/用户租户的部分。
- 当前总账本仍未完成。这个旁路报告不会改变 .ruleset/registry/upstream-group-review.json 的 327 个 official-evidence pending、7 个 coverage gap 或 347 个 publication hold；它只为其中的品牌批次补充审计证据和合并建议。
- 合并前必须重新执行 Ads、PCDN、Privacy、Business Allow、user_rules.yaml、地区归属、共享云 exact-only、canonical shrink 迁移、Mihomo/sing-box 编译器和同批次 provenance 门禁。


