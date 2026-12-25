# Round 13 海外品牌与细分订阅全量审计

审计日期：2026-12-19。实际工作树：~/.codex/worktrees/ruleset-main/ruleset。

本文件是证据审计报告。本轮只写本文件，没有改动生产规则、registry、canonical 或任何客户端订阅。

## 1. 固定版本、旧版与当前版

- [Fact] 分类上游固定为 v2fly/domain-list-community@fbb87d2f0aae61a10d7c06287e97bf3ef120f701，归档 SHA-256 为 4a1d0e4960db1d0ef0a5afe9c622fb8e1559227e8e11c86ccabac9f1d1ec9081；所有上游文件和行号均指向这一个快照。
- [Fact] 旧版定义为工作树 HEAD=14cedfb259b9e775145d7df5df29e22e352c0934 中的 canonical 文件；当前版定义为工作树现有文件。当前工作树有大量既有未提交生成结果，当前草稿不能称为已发布版本。
- [Fact] 旧版/当前版只比较同名 canonical 文件；当前新增文件显示为 0 → N。
- [Fact] 上游标签证明列表成员关系。domain 生成后缀匹配，full 生成精确匹配；regexp、keyword 不能直接变成通用客户端域名规则。@cn、@!cn、@ads、@telemetry 必须保留。
- [Inference] 官方产品页可以证明品牌/产品存在；不能单独证明每个 CDN、API、对象存储或第三方客户主机属于该品牌。

### 盘点结果

- 品牌总包：62 个；当前共 6,631 条 canonical 规则，旧版共 6,611 条。
- 品牌成员/产品：144 个唯一名称；当前 Brand Services 为 54 个文件 / 1,019 条规则。
- brand-coverage：1,307 条审核记录，deferred 891；16 个已审核品牌的 unreviewed_brand_rules 均为空。
- category-companies：116 个 company_tags；38 个已有品牌映射，78 个 brand_candidates 未映射。

### brand-coverage.json 与固定快照的 source_records 差异

- [Fact] .ruleset/brand-coverage.json 当前 62 个品牌的 source_records 合计为 6,900；使用同一锁定快照 v2fly/domain-list-community@fbb87d2f0aae61a10d7c06287e97bf3ef120f701，对 .ruleset/cache/v2fly/data 的 source tag 做 include 展开后合计为 8,396，差异为 +1,496。
- [Fact] 27/62 个品牌不一致，35/62 个品牌一致。下表只记录审计口径缺口，不把新增解析记录自动视为可发布记录；固定源文件的逐条行号、属性和匹配范围仍以第 3 节为准，deferred 记录仍以第 7 节为准。
- [Inference] brand-coverage.json 的 source_records 是旧生成结果或与当前固定快照不一致的中间产物；在重新生成 coverage 前，不能用它单独判断上游是否没有该记录。

| 品牌 / source tag | brand-coverage.json | 固定快照展开 | 差异 | 审计处置 |
|---|---:|---:|---:|---|
| Google / google | 1,051 | 1,136 | +85 | 以第 3 节固定行号审计；不因差异扩大订阅。 |
| Apple / apple | 1,703 | 1,708 | +5 | 以第 3 节固定行号审计；APNs 另按特殊资源统计。 |
| Amazon / amazon | 251 | 253 | +2 | 保持 AWS/Amazon 共享云边界。 |
| Microsoft / microsoft | 746 | 767 | +21 | 保持产品、地区和 Azure 租户边界。 |
| Meta / meta | 554 | 559 | +5 | 保持现有品牌与用途重叠。 |
| Adobe / adobe | 122 | 260 | +138 | 保持 Adobe CN 与品牌总包范围；不按差异扩大辅助主机。 |
| Mozilla / mozilla | 73 | 77 | +4 | 保持现有产品成员范围。 |
| Atlassian / atlassian | 10 | 11 | +1 | 保持现有产品成员范围。 |
| Samsung / samsung | 25 | 27 | +2 | 保持 Samsung CN 和支付用途边界。 |
| NVIDIA / nvidia | 63 | 66 | +3 | 保持 NVIDIA CN 范围。 |
| Cloudflare / cloudflare | 70 | 76 | +6 | 保持 CDN、Workers、R2 的共享云窄范围。 |
| Hetzner / hetzner | 14 | 15 | +1 | 保持托管服务与客户租户边界。 |
| Akamai / akamai | 80 | 81 | +1 | 保持 CDN 与客户源站边界。 |
| Yahoo / yahoo | 170 | 178 | +8 | 保持 Yahoo CN 和国际品牌范围。 |
| Duolingo / duolingo | 2 | 5 | +3 | 保持 Duolingo CN 与产品范围。 |
| Kakao / kakao | 20 | 57 | +37 | 相关 deferred 记录继续暂缓，不自动补入。 |
| Intuit / intuit | 9 | 35 | +26 | 相关 deferred 记录继续暂缓，不自动补入。 |
| Pearson / pearson | 35 | 93 | +58 | 地区、考试和业务入口仍按 deferred 处理。 |
| Logitech / logitech | 6 | 13 | +7 | 相关 deferred 记录继续暂缓，不自动补入。 |
| Razer / razer | 2 | 9 | +7 | 相关 deferred 记录继续暂缓，不自动补入。 |
| Blender / blender | 1 | 3 | +2 | 相关 deferred 记录继续暂缓，不自动补入。 |
| Zscaler / zscaler | 1 | 17 | +16 | 自用主机与平台边界未足够核实，继续 deferred。 |
| BMW / bmw | 5 | 730 | +725 | 以第 7 节 596 条 deferred 逐条台账为准，不按品牌名扩大。 |
| Volvo / volvo | 5 | 211 | +206 | 以第 7 节 96 条 deferred 逐条台账为准，不按品牌名扩大。 |
| Bridgestone / bridgestone | 2 | 98 | +96 | 以第 7 节 46 条 deferred 逐条台账为准，不按品牌名扩大。 |
| Vercel / vercel | 2 | 27 | +25 | 继续区分自用服务与客户平台命名空间。 |
| Zendesk / zendesk | 0 | 6 | +6 | 相关 deferred 记录继续暂缓，不自动补入。 |

[Fact] 这 27 个差异不会改变本报告的 62 个品牌、144 个成员/产品、891 条 deferred 和 78 个 brand_candidates 盘点；它们只修正了 coverage 记录数与固定快照之间的可追溯性说明。

## 2. 处置规则

| 标记 | 含义 | 发布影响 |
|---|---|---|
| KEEP+OVERLAP | [Fact] 品牌/产品用途有来源；同一主机独立满足多个普通订阅时保留全部成员。 | 保留所有适用订阅；排序只交给 overlap policy。 |
| KEEP+REGION | [Fact] 有地区成员或区域属性。 | 保留地区细则和国际总包各自范围。 |
| SPLIT-SHARED | [Inference] 云、CDN、对象存储、客户租户或多产品共享命名空间。 | 保留窄范围；不能用命中证明第三方品牌或新增宽后缀。 |
| ADD-CANDIDATE | [Fact] 上游有独立品牌记录，且现有证据足以进入下一轮目录。 | 只允许未来增量加入；本轮不改生产。 |
| DEFER | [Unknown] 运营方、用途、地区或客户边界未核实。 | 保持当前范围。 |

## 3. 62 个现有海外品牌总包

每行包含固定源文件的直接行号范围、解析后的记录数、匹配类型与属性统计。产品成员在下一节逐项展开。

| 品牌 / source tag | 固定上游源与属性 | 旧版 → 当前 | 地区成员 | 官方用途与边界 | 处置 / 发布影响 |
|---|---|---:|---|---|---|
| **Google** / google | google: direct lines 22,25,28,31,34,37,40,43,46,49,52,55,58-248,251-531,535,538-591,597-603,609-707; resolved 1136; domain=889, full=245, regexp=2; attrs @!cn=7, @ads=55, @cn=126, @telemetry=5; files 19 | 811 → 826；Δ +15 / -0 | Google CN | BR25；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 [Fact] portable unsupported=2 条，保留在 coverage 记录。 | KEEP+REGION |
| **Apple** / apple | apple: direct lines 13-933 (857 lines); resolved 1708; domain=1455, full=253; attrs @ads=5, @cn=302; files 12 | 1,428 → 1,430；Δ +2 / -0 | Apple CDN CN, Apple CN | BR07；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Amazon** / amazon | amazon: direct lines 9,12,15,18,21,23-124,127,130,133,135-136,139-140; resolved 253; domain=238, full=12, regexp=3; attrs @ads=2, @cn=57; files 8 | 242 → 242 | AWS CN, Amazon CN | BR06；[Fact] Amazon and AWS are separate product uses. [Inference] amazonaws.com and cloudfront.net are shared AWS namespaces, not Amazon retail proof. [Fact] portable unsupported=3 条，保留在 coverage 记录。 | SPLIT-SHARED |
| **Microsoft** / microsoft | microsoft: direct lines 11,14,17,20,23,25-62,65-66,69-305,308-317,320-323,327-329,333-379; resolved 767; domain=645, full=122; attrs @ads=7, @cn=189, @telemetry=17; files 14 | 642 → 645；Δ +3 / -0 | Azure CN, Bing CN, Microsoft CN, Windows Update CN | BR37；[Fact] Microsoft pages support the named products. [Inference] Azure service parents can carry customer tenants; keep narrow selectors. | KEEP+REGION |
| **Meta** / meta | meta: direct lines 10-11; resolved 559; domain=557, full=2; attrs @ads=5; files 9 | 553 → 553 | 无独立地区成员 | BR36；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Sony** / sony | sony: direct lines 5,8-10,13-14,16-110; resolved 120; domain=120; attrs none; files 3 | 120 → 120 | 无独立地区成员 | BR48；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Adobe** / adobe | adobe: direct lines 4-71,74-75,78-79,82-86,89-106,109-115,118-131,134-136,139,142,145-147; resolved 260; domain=126, full=134; attrs @ads=3, @cn=1, @telemetry=1; files 3 | 122 → 122 | Adobe CN | BR04；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Mozilla** / mozilla | mozilla: direct lines 7-62,65-66,69-70; resolved 77; domain=70, full=7; attrs @ads=2, @telemetry=2; files 3 | 67 → 67 | 无独立地区成员 | BR38；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Atlassian** / atlassian | atlassian: direct lines 3-11; resolved 11; domain=11; attrs none; files 2 | 10 → 10 | 无独立地区成员 | BR08；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Cisco** / cisco | cisco: direct lines 4,6-91,94-101,104-107,110-111,113-114,117-118; resolved 121; domain=119, full=2; attrs @cn=4; files 2 | 121 → 121 | Cisco CN | BR15；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Oracle** / oracle | oracle: direct lines 2,7-18; resolved 19; domain=19; attrs none; files 3 | 19 → 19 | 无独立地区成员 | BR41；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **IBM** / ibm | ibm: direct lines 4,7,10,12-20; resolved 20; domain=20; attrs none; files 2 | 20 → 20 | 无独立地区成员 | BR28；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Broadcom** / broadcom | broadcom: direct lines 1; resolved 105; domain=104, full=1; attrs @cn=1; files 2 | 105 → 105 | Broadcom CN | BR13；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Samsung** / samsung | samsung: direct lines 2,5,7-31; resolved 27; domain=27; attrs @ads=2, @cn=4; files 1 | 25 → 25 | Samsung CN | BR47；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Intel** / intel | intel: direct lines 3-151,153-272,275; resolved 287; domain=287; attrs @cn=1; files 2 | 287 → 287 | Intel CN | BR29；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **NVIDIA** / nvidia | nvidia: direct lines 3-62,64-65,68; resolved 66; domain=63, full=3; attrs @cn=4; files 2 | 62 → 62 | NVIDIA CN | BR39；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **AMD** / amd | amd: direct lines 1-5,7; resolved 6; domain=5, full=1; attrs @cn=1; files 1 | 5 → 5 | AMD CN | BR01；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Dell** / dell | dell: direct lines 2,5-41,43-183,185-214,216; resolved 210; domain=209, full=1; attrs @cn=7; files 1 | 209 → 209 | Dell CN | BR19；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **HP** / hp | hp: direct lines 2-158,160; resolved 158; domain=157, full=1; attrs @cn=1; files 1 | 158 → 158 | HP CN | BR26；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Tesla** / tesla | tesla: direct lines 1-11; resolved 11; domain=11; attrs @cn=4; files 1 | 11 → 11 | Tesla CN | BR51；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Canon** / canon | canon: direct lines 2,4-73; resolved 71; domain=71; attrs @cn=2; files 1 | 71 → 71 | Canon CN | BR14；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **ASUS** / asus | asus: direct lines 1-4; resolved 4; domain=4; attrs @cn=1; files 1 | 4 → 4 | ASUS CN | BR02；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **LG** / lg | lg: direct lines 1-9,11; resolved 10; domain=9, full=1; attrs none; files 1 | 10 → 10 | 无独立地区成员 | BR33；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Qualcomm** / qualcomm | qualcomm: direct lines 1-47,50,52; resolved 49; domain=48, full=1; attrs @cn=6; files 1 | 49 → 49 | Qualcomm CN | BR44；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Synology** / synology | synology: direct lines 1-5,7-8,11-23; resolved 20; domain=20; attrs @cn=2; files 1 | 20 → 20 | Synology CN | BR50；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **QNAP** / qnap | qnap: direct lines 2-5,8-11; resolved 8; domain=8; attrs @cn=4; files 1 | 8 → 8 | QNAP CN | BR43；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Cloudflare** / cloudflare | cloudflare: direct lines 4-58; resolved 76; domain=76; attrs @cn=19, @telemetry=2; files 3 | 71 → 71 | Cloudflare CN | BR17；[Fact] Cloudflare offers CDN, Workers and R2. [Inference] customer namespaces are shared; current exclude_roots are the right boundary. | SPLIT-SHARED |
| **Zoom** / zoom | zoom: direct lines 1-3; resolved 3; domain=3; attrs none; files 1 | 3 → 3 | Zoom CN | BR59；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Notion** / notion | notion: direct lines 1-7; resolved 7; domain=7; attrs none; files 1 | 7 → 7 | 无独立地区成员 | BR40；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Zoho** / zoho | zoho: direct lines 1-13; resolved 13; domain=13; attrs none; files 1 | 13 → 13 | 无独立地区成员 | BR58；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Salesforce** / salesforce | salesforce: direct lines 1-41; resolved 41; domain=41; attrs none; files 1 | 41 → 41 | 无独立地区成员 | BR46；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Autodesk** / autodesk | autodesk: direct lines 1-558; resolved 558; domain=558; attrs none; files 1 | 558 → 558 | 无独立地区成员 | BR09；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **DigitalOcean** / digitalocean | digitalocean: direct lines 1-6; resolved 6; domain=6; attrs none; files 1 | 6 → 6 | 无独立地区成员 | BR20；[Fact] DigitalOcean offers cloud infrastructure. [Inference] customer workloads are not DigitalOcean products. | SPLIT-SHARED |
| **Vultr** / vultr | vultr: direct lines 1; resolved 1; domain=1; attrs none; files 1 | 1 → 1 | 无独立地区成员 | BR55；[Fact] Vultr offers cloud infrastructure. [Inference] customer workloads need separate host evidence. | SPLIT-SHARED |
| **Hetzner** / hetzner | hetzner: direct lines 1-14,17; resolved 15; domain=14, full=1; attrs @ads=1, @telemetry=1; files 1 | 14 → 14 | 无独立地区成员 | BR27；[Fact] Hetzner offers cloud and hosting. [Inference] customer workloads need separate host evidence. | SPLIT-SHARED |
| **Akamai** / akamai | akamai: direct lines 1-81; resolved 81; domain=81; attrs @cn=11, @telemetry=1; files 1 | 80 → 80 | Akamai CN | BR05；[Fact] Akamai offers CDN and edge delivery. [Inference] delivery namespaces are shared infrastructure. | SPLIT-SHARED |
| **Fastly** / fastly | fastly: direct lines 1-9; resolved 9; domain=9; attrs none; files 1 | 9 → 9 | 无独立地区成员 | BR23；[Fact] Fastly offers edge delivery and security. [Inference] edge namespaces are shared infrastructure. | SPLIT-SHARED |
| **Yahoo** / yahoo | yahoo: direct lines 4,6-154,157-175,177,180-182; resolved 178; domain=177, full=1; attrs @ads=3, @cn=2; files 2 | 170 → 170 | Yahoo CN | BR56；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **SpaceX** / spacex | spacex: direct lines 1-2; resolved 2; domain=2; attrs none; files 1 | 2 → 2 | 无独立地区成员 | BR49；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Figma** / figma | figma: direct lines 1; resolved 1; domain=1; attrs none; files 1 | 1 → 1 | 无独立地区成员 | BR24；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Evernote** / evernote | evernote: direct lines 1; resolved 1; domain=1; attrs none; files 1 | 1 → 1 | 无独立地区成员 | BR22；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Coursera** / coursera | coursera: direct lines 1-4; resolved 4; domain=4; attrs none; files 1 | 4 → 4 | 无独立地区成员 | BR18；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **edX** / edx | edx: direct lines 1-2; resolved 2; domain=2; attrs none; files 1 | 2 → 2 | 无独立地区成员 | BR62；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Duolingo** / duolingo | duolingo: direct lines 1-2,5-7; resolved 5; domain=5; attrs @ads=3, @cn=1, @telemetry=2; files 1 | 2 → 2 | Duolingo CN | BR21；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Mapbox** / mapbox | mapbox: direct lines 1-2; resolved 2; domain=2; attrs @cn=1; files 1 | 2 → 2 | Mapbox CN | BR35；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **CloudConvert** / cloudconvert | cloudconvert: direct lines 1; resolved 1; domain=1; attrs none; files 1 | 1 → 1 | 无独立地区成员 | BR16；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Kakao** / kakao | kakao: direct lines 3-12,16-20,24-26,30-32,36-55,59-64,68-70,74-76,80-83; resolved 57; domain=57; attrs none; files 1 | 27 → 27 | 无独立地区成员 | BR31；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Intuit** / intuit | intuit: direct lines 1,3-36; resolved 35; domain=35; attrs none; files 1 | 9 → 9 | 无独立地区成员 | BR30；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Pearson** / pearson | pearson: direct lines 1-93; resolved 93; domain=93; attrs @cn=1; files 1 | 45 → 45 | Pearson CN | BR42；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Acer** / acer | acer: direct lines 1-3; resolved 3; domain=3; attrs @cn=1; files 1 | 3 → 3 | Acer CN | BR03；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Logitech** / logitech | logitech: direct lines 1-13; resolved 13; domain=13; attrs none; files 1 | 6 → 6 | Logitech CN | BR34；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Razer** / razer | razer: direct lines 1-9; resolved 9; domain=9; attrs @cn=3; files 1 | 4 → 4 | Razer CN | BR45；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Zotero** / zotero | zotero: direct lines 1; resolved 1; domain=1; attrs none; files 1 | 1 → 1 | 无独立地区成员 | BR60；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Khan Academy** / khanacademy | khanacademy: direct lines 1-2; resolved 2; domain=2; attrs none; files 1 | 4 → 4 | 无独立地区成员 | BR32；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Udemy** / udemy | udemy: direct lines 1-2; resolved 2; domain=2; attrs none; files 1 | 2 → 2 | 无独立地区成员 | BR52；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Blender** / blender | blender: direct lines 1-3; resolved 3; domain=3; attrs none; files 1 | 1 → 1 | 无独立地区成员 | BR11；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **Zscaler** / zscaler | zscaler: direct lines 2-18; resolved 17; domain=17; attrs none; files 1 | 7 → 7 | 无独立地区成员 | BR61；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |
| **BMW** / bmw | bmw: direct lines 4,6-448,451-481,484-517,520-525; resolved 730; domain=730; attrs @cn=3; files 2 | 147 → 147 | BMW CN | BR10；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Volvo** / volvo | volvo: direct lines 2,4-212,215; resolved 211; domain=211; attrs @cn=6; files 1 | 114 → 114 | Volvo CN | BR54；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Bridgestone** / bridgestone | bridgestone: direct lines 2,4-74,77,80-102,105-106; resolved 98; domain=98; attrs @cn=3; files 1 | 57 → 57 | Bridgestone CN | BR12；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+REGION |
| **Vercel** / vercel | vercel: direct lines 1-27; resolved 27; domain=27; attrs none; files 1 | 10 → 10 | 无独立地区成员 | BR53；[Fact] Vercel offers deployment/platform services. [Inference] customer namespaces need tenant-aware handling. | SPLIT-SHARED |
| **Zendesk** / zendesk | zendesk: direct lines 1-6; resolved 6; domain=6; attrs none; files 1 | 7 → 7 | 无独立地区成员 | BR57；[Fact] 官方品牌/产品页支持品牌存在。[Unknown] 未逐主机证明的辅助域名不能当成专属品牌入口。 | KEEP+OVERLAP |

[Fact] 62 个总包都仍然存在；没有足以删除整个品牌总包的证据。删除总包会压扁品牌、产品、地区和共享用途边界。

## 4. 144 个现有品牌成员、产品与细分订阅

Source / line 对显式产品指向 business-catalog.json 条目和固定上游源；对继承成员指向所属品牌 source tag 的固定行号范围。继承成员没有产品级官方主机证明时，报告明确标为 Unknown。

| 所属品牌 | 成员 / 产品 | Source / line | 旧版 → 当前；用途类别 | 官方用途、地区与共享云边界 | 处置 |
|---|---|---|---:|---|---|
| Google | **Android** | inherited from google: direct lines 22,25,28,31,34,37,40,43,46,49,52,55,58-248,251-531,535,538-591,597-603,609-707; resolved 1136; domain=889, full=245, regexp=2; attrs @!cn=7, @ads=55, @cn=126, @telemetry=5; files 19 | 4 → 4; Developer | [Fact] 当前成员来自 google 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Google | **Blogspot** | business-catalog.json:L2107; tag blogspot; blogspot:2-3,6-78,81 | 0 → 76 (Δ +76 / -0 ); Brand Services | [Fact] 官方证据：www.blogger.com。 Google Blogger 使用 Blogspot 发布域名；保留上游 Blogspot 国家/地区后缀作为独立细则。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP; additive draft |
| Google | **Dart** | inherited from google: direct lines 22,25,28,31,34,37,40,43,46,49,52,55,58-248,251-531,535,538-591,597-603,609-707; resolved 1136; domain=889, full=245, regexp=2; attrs @!cn=7, @ads=55, @cn=126, @telemetry=5; files 19 | 3 → 3; Developer | [Fact] 当前成员来自 google 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Google | **Fastlane** | inherited from google: direct lines 22,25,28,31,34,37,40,43,46,49,52,55,58-248,251-531,535,538-591,597-603,609-707; resolved 1136; domain=889, full=245, regexp=2; attrs @!cn=7, @ads=55, @cn=126, @telemetry=5; files 19 | 2 → 2; Developer | [Fact] 当前成员来自 google 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Google | **Firebase** | inherited from google: direct lines 22,25,28,31,34,37,40,43,46,49,52,55,58-248,251-531,535,538-591,597-603,609-707; resolved 1136; domain=889, full=245, regexp=2; attrs @!cn=7, @ads=55, @cn=126, @telemetry=5; files 19 | 18 → 18; Developer | [Fact] 当前成员来自 google 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Google | **Flutter** | inherited from google: direct lines 22,25,28,31,34,37,40,43,46,49,52,55,58-248,251-531,535,538-591,597-603,609-707; resolved 1136; domain=889, full=245, regexp=2; attrs @!cn=7, @ads=55, @cn=126, @telemetry=5; files 19 | 3 → 3; Developer | [Fact] 当前成员来自 google 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Google | **Gmail** | business-catalog.json:L1521; manual official host; no fixed V2Fly record; manual official host | 2 → 2; Brand Services | [Fact] 官方证据：support.google.com/a/answer/2589954?hl=en。 Google Workspace 官方网络要求中的邮件服务入口；共享认证和静态资源可能继续使用其他 Google 主机。 [Fact] 主要由人工官方主机锚点提供，固定 V2Fly 没有对应记录。 | KEEP+OVERLAP |
| Google | **Golang** | inherited from google: direct lines 22,25,28,31,34,37,40,43,46,49,52,55,58-248,251-531,535,538-591,597-603,609-707; resolved 1136; domain=889, full=245, regexp=2; attrs @!cn=7, @ads=55, @cn=126, @telemetry=5; files 19 | 8 → 8; Developer | [Fact] 当前成员来自 google 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Google | **Google AI** | business-catalog.json:L1074; manual official host; no fixed V2Fly record; manual official host | 113 → 146 (Δ +33 / -0 ); AI Intl, Brand Services | [Fact] 官方证据：aiplatform.googleapis.com/$discovery/rest?version=v1。 包含 AI Platform API v1 的全球和地区服务地址，以及 Google Gemini App 官方防火墙允许列表。新增防火墙主机只表示 Gemini 网络要求，不代表这些端点专供 Gemini 或可独立证明所有权；全部保持精确匹配。 [Fact] 主要由人工官方主机锚点提供，固定 V2Fly 没有对应记录。 | KEEP+OVERLAP; additive draft |
| Google | **Google Account** | business-catalog.json:L1503; manual official host; no fixed V2Fly record; manual official host | 1 → 2 (Δ +1 / -0 ); Brand Services | [Fact] 官方证据：support.google.com/a/answer/2589954?hl=en。 Google Workspace 网络要求提供通用账号入口；Android Enterprise 网络要求还列出 accounts.youtube.com 作为特定认证域。认证通常由多个 Google 产品共用。 [Fact] 主要由人工官方主机锚点提供，固定 V2Fly 没有对应记录。 | KEEP+OVERLAP; additive draft |
| Google | **Google CN** | inherited from google: direct lines 22,25,28,31,34,37,40,43,46,49,52,55,58-248,251-531,535,538-591,597-603,609-707; resolved 1136; domain=889, full=245, regexp=2; attrs @!cn=7, @ads=55, @cn=126, @telemetry=5; files 19 | 21 → 21; Foreign Direct | [Fact] 当前成员来自 google 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Google | **Google Docs** | business-catalog.json:L1553; manual official host; no fixed V2Fly record; manual official host | 1 → 1; Brand Services | [Fact] 官方证据：support.google.com/a/answer/2589954?hl=en。 Google Workspace 官方网络要求中的文档入口；表格和演示文稿使用同一文档主机。 [Fact] 主要由人工官方主机锚点提供，固定 V2Fly 没有对应记录。 | KEEP+OVERLAP |
| Google | **Google Drive** | business-catalog.json:L1537; manual official host; no fixed V2Fly record; manual official host | 2 → 2; Brand Services | [Fact] 官方证据：support.google.com/a/answer/2589954?hl=en。 Google Workspace 官方网络要求中的 Drive 入口；共享 Google API、账号和内容分发主机未按 Drive 独占处理。 [Fact] 主要由人工官方主机锚点提供，固定 V2Fly 没有对应记录。 | KEEP+OVERLAP |
| Google | **Google FCM** | business-catalog.json:L1584; tag googlefcm; googlefcm:1-12 | 12 → 12; Brand Services | [Fact] 官方证据：about.google/products。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Google | **Google Meet** | business-catalog.json:L2027; manual official host; no fixed V2Fly record; manual official host | 3 → 3; Brand Services, Communication | [Fact] 官方证据：support.google.com/a/answer/1279090?hl=en。 会议入口及媒体服务。 [Fact] 主要由人工官方主机锚点提供，固定 V2Fly 没有对应记录。 | KEEP+OVERLAP |
| Google | **Google News** | inherited from google: direct lines 22,25,28,31,34,37,40,43,46,49,52,55,58-248,251-531,535,538-591,597-603,609-707; resolved 1136; domain=889, full=245, regexp=2; attrs @!cn=7, @ads=55, @cn=126, @telemetry=5; files 19 | 1 → 1; News Intl | [Fact] 当前成员来自 google 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Google | **Google Pay Wallet** | inherited from google: direct lines 22,25,28,31,34,37,40,43,46,49,52,55,58-248,251-531,535,538-591,597-603,609-707; resolved 1136; domain=889, full=245, regexp=2; attrs @!cn=7, @ads=55, @cn=126, @telemetry=5; files 19 | 3 → 3; Payments Intl | [Fact] 当前成员来自 google 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Google | **Google Play** | business-catalog.json:L1577; tag google-play; google-play:1-7,12,14,16 | 7 → 7; Brand Services | [Fact] 官方证据：about.google/products。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Google | **Google Registry** | business-catalog.json:L2116; tag google-registry; google-registry:1-3,5-14 | 0 → 13 (Δ +13 / -0 ); Brand Services | [Fact] 官方证据：www.registry.google。 Google Registry 的域名注册服务及其顶级域名入口。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP; additive draft |
| Google | **Google Scholar** | business-catalog.json:L1591; tag google-scholar; google-scholar:1-76 | 75 → 75; Academic, Brand Services | [Fact] 官方证据：about.google/products。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Google | **Google Search** | business-catalog.json:L1565; manual official host; no fixed V2Fly record; manual official host | 1 → 1; Brand Services | [Fact] 官方证据：www.google.com/supported_domains。 Google 官方支持地区列表确认搜索主站；此细则只覆盖该入口主机。 [Fact] 主要由人工官方主机锚点提供，固定 V2Fly 没有对应记录。 | KEEP+OVERLAP |
| Google | **Google Trust Services** | inherited from google: direct lines 22,25,28,31,34,37,40,43,46,49,52,55,58-248,251-531,535,538-591,597-603,609-707; resolved 1136; domain=889, full=245, regexp=2; attrs @!cn=7, @ads=55, @cn=126, @telemetry=5; files 19 | 5 → 5; Certificates | [Fact] 当前成员来自 google 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Google | **Kaggle** | business-catalog.json:L2069; tag kaggle; kaggle:1-4 | 4 → 4; Brand Services | [Fact] 官方证据：about.google/products。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Google | **Open Source Insights** | business-catalog.json:L2125; tag opensourceinsights; opensourceinsights:1-4 | 0 → 4 (Δ +4 / -0 ); Brand Services, Developer | [Fact] 官方证据：deps.dev。 Google Open Source Insights / deps.dev 的依赖关系与软件供应链分析服务。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP; additive draft |
| Google | **Polymer** | inherited from google: direct lines 22,25,28,31,34,37,40,43,46,49,52,55,58-248,251-531,535,538-591,597-603,609-707; resolved 1136; domain=889, full=245, regexp=2; attrs @!cn=7, @ads=55, @cn=126, @telemetry=5; files 19 | 2 → 2; Developer | [Fact] 当前成员来自 google 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Google | **V8** | inherited from google: direct lines 22,25,28,31,34,37,40,43,46,49,52,55,58-248,251-531,535,538-591,597-603,609-707; resolved 1136; domain=889, full=245, regexp=2; attrs @!cn=7, @ads=55, @cn=126, @telemetry=5; files 19 | 2 → 2; Developer | [Fact] 当前成员来自 google 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Google | **YouTube** | inherited from google: direct lines 22,25,28,31,34,37,40,43,46,49,52,55,58-248,251-531,535,538-591,597-603,609-707; resolved 1136; domain=889, full=245, regexp=2; attrs @!cn=7, @ads=55, @cn=126, @telemetry=5; files 19 | 177 → 177; Media Intl | [Fact] 当前成员来自 google 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Google | **YouTube Music** | inherited from google: direct lines 22,25,28,31,34,37,40,43,46,49,52,55,58-248,251-531,535,538-591,597-603,609-707; resolved 1136; domain=889, full=245, regexp=2; attrs @!cn=7, @ads=55, @cn=126, @telemetry=5; files 19 | 2 → 2; Media Intl | [Fact] 当前成员来自 google 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Apple | **APNs** | 特殊资源 .ruleset/apns.txt:L1-L13 与 .ruleset/apns-report.json；source_rules=13；DOMAIN=1、DOMAIN-SUFFIX=3、IPv4=5、IPv6=4；policy=direct；各客户端均有 APNs 输出文件 | 13 → 13 条源规则（domain 4 + IP 9）；不计入 canonical | [Fact] Apple 企业网络文档列出 APNs 主机、端口和地址范围。[Unknown] 这些服务地址不用于推断地区，也不把 Apple 的共享辅助主机全部归入 APNs。 | KEEP+OVERLAP |
| Apple | **App Store** | business-catalog.json:L1806; roots app-store.wang,appe-store.com,appleappstore.net,appleappstore.tv,appsto.re,appstore.co.id,appstore.hk,appstore.my,appstore.ph,asto.re,tvappstore.net,apple-appstore.cn,appleappstore.cn,appstoreapple.cn; apple:110-123 | 18 → 18; Brand Services | [Fact] 官方证据：support.apple.com/en-us/101555。 App Store 入口和中国区清单标注的应用下载主机。共用的 iTunes、图片和账户域名不整段纳入。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Apple | **Apple Account** | business-catalog.json:L1940; manual official host; no fixed V2Fly record; manual official host | 5 → 5; Brand Services | [Fact] 官方证据：support.apple.com/en-us/101555。 Apple 账户登录与认证，多种应用共用。 [Fact] 主要由人工官方主机锚点提供，固定 V2Fly 没有对应记录。 | KEEP+OVERLAP |
| Apple | **Apple CDN CN** | inherited from apple: direct lines 13-933 (857 lines); resolved 1708; domain=1455, full=253; attrs @ads=5, @cn=302; files 12 | 37 → 37; Foreign Direct | [Fact] 当前成员来自 apple 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Apple | **Apple CN** | inherited from apple: direct lines 13-933 (857 lines); resolved 1708; domain=1455, full=253; attrs @ads=5, @cn=302; files 12 | 124 → 124; Foreign Direct | [Fact] 当前成员来自 apple 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Apple | **Apple Developer** | business-catalog.json:L1598; tag apple-dev; apple-dev:4,7,10,13-19,22,25,28-30,33,36-45,48,51-58,61,64-66,69,71-73; swift:1-4 | 33 → 33; Brand Services, Developer | [Fact] 官方证据：www.apple.com/services。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Apple | **Apple Intelligence** | inherited from apple: direct lines 13-933 (857 lines); resolved 1708; domain=1455, full=253; attrs @ads=5, @cn=302; files 12 | 5 → 5; AI Intl | [Fact] 当前成员来自 apple 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Apple | **Apple Maps** | business-catalog.json:L1925; roots apple-mapkit.com; apple-dev:33,36-45 | 2 → 2; Brand Services | [Fact] 官方证据：maps.apple.com。 地图和 MapKit，不扩大到所有定位服务。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Apple | **Apple Music** | inherited from apple: direct lines 13-933 (857 lines); resolved 1708; domain=1455, full=253; attrs @ads=5, @cn=302; files 12 | 11 → 11; Media Intl | [Fact] 当前成员来自 apple 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Apple | **Apple News** | inherited from apple: direct lines 13-933 (857 lines); resolved 1708; domain=1455, full=253; attrs @ads=5, @cn=302; files 12 | 1 → 1; News Intl | [Fact] 当前成员来自 apple 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Apple | **Apple Pay** | business-catalog.json:L1882; roots apple-pay.com,apple-pay.rs,apple-pay.wang,applepay.berlin,applepay.co.rs,applepay.com.tw,applepay.hamburg,applepay.hk,applepay.info,applepay.jp,applepay.rs,applepay.tv,applepaycash.net,applepaycash.tv,applepaymerchantsupplies.info,applepaysupplies.berlin,applepaysupplies.com,applepaysupplies.info,applepaysupplies.net,applepaysupplies.tv,applewallet.com,applewallet.tv; apple:169-180,183-186,188,190-194 | 24 → 24; Brand Services | [Fact] 官方证据：developer.apple.com/documentation/applepayontheweb/setting-up-your-server。 生产支付网关。测试和商户验证回调地址不纳入。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Apple | **Apple Podcasts** | inherited from apple: direct lines 13-933 (857 lines); resolved 1708; domain=1455, full=253; attrs @ads=5, @cn=302; files 12 | 2 → 2; Media Intl | [Fact] 当前成员来自 apple 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Apple | **Apple TV Plus** | inherited from apple: direct lines 13-933 (857 lines); resolved 1708; domain=1455, full=253; attrs @ads=5, @cn=302; files 12 | 8 → 8; Media Intl | [Fact] 当前成员来自 apple 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Apple | **AppleUpdate** | business-catalog.json:L2137; tag apple-update; apple-update:3-23 | 5 → 22 (Δ +21 / -4 ); AppleUpdate Direct, Brand Services | [Fact] 官方证据：support.apple.com/en-us/101555。 Apple 软件更新服务；保留上游更新主机与已审核的直连主机。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP; additive draft |
| Apple | **FaceTime** | business-catalog.json:L1968; roots facetime.net; apple:638 | 2 → 2; Brand Services, Communication | [Fact] 官方证据：facetime.apple.com。 FaceTime 通话邀请，媒体流可能使用其他共享地址。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Apple | **HomeKit** | business-catalog.json:L2005; manual official host; no fixed V2Fly record; manual official host | 1 → 1; Brand Services | [Fact] 官方证据：github.com/apple/HomeKitADK/blob/master/HAP/HAPIPServiceDiscovery.c。 只用于可见的局域网 Bonjour 配件发现名称，建议直连。多数客户端看不到 mDNS，不覆盖配件数据流或 iCloud。 [Fact] 主要由人工官方主机锚点提供，固定 V2Fly 没有对应记录。 | KEEP+OVERLAP |
| Apple | **Itunes** | inherited from apple: direct lines 13-933 (857 lines); resolved 1708; domain=1455, full=253; attrs @ads=5, @cn=302; files 12 | 48 → 48; Media Intl | [Fact] 当前成员来自 apple 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Apple | **Shazam** | business-catalog.json:L2017; roots shazam.com; apple:474 | 1 → 1; Brand Services, Media Intl | [Fact] 官方证据：www.apple.com/services。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Apple | **Siri** | business-catalog.json:L1847; roots siri.com,applesiri.cn,guzzoni.smoot.apple.com,guzzoni-apple-com.v.aaplimg.com; apple:577,703,862,864 | 6 → 6; Brand Services | [Fact] 官方证据：support.apple.com/en-us/101555。 Siri 和听写请求。共享搜索服务不按 Siri 独占处理。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Apple | **Swift** | inherited from apple: direct lines 13-933 (857 lines); resolved 1708; domain=1455, full=253; attrs @ads=5, @cn=302; files 12 | 2 → 2; Developer | [Fact] 当前成员来自 apple 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Apple | **TestFlight** | business-catalog.json:L1870; manual official host; no fixed V2Fly record; manual official host | 1 → 1; Brand Services | [Fact] 官方证据：testflight.apple.com。 公开测试邀请入口。 [Fact] 主要由人工官方主机锚点提供，固定 V2Fly 没有对应记录。 | KEEP+OVERLAP |
| Apple | **iCloud** | business-catalog.json:L1605; roots icloud.com,icloud-content.com,me.com; icloud:7,12,50; icloudprivaterelay:1-3 | 9 → 9; Brand Services | [Fact] 官方证据：support.apple.com/zh-cn/101555。 按 Apple 公布的 iCloud、CloudKit 和 iWork 服务划分。共享下载域名和中国区服务单独分流。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Apple | **iCloud Private Relay** | business-catalog.json:L1642; tag icloudprivaterelay; icloudprivaterelay:1-3 | 3 → 3; Brand Services | [Fact] 官方证据：www.apple.com/services。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Apple | **iMessage** | business-catalog.json:L1986; roots imessage.tv,iphoneimessage.com; apple:416,653 | 3 → 3; Brand Services, Communication | [Fact] 官方证据：github.com/OpenBubbles/rustpush/blob/master/src/util.rs。 Apple 身份服务初始化入口，与其他通信服务共用。另含上游 iMessage 品牌域名。消息推送另见 APNs。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Amazon | **AWS** | business-catalog.json:L1656; tag aws; aws:4,7-52,56-59,61; aws-cn:1-22,26-29,31-32 | 51 → 51; Brand Services | [Fact] 官方证据：www.aboutamazon.com/what-we-do。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED |
| Amazon | **AWS CN** | inherited from amazon: direct lines 9,12,15,18,21,23-124,127,130,133,135-136,139-140; resolved 253; domain=238, full=12, regexp=3; attrs @ads=2, @cn=57; files 8 | 26 → 26; Foreign Direct | [Fact] 当前成员来自 amazon 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED |
| Amazon | **Amazon CN** | inherited from amazon: direct lines 9,12,15,18,21,23-124,127,130,133,135-136,139-140; resolved 253; domain=238, full=12, regexp=3; attrs @ads=2, @cn=57; files 8 | 51 → 51; Foreign Direct | [Fact] 当前成员来自 amazon 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED |
| Amazon | **Amazon Luna** | inherited from amazon: direct lines 9,12,15,18,21,23-124,127,130,133,135-136,139-140; resolved 253; domain=238, full=12, regexp=3; attrs @ads=2, @cn=57; files 8 | 1 → 1; Games Intl | [Fact] 当前成员来自 amazon 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED |
| Amazon | **Amazon Music** | inherited from amazon: direct lines 9,12,15,18,21,23-124,127,130,133,135-136,139-140; resolved 253; domain=238, full=12, regexp=3; attrs @ads=2, @cn=57; files 8 | 2 → 2; Media Intl | [Fact] 当前成员来自 amazon 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED |
| Amazon | **Amazon Pay** | inherited from amazon: direct lines 9,12,15,18,21,23-124,127,130,133,135-136,139-140; resolved 253; domain=238, full=12, regexp=3; attrs @ads=2, @cn=57; files 8 | 1 → 1; Payments Intl | [Fact] 当前成员来自 amazon 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED |
| Amazon | **Amazon Trust** | inherited from amazon: direct lines 9,12,15,18,21,23-124,127,130,133,135-136,139-140; resolved 253; domain=238, full=12, regexp=3; attrs @ads=2, @cn=57; files 8 | 3 → 3; Certificates | [Fact] 当前成员来自 amazon 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED |
| Amazon | **Audible** | inherited from amazon: direct lines 9,12,15,18,21,23-124,127,130,133,135-136,139-140; resolved 253; domain=238, full=12, regexp=3; attrs @ads=2, @cn=57; files 8 | 1 → 1; Media Intl | [Fact] 当前成员来自 amazon 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED |
| Amazon | **Imdb** | inherited from amazon: direct lines 9,12,15,18,21,23-124,127,130,133,135-136,139-140; resolved 253; domain=238, full=12, regexp=3; attrs @ads=2, @cn=57; files 8 | 5 → 5; Media Intl | [Fact] 当前成员来自 amazon 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED |
| Amazon | **Kindle** | business-catalog.json:L1649; tag kindle; kindle:2,5-23 | 17 → 17; Brand Services | [Fact] 官方证据：www.aboutamazon.com/what-we-do。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED |
| Amazon | **Prime Video** | inherited from amazon: direct lines 9,12,15,18,21,23-124,127,130,133,135-136,139-140; resolved 253; domain=238, full=12, regexp=3; attrs @ads=2, @cn=57; files 8 | 22 → 22; Media Intl | [Fact] 当前成员来自 amazon 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED |
| Amazon | **Twitch** | inherited from amazon: direct lines 9,12,15,18,21,23-124,127,130,133,135-136,139-140; resolved 253; domain=238, full=12, regexp=3; attrs @ads=2, @cn=57; files 8 | 35 → 35; Media Intl | [Fact] 当前成员来自 amazon 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED |
| Amazon | **Whole Foods Market** | business-catalog.json:L2146; tag wholefoodsmarket; wholefoodsmarket:1-7 | 0 → 7 (Δ +7 / -0 ); Brand Services, E-commerce | [Fact] 官方证据：www.wholefoodsmarket.com。 Whole Foods Market 是 Amazon 旗下的零售业务；保留其独立细则，同时归入 Amazon 品牌总包。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED; additive draft |
| Microsoft | **Azure** | business-catalog.json:L1663; tag azure; azure:2,7-121,124-142,144-147,150-154,157-166 | 62 → 62; Brand Services | [Fact] 官方证据：www.microsoft.com/en-us/microsoft-365/business。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED |
| Microsoft | **Azure CN** | inherited from microsoft: direct lines 11,14,17,20,23,25-62,65-66,69-305,308-317,320-323,327-329,333-379; resolved 767; domain=645, full=122; attrs @ads=7, @cn=189, @telemetry=17; files 14 | 65 → 65; Foreign Direct | [Fact] 当前成员来自 microsoft 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Microsoft | **Bethesda** | inherited from microsoft: direct lines 11,14,17,20,23,25-62,65-66,69-305,308-317,320-323,327-329,333-379; resolved 767; domain=645, full=122; attrs @ads=7, @cn=189, @telemetry=17; files 14 | 6 → 6; Games Intl | [Fact] 当前成员来自 microsoft 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Microsoft | **Bing** | business-catalog.json:L1670; tag bing; bing:2,4-31,34-38,40-46 | 32 → 32; Brand Services | [Fact] 官方证据：www.microsoft.com/en-us/microsoft-365/business。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Microsoft | **Bing CN** | inherited from microsoft: direct lines 11,14,17,20,23,25-62,65-66,69-305,308-317,320-323,327-329,333-379; resolved 767; domain=645, full=122; attrs @ads=7, @cn=189, @telemetry=17; files 14 | 6 → 6; Foreign Direct | [Fact] 当前成员来自 microsoft 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Microsoft | **Forza** | inherited from microsoft: direct lines 11,14,17,20,23,25-62,65-66,69-305,308-317,320-323,327-329,333-379; resolved 767; domain=645, full=122; attrs @ads=7, @cn=189, @telemetry=17; files 14 | 5 → 5; Games Intl | [Fact] 当前成员来自 microsoft 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Microsoft | **GitHub** | business-catalog.json:L1684; tag github; github:4-30,32,35-40,43-62,65-66; github-copilot:1,3-5,8,11-12; npmjs:1-3 | 60 → 60; Brand Services, Developer | [Fact] 官方证据：www.microsoft.com/en-us/microsoft-365/business。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Microsoft | **GitHub Copilot** | inherited from microsoft: direct lines 11,14,17,20,23,25-62,65-66,69-305,308-317,320-323,327-329,333-379; resolved 767; domain=645, full=122; attrs @ads=7, @cn=189, @telemetry=17; files 14 | 7 → 7; AI Intl, Developer | [Fact] 当前成员来自 microsoft 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Microsoft | **LinkedIn** | inherited from microsoft: direct lines 11,14,17,20,23,25-62,65-66,69-305,308-317,320-323,327-329,333-379; resolved 767; domain=645, full=122; attrs @ads=7, @cn=189, @telemetry=17; files 14 | 10 → 10; Social Intl | [Fact] 当前成员来自 microsoft 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Microsoft | **Microsoft CN** | inherited from microsoft: direct lines 11,14,17,20,23,25-62,65-66,69-305,308-317,320-323,327-329,333-379; resolved 767; domain=645, full=122; attrs @ads=7, @cn=189, @telemetry=17; files 14 | 115 → 115; Foreign Direct | [Fact] 当前成员来自 microsoft 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Microsoft | **Microsoft Copilot** | inherited from microsoft: direct lines 11,14,17,20,23,25-62,65-66,69-305,308-317,320-323,327-329,333-379; resolved 767; domain=645, full=122; attrs @ads=7, @cn=189, @telemetry=17; files 14 | 7 → 7; AI Intl | [Fact] 当前成员来自 microsoft 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Microsoft | **Microsoft Developer Services** | business-catalog.json:L1691; tag microsoft-dev; microsoft-dev:1-58,60-81 | 73 → 73; Brand Services, Developer | [Fact] 官方证据：www.microsoft.com/en-us/microsoft-365/business。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Microsoft | **Microsoft PKI** | inherited from microsoft: direct lines 11,14,17,20,23,25-62,65-66,69-305,308-317,320-323,327-329,333-379; resolved 767; domain=645, full=122; attrs @ads=7, @cn=189, @telemetry=17; files 14 | 6 → 6; Certificates | [Fact] 当前成员来自 microsoft 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Microsoft | **Microsoft Teams** | business-catalog.json:L2050; manual official host; no fixed V2Fly record; manual official host | 2 → 2; Brand Services, Communication | [Fact] 官方证据：learn.microsoft.com/en-us/microsoft-365/enterprise/urls-and-ip-address-ranges。 会议和通信端点，不包括其他 Microsoft 365 服务。 [Fact] 主要由人工官方主机锚点提供，固定 V2Fly 没有对应记录。 | KEEP+OVERLAP |
| Microsoft | **Mojang** | inherited from microsoft: direct lines 11,14,17,20,23,25-62,65-66,69-305,308-317,320-323,327-329,333-379; resolved 767; domain=645, full=122; attrs @ads=7, @cn=189, @telemetry=17; files 14 | 6 → 6; Games Intl | [Fact] 当前成员来自 microsoft 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Microsoft | **Npmjs** | inherited from microsoft: direct lines 11,14,17,20,23,25-62,65-66,69-305,308-317,320-323,327-329,333-379; resolved 767; domain=645, full=122; attrs @ads=7, @cn=189, @telemetry=17; files 14 | 3 → 3; Developer | [Fact] 当前成员来自 microsoft 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Microsoft | **OneDrive** | business-catalog.json:L1677; tag onedrive; onedrive:1-9,11-12 | 11 → 11; Brand Services, Cloud Storage | [Fact] 官方证据：www.microsoft.com/en-us/microsoft-365/business。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Microsoft | **Windows Push Notifications** | business-catalog.json:L2085; manual official host; no fixed V2Fly record; manual official host | 0 → 2 (Δ +2 / -0 ); Brand Services, Foreign Direct | [Fact] 官方证据：learn.microsoft.com/en-us/windows/apps/develop/notifications/push-notifications/firewall-allowlist-config。 Microsoft WNS 防火墙要求列出的通知服务主机空间；品牌细则使用明确服务子域，不扩大为 windows.com。全球直连要求另见 Foreign Direct 规则。 [Fact] 主要由人工官方主机锚点提供，固定 V2Fly 没有对应记录。 | KEEP+OVERLAP; additive draft |
| Microsoft | **Windows Update CN** | inherited from microsoft: direct lines 11,14,17,20,23,25-62,65-66,69-305,308-317,320-323,327-329,333-379; resolved 767; domain=645, full=122; attrs @ads=7, @cn=189, @telemetry=17; files 14 | 3 → 3; Foreign Direct | [Fact] 当前成员来自 microsoft 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Microsoft | **Xbox** | business-catalog.json:L1698; tag xbox; bethesda:1-4,7,10; forza:1-4,6; mojang:1-6; xbox:7,9-32 | 41 → 41; Brand Services, Games Intl | [Fact] 官方证据：www.microsoft.com/en-us/microsoft-365/business。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Meta | **Facebook** | inherited from meta: direct lines 10-11; resolved 559; domain=557, full=2; attrs @ads=5; files 9 | 393 → 393; Social Intl | [Fact] 当前成员来自 meta 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Meta | **Facebook Dev** | inherited from meta: direct lines 10-11; resolved 559; domain=557, full=2; attrs @ads=5; files 9 | 44 → 44; Developer | [Fact] 当前成员来自 meta 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Meta | **Facebook Messenger** | inherited from meta: direct lines 10-11; resolved 559; domain=557, full=2; attrs @ads=5; files 9 | 4 → 4; Communication, Social Intl | [Fact] 当前成员来自 meta 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Meta | **Instagram** | inherited from meta: direct lines 10-11; resolved 559; domain=557, full=2; attrs @ads=5; files 9 | 72 → 72; Social Intl | [Fact] 当前成员来自 meta 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Meta | **Meta AI** | inherited from meta: direct lines 10-11; resolved 559; domain=557, full=2; attrs @ads=5; files 9 | 15 → 15; AI Intl | [Fact] 当前成员来自 meta 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Meta | **Oculus** | business-catalog.json:L1705; tag oculus; oculus:1-17 | 17 → 17; Brand Services | [Fact] 官方证据：about.meta.com/technologies。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Meta | **Threads** | inherited from meta: direct lines 10-11; resolved 559; domain=557, full=2; attrs @ads=5; files 9 | 2 → 2; Social Intl | [Fact] 当前成员来自 meta 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Meta | **WhatsApp** | inherited from meta: direct lines 10-11; resolved 559; domain=557, full=2; attrs @ads=5; files 9 | 11 → 11; Communication, Social Intl | [Fact] 当前成员来自 meta 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Sony | **PlayStation** | inherited from sony: direct lines 5,8-10,13-14,16-110; resolved 120; domain=120; attrs none; files 3 | 5 → 5; Games Intl | [Fact] 当前成员来自 sony 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Sony | **Sonypictures** | inherited from sony: direct lines 5,8-10,13-14,16-110; resolved 120; domain=120; attrs none; files 3 | 14 → 14; Media Intl | [Fact] 当前成员来自 sony 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Adobe | **Adobe CN** | inherited from adobe: direct lines 4-71,74-75,78-79,82-86,89-106,109-115,118-131,134-136,139,142,145-147; resolved 260; domain=126, full=134; attrs @ads=3, @cn=1, @telemetry=1; files 3 | 1 → 1; Foreign Direct | [Fact] 当前成员来自 adobe 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Adobe | **Behance** | business-catalog.json:L1771; roots behance.net; adobe:78 | 1 → 1; Brand Services | [Fact] 官方证据：www.adobe.com/creativecloud.html。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Adobe | **Creative Cloud** | business-catalog.json:L1764; roots creativecloud.com; adobe:85 | 1 → 1; Brand Services | [Fact] 官方证据：www.adobe.com/creativecloud.html。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Adobe | **Typekit** | business-catalog.json:L1712; tag typekit; typekit:1-2 | 2 → 2; Brand Services | [Fact] 官方证据：www.adobe.com/creativecloud.html。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Mozilla | **Firefox** | business-catalog.json:L1719; tag firefox; firefox:1-6,8-9 | 8 → 8; Brand Services, Browsers | [Fact] 官方证据：www.mozilla.org/en-US/products。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Mozilla | **MDN** | business-catalog.json:L1726; tag mdn; mdn:1-8,10 | 9 → 9; Brand Services | [Fact] 官方证据：www.mozilla.org/en-US/products。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Atlassian | **Bitbucket** | business-catalog.json:L1785; roots bitbucket.org; atlassian:8 | 1 → 1; Brand Services | [Fact] 官方证据：www.atlassian.com/software。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Atlassian | **Jira** | business-catalog.json:L1778; roots jira.com; atlassian:9 | 1 → 1; Brand Services | [Fact] 官方证据：www.atlassian.com/software。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Atlassian | **Statuspage** | business-catalog.json:L1792; roots statuspage.io; atlassian:11 | 1 → 1; Brand Services | [Fact] 官方证据：www.atlassian.com/software。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Atlassian | **Trello** | business-catalog.json:L1733; tag trello; trello:1-2 | 2 → 2; Brand Services | [Fact] 官方证据：www.atlassian.com/software。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Cisco | **Cisco CN** | inherited from cisco: direct lines 4,6-91,94-101,104-107,110-111,113-114,117-118; resolved 121; domain=119, full=2; attrs @cn=4; files 2 | 4 → 4; Foreign Direct | [Fact] 当前成员来自 cisco 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Cisco | **Webex** | business-catalog.json:L1740; tag webex; webex:1-16 | 15 → 15; Brand Services, Communication | [Fact] 官方证据：www.cisco.com/c/en/us/products/index.html。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Oracle | **AddThis** | business-catalog.json:L1750; tag addthis; addthis:1-3 | 3 → 3; Brand Services | [Fact] 官方证据：www.oracle.com/products。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Oracle | **Java** | inherited from oracle: direct lines 2,7-18; resolved 19; domain=19; attrs none; files 3 | 3 → 3; Developer | [Fact] 当前成员来自 oracle 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| IBM | **Hashicorp** | inherited from ibm: direct lines 4,7,10,12-20; resolved 20; domain=20; attrs none; files 2 | 8 → 8; Developer | [Fact] 当前成员来自 ibm 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Broadcom | **Broadcom CN** | inherited from broadcom: direct lines 1; resolved 105; domain=104, full=1; attrs @cn=1; files 2 | 1 → 1; Foreign Direct | [Fact] 当前成员来自 broadcom 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Broadcom | **VMware** | business-catalog.json:L1757; tag vmware; vmware:1-68,71-72,75-78,81,84-85,88-89,92,95,98-100,103-111,114-115,118-125,127 | 103 → 103; Brand Services | [Fact] 官方证据：www.broadcom.com/products/software/cloud-foundation。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Samsung | **Samsung CN** | inherited from samsung: direct lines 2,5,7-31; resolved 27; domain=27; attrs @ads=2, @cn=4; files 1 | 4 → 4; Foreign Direct | [Fact] 当前成员来自 samsung 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Samsung | **Samsung Pay** | inherited from samsung: direct lines 2,5,7-31; resolved 27; domain=27; attrs @ads=2, @cn=4; files 1 | 2 → 2; Payments Intl | [Fact] 当前成员来自 samsung 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Intel | **Intel CN** | inherited from intel: direct lines 3-151,153-272,275; resolved 287; domain=287; attrs @cn=1; files 2 | 4 → 4; Foreign Direct | [Fact] 当前成员来自 intel 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Intel | **Intel Dev** | inherited from intel: direct lines 3-151,153-272,275; resolved 287; domain=287; attrs @cn=1; files 2 | 17 → 17; Developer | [Fact] 当前成员来自 intel 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| NVIDIA | **NVIDIA CN** | inherited from nvidia: direct lines 3-62,64-65,68; resolved 66; domain=63, full=3; attrs @cn=4; files 2 | 4 → 4; Foreign Direct | [Fact] 当前成员来自 nvidia 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| AMD | **AMD CN** | inherited from amd: direct lines 1-5,7; resolved 6; domain=5, full=1; attrs @cn=1; files 1 | 1 → 1; Foreign Direct | [Fact] 当前成员来自 amd 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Dell | **Dell CN** | inherited from dell: direct lines 2,5-41,43-183,185-214,216; resolved 210; domain=209, full=1; attrs @cn=7; files 1 | 4 → 4; Foreign Direct | [Fact] 当前成员来自 dell 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| HP | **HP CN** | inherited from hp: direct lines 2-158,160; resolved 158; domain=157, full=1; attrs @cn=1; files 1 | 1 → 1; Foreign Direct | [Fact] 当前成员来自 hp 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Tesla | **Tesla CN** | inherited from tesla: direct lines 1-11; resolved 11; domain=11; attrs @cn=4; files 1 | 4 → 4; Foreign Direct | [Fact] 当前成员来自 tesla 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Canon | **Canon CN** | inherited from canon: direct lines 2,4-73; resolved 71; domain=71; attrs @cn=2; files 1 | 2 → 2; Foreign Direct | [Fact] 当前成员来自 canon 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| ASUS | **ASUS CN** | inherited from asus: direct lines 1-4; resolved 4; domain=4; attrs @cn=1; files 1 | 1 → 1; Foreign Direct | [Fact] 当前成员来自 asus 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Qualcomm | **Qualcomm CN** | inherited from qualcomm: direct lines 1-47,50,52; resolved 49; domain=48, full=1; attrs @cn=6; files 1 | 6 → 6; Foreign Direct | [Fact] 当前成员来自 qualcomm 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Synology | **Synology CN** | inherited from synology: direct lines 1-5,7-8,11-23; resolved 20; domain=20; attrs @cn=2; files 1 | 2 → 2; Foreign Direct | [Fact] 当前成员来自 synology 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| QNAP | **QNAP CN** | inherited from qnap: direct lines 2-5,8-11; resolved 8; domain=8; attrs @cn=4; files 1 | 3 → 3; Foreign Direct | [Fact] 当前成员来自 qnap 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Cloudflare | **Cloudflare AI Gateway** | inherited from cloudflare: direct lines 4-58; resolved 76; domain=76; attrs @cn=19, @telemetry=2; files 3 | 1 → 1; AI Intl | [Fact] 当前成员来自 cloudflare 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED |
| Cloudflare | **Cloudflare CN** | inherited from cloudflare: direct lines 4-58; resolved 76; domain=76; attrs @cn=19, @telemetry=2; files 3 | 19 → 19; Foreign Direct | [Fact] 当前成员来自 cloudflare 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED |
| Cloudflare | **Cloudflare IPFS** | inherited from cloudflare: direct lines 4-58; resolved 76; domain=76; attrs @cn=19, @telemetry=2; files 3 | 2 → 2; CDN | [Fact] 当前成员来自 cloudflare 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED |
| Zoom | **Zoom CN** | inherited from zoom: direct lines 1-3; resolved 3; domain=3; attrs none; files 1 | 1 → 1; Foreign Direct | [Fact] 当前成员来自 zoom 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Akamai | **Akamai CN** | inherited from akamai: direct lines 1-81; resolved 81; domain=81; attrs @cn=11, @telemetry=1; files 1 | 3 → 3; Foreign Direct | [Fact] 当前成员来自 akamai 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 [Inference] 云/CDN/客户租户边界按窄主机处理，命中不证明品牌所有权。 | SPLIT-SHARED |
| Yahoo | **Yahoo CN** | inherited from yahoo: direct lines 4,6-154,157-175,177,180-182; resolved 178; domain=177, full=1; attrs @ads=3, @cn=2; files 2 | 2 → 2; Foreign Direct | [Fact] 当前成员来自 yahoo 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| SpaceX | **Starlink** | business-catalog.json:L1799; roots starlink.com; spacex:2 | 1 → 1; Brand Services | [Fact] 官方证据：www.starlink.com。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Duolingo | **Duolingo CN** | inherited from duolingo: direct lines 1-2,5-7; resolved 5; domain=5; attrs @ads=3, @cn=1, @telemetry=2; files 1 | 1 → 1; Foreign Direct | [Fact] 当前成员来自 duolingo 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Mapbox | **Mapbox CN** | inherited from mapbox: direct lines 1-2; resolved 2; domain=2; attrs @cn=1; files 1 | 1 → 1; Foreign Direct | [Fact] 当前成员来自 mapbox 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Kakao | **KakaoTalk** | inherited from kakao: direct lines 3-12,16-20,24-26,30-32,36-55,59-64,68-70,74-76,80-83; resolved 57; domain=57; attrs none; files 1 | 2 → 2; Social Intl | [Fact] 当前成员来自 kakao 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 | KEEP+OVERLAP |
| Pearson | **Pearson CN** | inherited from pearson: direct lines 1-93; resolved 93; domain=93; attrs @cn=1; files 1 | 2 → 2; Foreign Direct | [Fact] 当前成员来自 pearson 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Acer | **Acer CN** | inherited from acer: direct lines 1-3; resolved 3; domain=3; attrs @cn=1; files 1 | 1 → 1; Foreign Direct | [Fact] 当前成员来自 acer 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Logitech | **Logitech CN** | inherited from logitech: direct lines 1-13; resolved 13; domain=13; attrs none; files 1 | 2 → 2; Foreign Direct | [Fact] 当前成员来自 logitech 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Razer | **Razer CN** | inherited from razer: direct lines 1-9; resolved 9; domain=9; attrs @cn=3; files 1 | 1 → 1; Foreign Direct | [Fact] 当前成员来自 razer 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| BMW | **BMW CN** | inherited from bmw: direct lines 4,6-448,451-481,484-517,520-525; resolved 730; domain=730; attrs @cn=3; files 2 | 1 → 1; Foreign Direct | [Fact] 当前成员来自 bmw 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| BMW | **MINI** | business-catalog.json:L2075; roots mini.com,miniusa.com; mini:75,196,217 | 18 → 18; Brand Services | [Fact] 官方证据：www.miniusa.com。 [Unknown] 选择器之外的共享辅助主机不因产品名自动归属。 | KEEP+OVERLAP |
| Volvo | **Volvo CN** | inherited from volvo: direct lines 2,4-212,215; resolved 211; domain=211; attrs @cn=6; files 1 | 1 → 1; Foreign Direct | [Fact] 当前成员来自 volvo 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |
| Bridgestone | **Bridgestone CN** | inherited from bridgestone: direct lines 2,4-74,77,80-102,105-106; resolved 98; domain=98; attrs @cn=3; files 1 | 1 → 1; Foreign Direct | [Fact] 当前成员来自 bridgestone 的品牌展开。[Unknown] 未在 catalog 建立独立产品级主机证据；保留现有文件，不把父域再扩大。 [Fact] 地区成员，按 CN/地区边界单独保留。 | KEEP+REGION |

[Inference] 成员表里的新增项来自当前工作树草稿，不能直接等同于远端已发布订阅；发布仍需 provenance、overlap、scope migration 和生成物门禁。

## 5. 仍需保留的细分重叠与共享云边界

overlap-policy 只决定首个匹配顺序，不决定订阅成员资格。

| 记录 / 主机族 | 现有订阅重叠 | 证据边界 | 处置 |
|---|---|---|---|
| Google Gemini firewall exact hosts | Google + Google AI + AI Intl；i.ytimg.com、yt3.ggpht.com、www.youtube.com 同时保留 Media Intl / YouTube | [Fact] Gemini 官方防火墙清单列出连接依赖；[Unknown] 这些主机并非都专属于 Gemini。 | KEEP+OVERLAP |
| accounts.google.com / accounts.youtube.com | Google + Google Account + YouTube | [Fact] Google/Android Enterprise 官方网络要求支持账户认证；认证主机由多个产品共用。 | KEEP+OVERLAP |
| Apple APNs: identity.apple.com、*.push.apple.com | Apple + APNs | [Fact] Apple 企业网络文档列出 APNs 主机和端口；[Unknown] 不作地区推断。 | KEEP+OVERLAP |
| Microsoft WNS: client.wns.windows.com、*.wns.windows.com、*.notify.windows.com | Microsoft + Windows Push Notifications + Foreign Direct | [Fact] Microsoft WNS 清单要求这些服务空间直连；不归入 China-Native。 | KEEP+REGION |
| Google Scholar | Google + Google Scholar + Academic | [Fact] Scholar 是独立学术入口；父品牌和用途订阅分别成立。 | KEEP+OVERLAP |
| OneDrive | Microsoft + OneDrive + Cloud Storage | [Fact] OneDrive 是文件同步产品；Cloud Storage 是用途维度。 | KEEP+OVERLAP |
| Meet / Teams / Webex / FaceTime / iMessage | 品牌总包 + Communication | [Fact] 官方产品页支持通信用途；品牌和用途成员均保留。 | KEEP+OVERLAP |
| Xbox / PlayStation / Amazon Luna | 品牌总包 + Games Intl | [Fact] 官方游戏服务入口；游戏用途与品牌用途独立。 | KEEP+OVERLAP |
| Apple Pay / Google Pay Wallet / Samsung Pay | 品牌总包 + Payments Intl | [Fact] 官方支付产品页支持独立支付用途。 | KEEP+OVERLAP |
| Whole Foods Market | Amazon + Whole Foods Market + E-commerce | [Fact] Whole Foods 官方零售服务与 Amazon 关系成立；电商用途仍独立。 | KEEP+OVERLAP |
| amazonaws.com、cloudfront.net、azure tenant parents | AWS/Amazon、Azure/Microsoft 与云用途共享命名空间 | [Fact] 云厂商文档证明服务存在；[Inference] 具体客户对象不属于云厂商品牌。 | SPLIT-SHARED |
| Cloudflare / Akamai / Fastly CDN | 品牌总包 + CDN + 具体媒体/应用订阅 | [Fact] 官方 CDN 页面描述第三方内容交付；CDN 命中不证明源站品牌。 | SPLIT-SHARED |

### 共享云重点

- [Fact] AWS/Amazon 规则包含 amazonaws.com、cloudfront.net 等宽命名空间；这是 AWS 多租户基础设施，不能当成 Amazon 零售或某个 AWS 客户的官方用途。
- [Fact] Azure 使用 azurewebsites.net 等服务空间；Cloudflare catalog 明确排除 workers.dev、pages.dev、r2.dev、trycloudflare.com 作为品牌宽匹配。
- [Fact] Alibaba/Tencent/Baidu 云规则使用地区或产品子域，没有证据支持把 aliyuncs.com、myqcloud.com、bcebos.com 根域整体当作单一品牌专属流量。
- [Inference] 共享云条目不能在本轮直接删除；若要收缩，必须先写 scope-migrations.json 并记录发布影响。

## 6. 有证据可直接补入或保留的记录

“直接补入”指已有官方用途证据、可以进入下一轮 catalog/registry 的增量记录；本轮只记录，不改生产。

| 记录 | 固定源 / 本地证据 | 旧版 → 当前 | 官方用途与范围 | 未来发布处置 |
|---|---|---:|---|---|
| Google Gemini / account anchors | business-catalog.json:L1074；Google/YouTube official host anchors；Google canonical | 811 → 826 | [Fact] Gemini firewall and account-authentication docs support exact hosts。[Unknown] shared Google/YouTube resources are not Gemini-exclusive。 | KEEP+OVERLAP；Google + Google AI + AI Intl + Media Intl/YouTube |
| Apple APNs anchors | .ruleset/apns.txt:L1-L13；.ruleset/apns-report.json；Apple enterprise network requirements | APNs 13 → 13 条源规则（domain 4 + IP 9）；Apple canonical overlap 1,428 → 1,430 | [Fact] identity.apple.com、push.apple.com 及 Apple APNs 地址范围是企业网络要求。[Unknown] no region inference；APNs 资源不按 canonical 域名行数统计。 | KEEP+OVERLAP；Apple + APNs |
| Microsoft WNS anchors | business-catalog.json:L2085；Microsoft WNS firewall allowlist | 0 → 2 | [Fact] *.wns.windows.com and *.notify.windows.com are WNS service spaces requiring direct connectivity。 | KEEP+REGION；Microsoft + Windows Push Notifications + Foreign Direct |
| Blogspot | business-catalog.json:L2107；blogspot:2-81 | 0 → 76 | [Fact] Blogger official entry and upstream Blogspot country/region domains support an independent publishing product。 | ADD-CANDIDATE；Google + Blogspot overlap |
| Google Registry | business-catalog.json:L2116；google-registry:1-14 | 0 → 13 | [Fact] Google Registry official site and source tag identify registry/TLD service。 | ADD-CANDIDATE；Google + Google Registry overlap |
| Open Source Insights | business-catalog.json:L2125；opensourceinsights:1-4 | 0 → 4 | [Fact] deps.dev / Open Source Insights supports a separate developer use。 | ADD-CANDIDATE；Google + Developer overlap |
| Whole Foods Market | business-catalog.json:L2146；wholefoodsmarket:1-7 | 0 → 7 | [Fact] Whole Foods official site and Amazon relationship support the retail product。 | ADD-CANDIDATE；Amazon + E-commerce overlap |
| AppleUpdate expansion | business-catalog.json:L2137；apple-update:3-23 | 5 → 22 | [Fact] Apple support documentation supports software-update service。[Unknown] update/CDN hosts are not general Apple product evidence。 | KEEP+OVERLAP；AppleUpdate Direct + Apple |

[Fact] 这些记录当前已经出现在工作树草稿中；部分新文件不在 HEAD。是否进入远端发布仍取决于同批次生成和审计门禁。

## 7. 需暂缓的品牌记录：891 条 deferred

[Fact] 这些记录已写入 brand-reviews.json，不是未登记的静默缺口。它们当前不进入相应品牌宽范围；仍可能因其他普通来源或类别订阅被覆盖。

| 品牌 | deferred 数 | 固定源文件/行号范围 | 理由 | 旧版/当前品牌总包 | 处置 |
|---|---:|---|---|---:|---|
| **BMW** | 596 | bmw:6-525 (396 lines); mini:4-62,64-65,68-72,74,76-78,80,83,85-90,92-97,99,101-195,197-216 | R01=348, R02=33, R03=15, R04=200; attrs @cn=2 | 147 → 147 | DEFER |
| **Blender** | 2 | blender:1,3 | R05=2; attrs none | 1 → 1 | DEFER |
| **Bridgestone** | 46 | bridgestone:4,6-7,9-11,13-14,16,32-33,36,41-48,50,54-56,58-59,61-62,64-73,80-81,88,91-92,96-98 | R06=45, R07=1; attrs @cn=1 | 57 → 57 | DEFER |
| **Intuit** | 25 | intuit:4-6,8,10-12,15-18,20-21,23-25,27-35 | R08=1, R09=24; attrs none | 9 → 9 | DEFER |
| **Kakao** | 34 | kakao:5,7,10-12,16-17,25-26,36-43,45-47,49-55,59,62-64,76,80,82 | R10=34; attrs none | 27 → 27 | DEFER |
| **Logitech** | 7 | logitech:3-4,7-8,11-13 | R07=1, R11=6; attrs none | 6 → 6 | DEFER |
| **Pearson** | 48 | pearson:2-7,10-13,15-27,29-30,33,36,40-41,49,68-69,71-74,76,78-79,81,85-90,92-93 | R11=47, R12=1; attrs none | 45 → 45 | DEFER |
| **Razer** | 5 | razer:2-5,7 | R07=2, R11=3; attrs @cn=2 | 4 → 4 | DEFER |
| **Vercel** | 18 | vercel:2-3,7-10,13,15-16,18-19,21-27 | R13=18; attrs none | 10 → 10 | DEFER |
| **Volvo** | 96 | volvo:4-16,18-50,52-53,57,59,67,71,78-79,81,85,88-90,97,100-112,114-123,128,132,152,175,179,183,194,206-209,212,215 | R07=5, R14=36, R15=44, R16=11; attrs @cn=5 | 114 → 114 | DEFER |
| **Zendesk** | 4 | zendesk:1,3,5-6 | R13=4; attrs none | 7 → 7 | DEFER |
| **Zscaler** | 10 | zscaler:2-8,10,13,15 | R13=10; attrs none | 7 → 7 | DEFER |

### Deferred reason catalog

| Code | Reason | Evidence status |
|---|---|---|
| R01 | 尚缺该域名的直接依据，需区分地区站、活动和独立经销商。 | [Unknown] current operation, region or customer boundary remains unverified。 |
| R02 | 已确认集团车队业务，仍需核对该地区域名与实际经营方。 | [Unknown] current operation, region or customer boundary remains unverified。 |
| R03 | 未确认该地区或活动域名。暂不按 Motorrad 站点命名推断。 | [Unknown] current operation, region or customer boundary remains unverified。 |
| R04 | MINI 站点、经销商或活动归属待核实。 | [Unknown] current operation, region or customer boundary remains unverified。 |
| R05 | 作品归属已确认，尚需确认历史独立站的现行用途。 | [Unknown] current operation, region or customer boundary remains unverified。 |
| R06 | 待核对零售、轮胎品牌或合作业务的实际运营方。 | [Unknown] current operation, region or customer boundary remains unverified。 |
| R07 | 缺少该主机服务中国大陆的依据。暂不加入品牌或直连。 | [Unknown] current operation, region or customer boundary remains unverified。 |
| R08 | Intuit 的历史公告提到此地址，尚缺当前支付入口的证据。 | [Unknown] current operation, region or customer boundary remains unverified。 |
| R09 | 待核对支付、产品或地区服务的实际入口。暂不分配金融线路。 | [Unknown] current operation, region or customer boundary remains unverified。 |
| R10 | 需核实当前集团关系和具体服务入口。暂不按产品名分流。 | [Unknown] current operation, region or customer boundary remains unverified。 |
| R11 | 已核对上游范围，尚缺能确认该域名当前用途的官方资料。 | [Unknown] current operation, region or customer boundary remains unverified。 |
| R12 | 访问结果未能证实当前由培生运营，待核对地区业务。 | [Unknown] current operation, region or customer boundary remains unverified。 |
| R13 | 尚未确认自用主机与客户业务的边界。 | [Unknown] current operation, region or customer boundary remains unverified。 |
| R14 | 待核对金融服务的本地入口。全球目录未证明这个域名的用途。 | [Unknown] current operation, region or customer boundary remains unverified。 |
| R15 | 缺少集团或商用车业务依据，需与乘用车、经销商分开核实。 | [Unknown] current operation, region or customer boundary remains unverified。 |
| R16 | 需区分历史地区域名与现行客车站点。 | [Unknown] current operation, region or customer boundary remains unverified。 |

### Deferred record ledger

逐条列出 deferred 记录的固定源文件、精确行号、原始属性和值。

| 品牌 | 固定源:行 | 属性 | 值 | 理由 |
|---|---|---|---|---|
| BMW | bmw:10 | none | bmw-adventskalender.com | R01 |
| BMW | bmw:101 | none | bmw-motorrad-abudhabi.com | R03 |
| BMW | bmw:102 | none | bmw-motorrad-authorities.com | R03 |
| BMW | bmw:103 | none | bmw-motorrad-dubai.com | R03 |
| BMW | bmw:104 | none | bmw-motorrad-motorsport.com | R03 |
| BMW | bmw:105 | none | bmw-motorrad-now-or-never.com | R03 |
| BMW | bmw:106 | none | bmw-motorrad-service-inclusive.com | R03 |
| BMW | bmw:107 | none | bmw-motorrad-test-ride.com | R03 |
| BMW | bmw:109 | none | bmw-motorrad.be | R03 |
| BMW | bmw:11 | none | bmw-albania.com | R01 |
| BMW | bmw:113 | none | bmw-motorrad.ca | R03 |
| BMW | bmw:114 | none | bmw-motorrad.ch | R03 |
| BMW | bmw:12 | none | bmw-antilles.fr | R01 |
| BMW | bmw:122 | none | bmw-motorrad.co.za | R03 |
| BMW | bmw:13 | none | bmw-art-journey.com | R01 |
| BMW | bmw:138 | none | bmw-motorrad.dz | R03 |
| BMW | bmw:14 | none | bmw-arts-design.com | R01 |
| BMW | bmw:15 | none | bmw-asia.com | R01 |
| BMW | bmw:151 | none | bmw-motorrad.ma | R03 |
| BMW | bmw:16 | none | bmw-auslieferungszentrum.com | R01 |
| BMW | bmw:165 | none | bmw-motorrad.tw | R03 |
| BMW | bmw:166 | none | bmw-motorrad.ua | R03 |
| BMW | bmw:168 | none | bmw-motorsport.com | R01 |
| BMW | bmw:169 | none | bmw-mountains.com | R01 |
| BMW | bmw:17 | none | bmw-authority-vehicles.com | R01 |
| BMW | bmw:170 | none | bmw-museum.com | R01 |
| BMW | bmw:171 | none | bmw-museum.net | R01 |
| BMW | bmw:172 | none | bmw-nigeria.com | R01 |
| BMW | bmw:173 | none | bmw-oman.com | R01 |
| BMW | bmw:174 | none | bmw-ottawa.ca | R01 |
| BMW | bmw:175 | none | bmw-pakistan.com | R01 |
| BMW | bmw:176 | none | bmw-plant-munich.com | R01 |
| BMW | bmw:177 | none | bmw-pma.com.sg | R01 |
| BMW | bmw:178 | none | bmw-powertrain.com | R01 |
| BMW | bmw:179 | none | bmw-product-highlights.com | R01 |
| BMW | bmw:18 | none | bmw-bahrain.com | R01 |
| BMW | bmw:180 | none | bmw-qatar.com | R01 |
| BMW | bmw:181 | none | bmw-routes.com | R01 |
| BMW | bmw:182 | none | bmw-rp.com | R01 |
| BMW | bmw:183 | none | bmw-rrdays.com | R01 |
| BMW | bmw:184 | none | bmw-saudiarabia.com | R01 |
| BMW | bmw:185 | none | bmw-security-vehicles.com | R01 |
| BMW | bmw:186 | none | bmw-special-sales.com | R01 |
| BMW | bmw:187 | none | bmw-sports.com | R01 |
| BMW | bmw:188 | none | bmw-sudan.com | R01 |
| BMW | bmw:189 | none | bmw-tahiti.com | R01 |
| BMW | bmw:19 | none | bmw-businessdrive.com | R01 |
| BMW | bmw:190 | none | bmw-tunisia.com | R01 |
| BMW | bmw:191 | none | bmw-vancouver.ca | R01 |
| BMW | bmw:192 | none | bmw-voli.me | R01 |
| BMW | bmw:194 | none | bmw-welt.net | R01 |
| BMW | bmw:195 | none | bmw-welt.tv | R01 |
| BMW | bmw:196 | none | bmw-werk-berlin.de | R01 |
| BMW | bmw:197 | none | bmw-world.com | R01 |
| BMW | bmw:198 | none | bmw-world.net | R01 |
| BMW | bmw:199 | none | bmw-world.tv | R01 |
| BMW | bmw:20 | none | bmw-calgary.ca | R01 |
| BMW | bmw:200 | none | bmw-worldfinal.com | R01 |
| BMW | bmw:201 | none | bmw-yachtsport.com | R01 |
| BMW | bmw:202 | none | bmw-yeg.ca | R01 |
| BMW | bmw:203 | none | bmw-yemen.com | R01 |
| BMW | bmw:204 | none | bmw.am | R01 |
| BMW | bmw:206 | none | bmw.az | R01 |
| BMW | bmw:207 | none | bmw.ba | R01 |
| BMW | bmw:208 | none | bmw.bb | R01 |
| BMW | bmw:211 | none | bmw.bm | R01 |
| BMW | bmw:212 | none | bmw.bs | R01 |
| BMW | bmw:213 | none | bmw.by | R01 |
| BMW | bmw:215 | none | bmw.cc | R01 |
| BMW | bmw:218 | none | bmw.co.ao | R01 |
| BMW | bmw:22 | none | bmw-classic.com | R01 |
| BMW | bmw:221 | none | bmw.co.il | R01 |
| BMW | bmw:223 | none | bmw.co.ke | R01 |
| BMW | bmw:23 | none | bmw-clubs-international.com | R01 |
| BMW | bmw:232 | none | bmw.com.bd | R01 |
| BMW | bmw:233 | none | bmw.com.bn | R01 |
| BMW | bmw:234 | none | bmw.com.bo | R01 |
| BMW | bmw:238 | none | bmw.com.cy | R01 |
| BMW | bmw:24 | none | bmw-connected-drive.com | R01 |
| BMW | bmw:241 | none | bmw.com.ge | R01 |
| BMW | bmw:243 | none | bmw.com.kh | R01 |
| BMW | bmw:244 | none | bmw.com.ky | R01 |
| BMW | bmw:245 | none | bmw.com.mk | R01 |
| BMW | bmw:246 | none | bmw.com.mo | R01 |
| BMW | bmw:25 | none | bmw-connecteddrive.ae | R01 |
| BMW | bmw:250 | none | bmw.com.ni | R01 |
| BMW | bmw:251 | none | bmw.com.pa | R01 |
| BMW | bmw:254 | none | bmw.com.py | R01 |
| BMW | bmw:256 | none | bmw.com.sv | R01 |
| BMW | bmw:257 | none | bmw.com.tr | R01 |
| BMW | bmw:258 | none | bmw.com.tw | R01 |
| BMW | bmw:26 | none | bmw-connecteddrive.at | R01 |
| BMW | bmw:260 | none | bmw.com.ve | R01 |
| BMW | bmw:261 | none | bmw.cw | R01 |
| BMW | bmw:265 | none | bmw.dz | R01 |
| BMW | bmw:266 | none | bmw.ee | R01 |
| BMW | bmw:27 | none | bmw-connecteddrive.be | R01 |
| BMW | bmw:270 | none | bmw.gp | R01 |
| BMW | bmw:272 | none | bmw.hn | R01 |
| BMW | bmw:273 | none | bmw.hr | R01 |
| BMW | bmw:274 | none | bmw.ht | R01 |
| BMW | bmw:278 | none | bmw.is | R01 |
| BMW | bmw:28 | none | bmw-connecteddrive.bg | R01 |
| BMW | bmw:280 | none | bmw.kg | R01 |
| BMW | bmw:281 | none | bmw.kz | R01 |
| BMW | bmw:282 | none | bmw.lc | R01 |
| BMW | bmw:283 | none | bmw.lk | R01 |
| BMW | bmw:284 | none | bmw.lt | R01 |
| BMW | bmw:285 | none | bmw.lu | R01 |
| BMW | bmw:286 | none | bmw.lv | R01 |
| BMW | bmw:287 | none | bmw.ly | R01 |
| BMW | bmw:288 | none | bmw.ma | R01 |
| BMW | bmw:289 | none | bmw.md | R01 |
| BMW | bmw:29 | none | bmw-connecteddrive.ca | R01 |
| BMW | bmw:290 | none | bmw.mn | R01 |
| BMW | bmw:291 | none | bmw.mq | R01 |
| BMW | bmw:292 | none | bmw.mu | R01 |
| BMW | bmw:293 | none | bmw.nc | R01 |
| BMW | bmw:297 | none | bmw.ps | R01 |
| BMW | bmw:299 | none | bmw.re | R01 |
| BMW | bmw:30 | none | bmw-connecteddrive.ch | R01 |
| BMW | bmw:301 | none | bmw.rs | R01 |
| BMW | bmw:305 | none | bmw.sn | R01 |
| BMW | bmw:306 | none | bmw.tm | R01 |
| BMW | bmw:307 | none | bmw.tt | R01 |
| BMW | bmw:308 | none | bmw.ua | R01 |
| BMW | bmw:309 | none | bmw.uz | R01 |
| BMW | bmw:31 | none | bmw-connecteddrive.co.nz | R01 |
| BMW | bmw:310 | none | bmw.vn | R01 |
| BMW | bmw:311 | none | bmwarchiv.at | R01 |
| BMW | bmw:312 | none | bmwarchiv.de | R01 |
| BMW | bmw:313 | none | bmwartjourney.com | R01 |
| BMW | bmw:314 | none | bmwasia.com | R01 |
| BMW | bmw:315 | none | bmwauslieferungszentrum.com | R01 |
| BMW | bmw:316 | none | bmwbikes.com | R01 |
| BMW | bmw:317 | none | bmwbkk.de | R01 |
| BMW | bmw:318 | none | bmwccrc.ca | R01 |
| BMW | bmw:319 | none | bmwcenternet.com | R01 |
| BMW | bmw:32 | none | bmw-connecteddrive.co.uk | R01 |
| BMW | bmw:320 | none | bmwchampionship.com | R01 |
| BMW | bmw:321 | none | bmwchampionshipusa.com | R01 |
| BMW | bmw:322 | none | bmwcharitygolf.com | R01 |
| BMW | bmw:323 | none | bmwcitychallenge.com | R01 |
| BMW | bmw:324 | none | bmwclassic.com | R01 |
| BMW | bmw:325 | none | bmwcolorado.com | R01 |
| BMW | bmw:326 | none | bmwconnecteddrive.com | R01 |
| BMW | bmw:327 | none | bmwcustomapparel.com | R01 |
| BMW | bmw:328 | none | bmwdcsnet.net | R01 |
| BMW | bmw:329 | none | bmwdealercareers.com | R01 |
| BMW | bmw:33 | none | bmw-connecteddrive.co.za | R01 |
| BMW | bmw:330 | none | bmwdealerdirect.com | R01 |
| BMW | bmw:331 | none | bmwdelawarevalley.com | R01 |
| BMW | bmw:332 | none | bmwfilms.com | R01 |
| BMW | bmw:333 | none | bmwgroup-classic-heart.com | R01 |
| BMW | bmw:335 | none | bmwgroup-gaad.com | R01 |
| BMW | bmw:336 | none | bmwgroup-plants.com | R01 |
| BMW | bmw:337 | none | bmwgroup-posdigital.com | R01 |
| BMW | bmw:339 | none | bmwgroup.at | R01 |
| BMW | bmw:34 | none | bmw-connecteddrive.com | R01 |
| BMW | bmw:341 | none | bmwgroup.net | R01 |
| BMW | bmw:343 | none | bmwgroupclassic.com | R01 |
| BMW | bmw:345 | none | bmwgroupdirect.com | R01 |
| BMW | bmw:346 | none | bmwgroupfs.com | R01 |
| BMW | bmw:347 | none | bmwgroupinfobahn.com | R01 |
| BMW | bmw:348 | none | bmwgroupna.com | R01 |
| BMW | bmw:349 | none | bmwhk.com | R01 |
| BMW | bmw:35 | none | bmw-connecteddrive.com.au | R01 |
| BMW | bmw:350 | none | bmwi.ca | R01 |
| BMW | bmw:351 | none | bmwi.jp | R01 |
| BMW | bmw:353 | none | bmwjamaica.com | R01 |
| BMW | bmw:354 | none | bmwlat.com | R01 |
| BMW | bmw:355 | none | bmwlifestyle.ca | R01 |
| BMW | bmw:356 | none | bmwm.com | R01 |
| BMW | bmw:357 | none | bmwmagazine.com | R01 |
| BMW | bmw:358 | none | bmwmagazine.de | R01 |
| BMW | bmw:359 | none | bmwmass.com | R01 |
| BMW | bmw:36 | none | bmw-connecteddrive.com.br | R01 |
| BMW | bmw:360 | none | bmwmass.net | R01 |
| BMW | bmw:361 | none | bmwmc.net | R01 |
| BMW | bmw:362 | none | bmwmontreal.ca | R01 |
| BMW | bmw:364 | none | bmwmotorcycleusa.com | R01 |
| BMW | bmw:365 | none | bmwmotorrad.co.kr | R01 |
| BMW | bmw:366 | none | bmwmotorrad.com.au | R01 |
| BMW | bmw:369 | none | bmwmotorradhk.com | R01 |
| BMW | bmw:37 | none | bmw-connecteddrive.com.cy | R01 |
| BMW | bmw:370 | none | bmwmotorshowblog.com | R01 |
| BMW | bmw:371 | none | bmwmotorsport.com | R01 |
| BMW | bmw:372 | none | bmwmperformance.com | R01 |
| BMW | bmw:373 | none | bmwmuseum.net | R01 |
| BMW | bmw:374 | none | bmwmyanmar.com | R01 |
| BMW | bmw:375 | none | bmwofannapolis.com | R01 |
| BMW | bmw:376 | none | bmwofcentralpa.com | R01 |
| BMW | bmw:377 | none | bmwoftulsa.com | R01 |
| BMW | bmw:378 | none | bmwondemandusa.com | R01 |
| BMW | bmw:379 | none | bmworegon.com | R01 |
| BMW | bmw:38 | none | bmw-connecteddrive.com.hr | R01 |
| BMW | bmw:380 | none | bmwperformancecenter.com | R01 |
| BMW | bmw:381 | none | bmwpittsburgh.com | R01 |
| BMW | bmw:382 | none | bmwproductnews.com | R01 |
| BMW | bmw:383 | none | bmwsafari.com | R01 |
| BMW | bmw:384 | none | bmwsfl.com | R01 |
| BMW | bmw:385 | none | bmwsfl.net | R01 |
| BMW | bmw:386 | none | bmwshop.ca | R01 |
| BMW | bmw:387 | none | bmwspecialoffers.ca | R01 |
| BMW | bmw:388 | none | bmwsports.com | R01 |
| BMW | bmw:389 | none | bmwstartupgarage.com | R01 |
| BMW | bmw:39 | none | bmw-connecteddrive.com.kw | R01 |
| BMW | bmw:390 | none | bmwstep.com | R01 |
| BMW | bmw:391 | none | bmwstepconnections.com | R01 |
| BMW | bmw:392 | none | bmwsummerschool.com | R01 |
| BMW | bmw:393 | none | bmwtampabay.com | R01 |
| BMW | bmw:395 | none | bmwusatires.com | R01 |
| BMW | bmw:396 | none | bmwusaservice.com | R01 |
| BMW | bmw:397 | none | bmwusfactory.com | R01 |
| BMW | bmw:398 | none | bmwusrideracademy.com | R01 |
| BMW | bmw:399 | none | bmwvalueservice.com | R01 |
| BMW | bmw:40 | none | bmw-connecteddrive.com.mt | R01 |
| BMW | bmw:400 | none | bmwwholesaleconnect.com | R01 |
| BMW | bmw:401 | none | bmwworld.com | R01 |
| BMW | bmw:402 | none | bmwworld.net | R01 |
| BMW | bmw:403 | none | bmwworld.tv | R01 |
| BMW | bmw:404 | none | bmwzentrum.com | R01 |
| BMW | bmw:405 | none | brand-protection-team.com | R01 |
| BMW | bmw:406 | none | cencoastbmw.com | R01 |
| BMW | bmw:407 | none | chargenow.com | R01 |
| BMW | bmw:408 | none | chargenowusa.com | R01 |
| BMW | bmw:409 | none | chicagolandbmw.com | R01 |
| BMW | bmw:41 | none | bmw-connecteddrive.cz | R01 |
| BMW | bmw:410 | none | connected-drive.com | R01 |
| BMW | bmw:411 | none | daytonbmw.com | R01 |
| BMW | bmw:412 | none | dealerspeed.net | R01 |
| BMW | bmw:413 | none | desertbmw.com | R01 |
| BMW | bmw:414 | none | dreambmw.ca | R01 |
| BMW | bmw:415 | none | grupobmw.com | R01 |
| BMW | bmw:416 | none | guambmw.com | R01 |
| BMW | bmw:417 | none | hackthedrive.com | R01 |
| BMW | bmw:418 | none | hawaiibmw.com | R01 |
| BMW | bmw:419 | none | iaablog.com | R01 |
| BMW | bmw:42 | none | bmw-connecteddrive.de | R01 |
| BMW | bmw:420 | none | lasvegasbmw.com | R01 |
| BMW | bmw:421 | none | m-power.com | R01 |
| BMW | bmw:422 | none | minneapolisbmw.com | R01 |
| BMW | bmw:423 | none | minneapolisbmw.net | R01 |
| BMW | bmw:424 | none | motorshowblog.com | R01 |
| BMW | bmw:425 | none | mybmw.ca | R01 |
| BMW | bmw:426 | none | mybmw.com | R01 |
| BMW | bmw:427 | none | newhampshirebmw.com | R01 |
| BMW | bmw:428 | none | nmbmw.com | R01 |
| BMW | bmw:429 | none | ocbmwdealers.com | R01 |
| BMW | bmw:43 | none | bmw-connecteddrive.dk | R01 |
| BMW | bmw:430 | none | offresspecialesbmw.ca | R01 |
| BMW | bmw:431 | none | park-now.com | R01 |
| BMW | bmw:432 | none | parkinfo.com | R01 |
| BMW | bmw:433 | none | pdxbmw.com | R01 |
| BMW | bmw:434 | none | phxbmw.com | R01 |
| BMW | bmw:435 | none | pre-bmwgroup.jobs | R01 |
| BMW | bmw:436 | none | pugetsoundbmw.com | R01 |
| BMW | bmw:437 | none | rentaride.com | R01 |
| BMW | bmw:438 | none | rentaride.de | R01 |
| BMW | bmw:439 | none | rhodeislandbmw.com | R01 |
| BMW | bmw:44 | none | bmw-connecteddrive.ee | R01 |
| BMW | bmw:440 | none | sdcountybmw.com | R01 |
| BMW | bmw:441 | none | shopbmwmotorcycles.com | R01 |
| BMW | bmw:442 | none | shopbmwusa.com | R01 |
| BMW | bmw:443 | none | socalbmw.com | R01 |
| BMW | bmw:444 | none | stlouisbmw.net | R01 |
| BMW | bmw:445 | none | the-m-festival.com | R01 |
| BMW | bmw:446 | none | tristatebmw.com | R01 |
| BMW | bmw:447 | none | vancouverbmwretailers.ca | R01 |
| BMW | bmw:448 | none | washingtondcbmw.com | R01 |
| BMW | bmw:45 | none | bmw-connecteddrive.es | R01 |
| BMW | bmw:451 | none | alfera.com.hk | R01 |
| BMW | bmw:452 | none | alfera.com.my | R01 |
| BMW | bmw:453 | none | alfera.in | R01 |
| BMW | bmw:454 | none | alfera.my | R01 |
| BMW | bmw:455 | none | alphera-finance.co.in | R01 |
| BMW | bmw:456 | none | alphera-finance.com.hk | R01 |
| BMW | bmw:457 | none | alphera-finance.in | R01 |
| BMW | bmw:458 | none | alphera.ca | R01 |
| BMW | bmw:459 | none | alphera.co.in | R01 |
| BMW | bmw:46 | none | bmw-connecteddrive.fi | R01 |
| BMW | bmw:460 | none | alphera.co.nz | R01 |
| BMW | bmw:461 | none | alphera.com | R01 |
| BMW | bmw:462 | none | alphera.com.es | R01 |
| BMW | bmw:463 | none | alphera.com.hk | R01 |
| BMW | bmw:464 | none | alphera.com.my | R01 |
| BMW | bmw:465 | none | alphera.de | R01 |
| BMW | bmw:466 | none | alphera.es | R01 |
| BMW | bmw:467 | none | alphera.ie | R01 |
| BMW | bmw:468 | none | alphera.in | R01 |
| BMW | bmw:469 | none | alphera.my | R01 |
| BMW | bmw:47 | none | bmw-connecteddrive.fr | R01 |
| BMW | bmw:470 | none | alphera.net | R01 |
| BMW | bmw:471 | none | alpherafinance.com.hk | R01 |
| BMW | bmw:472 | none | alpherafinancialservices.es | R01 |
| BMW | bmw:473 | none | alpherafinancialservices.in | R01 |
| BMW | bmw:474 | none | alpherafs.ca | R01 |
| BMW | bmw:475 | none | alpherafs.co.nz | R01 |
| BMW | bmw:476 | none | alpherafs.com.hk | R01 |
| BMW | bmw:477 | none | alpherafs.com.my | R01 |
| BMW | bmw:478 | none | alpherafs.ie | R01 |
| BMW | bmw:479 | none | alpherafs.in | R01 |
| BMW | bmw:48 | none | bmw-connecteddrive.gr | R01 |
| BMW | bmw:480 | none | alpherafs.my | R01 |
| BMW | bmw:481 | none | premiumfs.de | R01 |
| BMW | bmw:484 | none | alphabet.asia | R02 |
| BMW | bmw:485 | none | alphabet.at | R02 |
| BMW | bmw:486 | none | alphabet.be | R02 |
| BMW | bmw:487 | none | alphabet.biz | R02 |
| BMW | bmw:488 | none | alphabet.ch | R02 |
| BMW | bmw:489 | none | alphabet.co.hu | R02 |
| BMW | bmw:49 | none | bmw-connecteddrive.hu | R01 |
| BMW | bmw:490 | none | alphabet.co.uk | R02 |
| BMW | bmw:491 | none | alphabet.co.za | R02 |
| BMW | bmw:493 | @cn | alphabet.com.cn | R02 |
| BMW | bmw:494 | none | alphabet.com.es | R02 |
| BMW | bmw:495 | none | alphabet.com.lv | R02 |
| BMW | bmw:496 | none | alphabet.com.mx | R02 |
| BMW | bmw:497 | none | alphabet.com.pl | R02 |
| BMW | bmw:498 | none | alphabet.com.pt | R02 |
| BMW | bmw:499 | none | alphabet.cz | R02 |
| BMW | bmw:50 | none | bmw-connecteddrive.ie | R01 |
| BMW | bmw:500 | none | alphabet.de | R02 |
| BMW | bmw:501 | none | alphabet.es | R02 |
| BMW | bmw:502 | none | alphabet.eu | R02 |
| BMW | bmw:503 | none | alphabet.fr | R02 |
| BMW | bmw:504 | none | alphabet.info | R02 |
| BMW | bmw:505 | none | alphabet.jp | R02 |
| BMW | bmw:506 | none | alphabet.lt | R02 |
| BMW | bmw:507 | none | alphabet.lu | R02 |
| BMW | bmw:508 | none | alphabet.lv | R02 |
| BMW | bmw:509 | none | alphabet.mx | R02 |
| BMW | bmw:51 | none | bmw-connecteddrive.it | R01 |
| BMW | bmw:510 | @cn | alphabet.net.cn | R02 |
| BMW | bmw:511 | none | alphabet.no | R02 |
| BMW | bmw:512 | none | alphabet.org.uk | R02 |
| BMW | bmw:513 | none | alphabet.pl | R02 |
| BMW | bmw:514 | none | alphabet.pt | R02 |
| BMW | bmw:515 | none | alphabet.uk | R02 |
| BMW | bmw:516 | none | alphabet.us | R02 |
| BMW | bmw:517 | none | alphabetfinance.net | R02 |
| BMW | bmw:52 | none | bmw-connecteddrive.jp | R01 |
| BMW | bmw:520 | none | electricluxury.com | R01 |
| BMW | bmw:521 | none | rolls-roycecullinan.com | R01 |
| BMW | bmw:523 | none | rolls-roycemotorcarsna.com | R01 |
| BMW | bmw:524 | none | rrtis.com | R01 |
| BMW | bmw:525 | none | spiritofecstasy.com | R01 |
| BMW | bmw:53 | none | bmw-connecteddrive.kr | R01 |
| BMW | bmw:54 | none | bmw-connecteddrive.lt | R01 |
| BMW | bmw:55 | none | bmw-connecteddrive.lu | R01 |
| BMW | bmw:56 | none | bmw-connecteddrive.lv | R01 |
| BMW | bmw:57 | none | bmw-connecteddrive.mx | R01 |
| BMW | bmw:58 | none | bmw-connecteddrive.my | R01 |
| BMW | bmw:59 | none | bmw-connecteddrive.nl | R01 |
| BMW | bmw:6 | none | approvedusedbmw.com | R01 |
| BMW | bmw:60 | none | bmw-connecteddrive.no | R01 |
| BMW | bmw:61 | none | bmw-connecteddrive.pl | R01 |
| BMW | bmw:62 | none | bmw-connecteddrive.pt | R01 |
| BMW | bmw:63 | none | bmw-connecteddrive.ro | R01 |
| BMW | bmw:64 | none | bmw-connecteddrive.ru | R01 |
| BMW | bmw:65 | none | bmw-connecteddrive.se | R01 |
| BMW | bmw:66 | none | bmw-connecteddrive.sg | R01 |
| BMW | bmw:67 | none | bmw-connecteddrive.si | R01 |
| BMW | bmw:68 | none | bmw-connecteddrive.sk | R01 |
| BMW | bmw:69 | none | bmw-connecteddrive.tw | R01 |
| BMW | bmw:7 | none | baltimorebmw.com | R01 |
| BMW | bmw:70 | none | bmw-corporate-sales.com | R01 |
| BMW | bmw:71 | none | bmw-diplomatic-sales.com | R01 |
| BMW | bmw:72 | none | bmw-driving-center.co.kr | R01 |
| BMW | bmw:73 | none | bmw-drivingexperience.com | R01 |
| BMW | bmw:74 | none | bmw-dubai.com | R01 |
| BMW | bmw:75 | none | bmw-eg.com | R01 |
| BMW | bmw:76 | none | bmw-fleet.net | R01 |
| BMW | bmw:77 | none | bmw-ghana.com | R01 |
| BMW | bmw:78 | none | bmw-golfsport.com | R01 |
| BMW | bmw:79 | none | bmw-group.com | R01 |
| BMW | bmw:8 | none | bayareabmw.com | R01 |
| BMW | bmw:80 | none | bmw-group.net | R01 |
| BMW | bmw:81 | none | bmw-grouparchiv.de | R01 |
| BMW | bmw:82 | none | bmw-grouparchives.com | R01 |
| BMW | bmw:83 | none | bmw-gta.ca | R01 |
| BMW | bmw:84 | none | bmw-i-pure-impulse.com | R01 |
| BMW | bmw:85 | none | bmw-i.jp | R01 |
| BMW | bmw:86 | none | bmw-int1.com | R01 |
| BMW | bmw:87 | none | bmw-iraq.com | R01 |
| BMW | bmw:88 | none | bmw-jordan.com | R01 |
| BMW | bmw:89 | none | bmw-konzernarchiv.de | R01 |
| BMW | bmw:9 | none | bmw-abudhabi.com | R01 |
| BMW | bmw:90 | none | bmw-ksa.com | R01 |
| BMW | bmw:91 | none | bmw-kuwait.com | R01 |
| BMW | bmw:92 | none | bmw-lao.la | R01 |
| BMW | bmw:93 | none | bmw-lebanon.com | R01 |
| BMW | bmw:94 | none | bmw-m-safetycar.com | R01 |
| BMW | bmw:96 | none | bmw-mdrivetour.com | R01 |
| BMW | bmw:98 | none | bmw-military-sales.com | R01 |
| BMW | bmw:99 | none | bmw-motorcycle.com | R01 |
| BMW | mini:10 | none | mini-antilles.fr | R04 |
| BMW | mini:101 | none | mini.dk | R04 |
| BMW | mini:102 | none | mini.dz | R04 |
| BMW | mini:103 | none | mini.es | R04 |
| BMW | mini:104 | none | mini.fi | R04 |
| BMW | mini:105 | none | mini.fr | R04 |
| BMW | mini:106 | none | mini.gp | R04 |
| BMW | mini:107 | none | mini.hu | R04 |
| BMW | mini:108 | none | mini.ie | R04 |
| BMW | mini:109 | none | mini.in | R04 |
| BMW | mini:11 | none | mini-bahrain.com | R04 |
| BMW | mini:110 | none | mini.is | R04 |
| BMW | mini:111 | none | mini.it | R04 |
| BMW | mini:112 | none | mini.jp | R04 |
| BMW | mini:113 | none | mini.kz | R04 |
| BMW | mini:114 | none | mini.lu | R04 |
| BMW | mini:115 | none | mini.ma | R04 |
| BMW | mini:116 | none | mini.md | R04 |
| BMW | mini:117 | none | mini.mq | R04 |
| BMW | mini:118 | none | mini.mu | R04 |
| BMW | mini:119 | none | mini.my | R04 |
| BMW | mini:12 | none | mini-bosnia.com | R04 |
| BMW | mini:120 | none | mini.nc | R04 |
| BMW | mini:121 | none | mini.nl | R04 |
| BMW | mini:122 | none | mini.no | R04 |
| BMW | mini:123 | none | mini.pt | R04 |
| BMW | mini:124 | none | mini.re | R04 |
| BMW | mini:125 | none | mini.ro | R04 |
| BMW | mini:126 | none | mini.rs | R04 |
| BMW | mini:127 | none | mini.ru | R04 |
| BMW | mini:128 | none | mini.se | R04 |
| BMW | mini:129 | none | mini.si | R04 |
| BMW | mini:13 | none | mini-clubs-international.com | R04 |
| BMW | mini:130 | none | mini.sk | R04 |
| BMW | mini:131 | none | mini.tm | R04 |
| BMW | mini:132 | none | mini.tn | R04 |
| BMW | mini:133 | none | mini.ua | R04 |
| BMW | mini:134 | none | mini101.ca | R04 |
| BMW | mini:135 | none | miniargentina.com | R04 |
| BMW | mini:136 | none | minibrossard.ca | R04 |
| BMW | mini:137 | none | minibrossard.com | R04 |
| BMW | mini:138 | none | minicanada.ca | R04 |
| BMW | mini:139 | none | minicaribbean.com | R04 |
| BMW | mini:14 | none | mini-connected.at | R04 |
| BMW | mini:140 | none | miniccrc.ca | R04 |
| BMW | mini:141 | none | minicooper.ca | R04 |
| BMW | mini:142 | none | minidealer.com | R04 |
| BMW | mini:143 | none | minidealernet.com | R04 |
| BMW | mini:144 | none | minidowntown.ca | R04 |
| BMW | mini:145 | none | minidowntown.com | R04 |
| BMW | mini:146 | none | minidrivingexperienceusa.com | R04 |
| BMW | mini:147 | none | minidurham.ca | R04 |
| BMW | mini:148 | none | minidurham.com | R04 |
| BMW | mini:149 | none | minie.com | R04 |
| BMW | mini:15 | none | mini-connected.be | R04 |
| BMW | mini:150 | none | minifs.com | R04 |
| BMW | mini:151 | none | minigeorgian.ca | R04 |
| BMW | mini:152 | none | minigrandriver.com | R04 |
| BMW | mini:153 | none | minihalifax.ca | R04 |
| BMW | mini:154 | none | minihalifax.com | R04 |
| BMW | mini:155 | none | minihk.com | R04 |
| BMW | mini:156 | none | miniinvasion.ca | R04 |
| BMW | mini:157 | none | miniitalianjob.com | R04 |
| BMW | mini:158 | none | minikelowna.ca | R04 |
| BMW | mini:159 | none | minikelowna.com | R04 |
| BMW | mini:16 | none | mini-connected.ch | R04 |
| BMW | mini:160 | none | minilangley.ca | R04 |
| BMW | mini:161 | none | minilangley.com | R04 |
| BMW | mini:162 | none | minilat.com | R04 |
| BMW | mini:163 | none | minilaval.ca | R04 |
| BMW | mini:164 | none | minilaval.com | R04 |
| BMW | mini:165 | none | minilondon.ca | R04 |
| BMW | mini:166 | none | minilondon.co | R04 |
| BMW | mini:167 | none | minimarkham.ca | R04 |
| BMW | mini:168 | none | minimarkham.com | R04 |
| BMW | mini:169 | none | minimoncton.ca | R04 |
| BMW | mini:17 | none | mini-connected.co.uk | R04 |
| BMW | mini:170 | none | minimoncton.com | R04 |
| BMW | mini:171 | none | minimontrealcentre.ca | R04 |
| BMW | mini:172 | none | minimontroyal.ca | R04 |
| BMW | mini:173 | none | minimontroyal.com | R04 |
| BMW | mini:174 | none | minimotoringrewards.com | R04 |
| BMW | mini:175 | none | minimotoringschool.com | R04 |
| BMW | mini:176 | none | minimotorsport.com | R04 |
| BMW | mini:177 | none | mininanaimo.ca | R04 |
| BMW | mini:178 | none | mininanaimo.com | R04 |
| BMW | mini:179 | none | minioakville.com | R04 |
| BMW | mini:18 | none | mini-connected.com | R04 |
| BMW | mini:180 | none | miniofmonrovia.com | R04 |
| BMW | mini:181 | none | minipetfriendly.com | R04 |
| BMW | mini:182 | none | minirichmond.ca | R04 |
| BMW | mini:183 | none | minirichmond.com | R04 |
| BMW | mini:184 | none | minisaskatoon.ca | R04 |
| BMW | mini:185 | none | minisaskatoon.com | R04 |
| BMW | mini:186 | none | minishop.ca | R04 |
| BMW | mini:187 | none | minispace.com | R04 |
| BMW | mini:188 | none | minispecialoffers.ca | R04 |
| BMW | mini:189 | none | minispygear.com | R04 |
| BMW | mini:19 | none | mini-connected.cz | R04 |
| BMW | mini:190 | none | ministcatharines.ca | R04 |
| BMW | mini:191 | none | ministeagathe.com | R04 |
| BMW | mini:192 | none | ministjohns.ca | R04 |
| BMW | mini:193 | none | minitakesthestates.com | R04 |
| BMW | mini:194 | none | minitoronto.ca | R04 |
| BMW | mini:195 | none | minitroisrivieres.ca | R04 |
| BMW | mini:197 | none | miniusaservice.com | R04 |
| BMW | mini:198 | none | miniusatires.com | R04 |
| BMW | mini:199 | none | minivalueservice.com | R04 |
| BMW | mini:20 | none | mini-connected.de | R04 |
| BMW | mini:200 | none | minivancouver.ca | R04 |
| BMW | mini:201 | none | minivaughanwest.ca | R04 |
| BMW | mini:202 | none | minivaughanwest.com | R04 |
| BMW | mini:203 | none | minivictoria.ca | R04 |
| BMW | mini:204 | none | minivictoria.com | R04 |
| BMW | mini:205 | none | minivilledequebec.ca | R04 |
| BMW | mini:206 | none | minivilledequebec.com | R04 |
| BMW | mini:207 | none | miniwholesaleconnect.com | R04 |
| BMW | mini:208 | none | miniwidget.ca | R04 |
| BMW | mini:209 | none | miniwindsor.com | R04 |
| BMW | mini:21 | none | mini-connected.dk | R04 |
| BMW | mini:210 | none | miniworkshop.com | R04 |
| BMW | mini:211 | none | miniyaletown.ca | R04 |
| BMW | mini:212 | none | pugetsoundmini.com | R04 |
| BMW | mini:213 | none | shopminiusa.com | R04 |
| BMW | mini:214 | none | southfloridamini.com | R04 |
| BMW | mini:215 | none | trmini.com | R04 |
| BMW | mini:216 | none | troisrivieresmini.com | R04 |
| BMW | mini:22 | none | mini-connected.ee | R04 |
| BMW | mini:23 | none | mini-connected.es | R04 |
| BMW | mini:24 | none | mini-connected.fi | R04 |
| BMW | mini:25 | none | mini-connected.fr | R04 |
| BMW | mini:26 | none | mini-connected.ie | R04 |
| BMW | mini:27 | none | mini-connected.it | R04 |
| BMW | mini:28 | none | mini-connected.lt | R04 |
| BMW | mini:29 | none | mini-connected.lu | R04 |
| BMW | mini:30 | none | mini-connected.lv | R04 |
| BMW | mini:31 | none | mini-connected.nl | R04 |
| BMW | mini:32 | none | mini-connected.no | R04 |
| BMW | mini:33 | none | mini-connected.pl | R04 |
| BMW | mini:34 | none | mini-connected.pt | R04 |
| BMW | mini:35 | none | mini-connected.se | R04 |
| BMW | mini:36 | none | mini-corporate-sales.com | R04 |
| BMW | mini:37 | none | mini-coupe.ca | R04 |
| BMW | mini:38 | none | mini-dubai.com | R04 |
| BMW | mini:39 | none | mini-e.com | R04 |
| BMW | mini:4 | none | 4myminicard.com | R04 |
| BMW | mini:40 | none | mini-egypt.com | R04 |
| BMW | mini:41 | none | mini-georgia.com | R04 |
| BMW | mini:42 | none | mini-grouparchiv.de | R04 |
| BMW | mini:43 | none | mini-grouparchive.com | R04 |
| BMW | mini:44 | none | mini-jordan.com | R04 |
| BMW | mini:45 | none | mini-ksa.com | R04 |
| BMW | mini:46 | none | mini-kuwait.com | R04 |
| BMW | mini:47 | none | mini-lebanon.com | R04 |
| BMW | mini:48 | none | mini-me.com | R04 |
| BMW | mini:49 | none | mini-oman.com | R04 |
| BMW | mini:5 | none | aboutyourmini.com | R04 |
| BMW | mini:50 | none | mini-qatar.com | R04 |
| BMW | mini:51 | none | mini-srilanka.com | R04 |
| BMW | mini:52 | none | mini-stjohns.ca | R04 |
| BMW | mini:53 | none | mini-stjohns.com | R04 |
| BMW | mini:54 | none | mini-tahiti.com | R04 |
| BMW | mini:55 | none | mini-vietnam.com | R04 |
| BMW | mini:56 | none | mini-windsor.ca | R04 |
| BMW | mini:57 | none | mini-windsor.com | R04 |
| BMW | mini:58 | none | mini.am | R04 |
| BMW | mini:59 | none | mini.at | R04 |
| BMW | mini:6 | none | atlantaminidealers.com | R04 |
| BMW | mini:60 | none | mini.be | R04 |
| BMW | mini:61 | none | mini.bg | R04 |
| BMW | mini:62 | none | mini.by | R04 |
| BMW | mini:64 | none | mini.cc | R04 |
| BMW | mini:65 | none | mini.ch | R04 |
| BMW | mini:68 | none | mini.co.id | R04 |
| BMW | mini:69 | none | mini.co.il | R04 |
| BMW | mini:7 | none | greatergothammini.com | R04 |
| BMW | mini:70 | none | mini.co.kr | R04 |
| BMW | mini:71 | none | mini.co.me | R04 |
| BMW | mini:72 | none | mini.co.th | R04 |
| BMW | mini:74 | none | mini.co.za | R04 |
| BMW | mini:76 | none | mini.com.ar | R04 |
| BMW | mini:77 | none | mini.com.bn | R04 |
| BMW | mini:78 | none | mini.com.br | R04 |
| BMW | mini:8 | none | midatlanticbmwmotorcycles.com | R04 |
| BMW | mini:80 | none | mini.com.cy | R04 |
| BMW | mini:83 | none | mini.com.gr | R04 |
| BMW | mini:85 | none | mini.com.hr | R04 |
| BMW | mini:86 | none | mini.com.mk | R04 |
| BMW | mini:87 | none | mini.com.mo | R04 |
| BMW | mini:88 | none | mini.com.mt | R04 |
| BMW | mini:89 | none | mini.com.mx | R04 |
| BMW | mini:9 | none | mini-abudhabi.com | R04 |
| BMW | mini:90 | none | mini.com.pa | R04 |
| BMW | mini:92 | none | mini.com.ph | R04 |
| BMW | mini:93 | none | mini.com.pl | R04 |
| BMW | mini:94 | none | mini.com.py | R04 |
| BMW | mini:95 | none | mini.com.sg | R04 |
| BMW | mini:96 | none | mini.com.tr | R04 |
| BMW | mini:97 | none | mini.com.tw | R04 |
| BMW | mini:99 | none | mini.cz | R04 |
| Blender | blender:1 | none | bigbuckbunny.org | R05 |
| Blender | blender:3 | none | elephantsdream.org | R05 |
| Bridgestone | bridgestone:10 | none | bridgestone-brand.com | R06 |
| Bridgestone | bridgestone:11 | none | bridgestone-business-service.jp | R06 |
| Bridgestone | bridgestone:13 | none | bridgestone-plt-eng.com | R06 |
| Bridgestone | bridgestone:14 | none | bridgestone-tac-oman.com | R06 |
| Bridgestone | bridgestone:16 | @cn | bridgestone.cn | R07 |
| Bridgestone | bridgestone:32 | none | bridgestonearena.com | R06 |
| Bridgestone | bridgestone:33 | none | bridgestonecntc.com | R06 |
| Bridgestone | bridgestone:36 | none | bridgestonecomercial.com.ar | R06 |
| Bridgestone | bridgestone:4 | none | bandag.cc | R06 |
| Bridgestone | bridgestone:41 | none | bridgestonegz.com | R06 |
| Bridgestone | bridgestone:42 | none | bridgestonela.com | R06 |
| Bridgestone | bridgestone:43 | none | bridgestonemarketing.com | R06 |
| Bridgestone | bridgestone:44 | none | bridgestonemerchandise.com | R06 |
| Bridgestone | bridgestone:45 | none | bridgestonenationalfleet.com | R06 |
| Bridgestone | bridgestone:46 | none | bridgestoneperformance.com | R06 |
| Bridgestone | bridgestone:47 | none | bridgestoneperformancemedia.net | R06 |
| Bridgestone | bridgestone:48 | none | bridgestonerapiddelivery.com | R06 |
| Bridgestone | bridgestone:50 | none | bridgestonesyb.com | R06 |
| Bridgestone | bridgestone:54 | none | bridgestonevan.com | R06 |
| Bridgestone | bridgestone:55 | none | bridgestonewx.com | R06 |
| Bridgestone | bridgestone:56 | none | bs-adreview.com | R06 |
| Bridgestone | bridgestone:58 | none | bsw.co.jp | R06 |
| Bridgestone | bridgestone:59 | none | bsw.jp | R06 |
| Bridgestone | bridgestone:6 | none | blizzak-juken.jp | R06 |
| Bridgestone | bridgestone:61 | none | daytontrucktires.com | R06 |
| Bridgestone | bridgestone:62 | none | ecoforme.jp | R06 |
| Bridgestone | bridgestone:64 | none | jsbridgestone.com | R06 |
| Bridgestone | bridgestone:65 | none | menshin-channel.com | R06 |
| Bridgestone | bridgestone:66 | none | monitrix.net | R06 |
| Bridgestone | bridgestone:67 | none | mr-tireman.jp | R06 |
| Bridgestone | bridgestone:68 | none | mybridgestoneeducation.com | R06 |
| Bridgestone | bridgestone:69 | none | playz.jp | R06 |
| Bridgestone | bridgestone:7 | none | bookmybridgestonetyre.com | R06 |
| Bridgestone | bridgestone:70 | none | potenza.jp | R06 |
| Bridgestone | bridgestone:71 | none | prodrive-japan.com | R06 |
| Bridgestone | bridgestone:72 | none | store-bridgestonesports.com | R06 |
| Bridgestone | bridgestone:73 | none | thetread.com | R06 |
| Bridgestone | bridgestone:80 | none | bastropfirestone.com | R06 |
| Bridgestone | bridgestone:81 | none | crossfitfirestone.com | R06 |
| Bridgestone | bridgestone:88 | none | firestonebpco.com | R06 |
| Bridgestone | bridgestone:9 | none | bridgestone-bandag.com | R06 |
| Bridgestone | bridgestone:91 | none | firestonecomercial.com.ar | R06 |
| Bridgestone | bridgestone:92 | none | firestonecomercial.com.br | R06 |
| Bridgestone | bridgestone:96 | none | firestonedrivestore.com | R06 |
| Bridgestone | bridgestone:97 | none | firestoneip.com | R06 |
| Bridgestone | bridgestone:98 | none | firestonerewards.com | R06 |
| Intuit | intuit:10 | none | intuit.com.au | R09 |
| Intuit | intuit:11 | none | intuit.fr | R09 |
| Intuit | intuit:12 | none | intuitaffiliate.com | R09 |
| Intuit | intuit:15 | none | intuitfullservicepayroll.com | R09 |
| Intuit | intuit:16 | none | intuitinnovationday.com | R09 |
| Intuit | intuit:17 | none | intuitlabs.com | R09 |
| Intuit | intuit:18 | none | intuitpayments.com | R09 |
| Intuit | intuit:20 | none | myproseries.com | R09 |
| Intuit | intuit:21 | none | payroll.com | R09 |
| Intuit | intuit:23 | none | quickbook.com.br | R09 |
| Intuit | intuit:24 | none | quickbooks.co.uk | R09 |
| Intuit | intuit:25 | none | quickbooks.co.za | R09 |
| Intuit | intuit:27 | none | quickbooks.com.au | R09 |
| Intuit | intuit:28 | none | quickbooks.com.br | R09 |
| Intuit | intuit:29 | none | quickbooks.fr | R09 |
| Intuit | intuit:30 | none | quickbooks.in | R09 |
| Intuit | intuit:31 | none | quickbooks2000.com | R09 |
| Intuit | intuit:32 | none | quickbooksenligne.ca | R09 |
| Intuit | intuit:33 | none | quickbooksgetconnected.co.za | R09 |
| Intuit | intuit:34 | none | quickbooksonline.com | R09 |
| Intuit | intuit:35 | none | turbo.com | R09 |
| Intuit | intuit:4 | none | gopayment.com | R08 |
| Intuit | intuit:5 | none | gopayments.com | R09 |
| Intuit | intuit:6 | none | intuit-gopayment.com | R09 |
| Intuit | intuit:8 | none | intuit.co.uk | R09 |
| Kakao | kakao:10 | none | kakaotalk.jp | R10 |
| Kakao | kakao:11 | none | kgslb.com | R10 |
| Kakao | kakao:12 | none | onkakao.net | R10 |
| Kakao | kakao:16 | none | kakao.vc | R10 |
| Kakao | kakao:17 | none | kakaobrain.com | R10 |
| Kakao | kakao:25 | none | kakaobank.io | R10 |
| Kakao | kakao:26 | none | kakaobankcontent.com | R10 |
| Kakao | kakao:36 | none | 1thek.com | R10 |
| Kakao | kakao:37 | none | antenna.co.kr | R10 |
| Kakao | kakao:38 | none | awesomeent.co.kr | R10 |
| Kakao | kakao:39 | none | bhent.co.kr | R10 |
| Kakao | kakao:40 | none | dolphiners.com | R10 |
| Kakao | kakao:41 | none | gleline.com | R10 |
| Kakao | kakao:42 | none | istent.co.kr | R10 |
| Kakao | kakao:43 | none | jwide.co.kr | R10 |
| Kakao | kakao:45 | none | krosspictures.com | R10 |
| Kakao | kakao:46 | none | logosfilm.co.kr | R10 |
| Kakao | kakao:47 | none | megamon.co.kr | R10 |
| Kakao | kakao:49 | none | msoopent.com | R10 |
| Kakao | kakao:5 | none | daumkakao.io | R10 |
| Kakao | kakao:50 | none | ootbstudio.co.kr | R10 |
| Kakao | kakao:51 | none | shownote.com | R10 |
| Kakao | kakao:52 | none | starship-ent.com | R10 |
| Kakao | kakao:53 | none | stuidok110.com | R10 |
| Kakao | kakao:54 | none | vastenm.com | R10 |
| Kakao | kakao:55 | none | zipcine.com | R10 |
| Kakao | kakao:59 | none | daumpcbang.com | R10 |
| Kakao | kakao:62 | none | lionhearts.co.kr | R10 |
| Kakao | kakao:63 | none | metabora.io | R10 |
| Kakao | kakao:64 | none | sena.co.kr | R10 |
| Kakao | kakao:7 | none | kakao.co.kr | R10 |
| Kakao | kakao:76 | none | kpinsurances.com | R10 |
| Kakao | kakao:80 | none | fashionbykakao.com | R10 |
| Kakao | kakao:82 | none | posty.kr | R10 |
| Logitech | logitech:11 | none | logitechg.fr | R11 |
| Logitech | logitech:12 | none | logitechio.com.cn | R07 |
| Logitech | logitech:13 | none | worldsfastestgamer.net | R11 |
| Logitech | logitech:3 | none | logicoolg.com | R11 |
| Logitech | logitech:4 | none | logitech.biz | R11 |
| Logitech | logitech:7 | none | logitech.fr | R11 |
| Logitech | logitech:8 | none | logitech.io | R11 |
| Pearson | pearson:10 | none | connectionslearning.com | R11 |
| Pearson | pearson:11 | none | dombosco.com.br | R11 |
| Pearson | pearson:12 | none | ecpa.fr | R11 |
| Pearson | pearson:13 | none | escapestudios.co.uk | R11 |
| Pearson | pearson:15 | none | integral7.com | R11 |
| Pearson | pearson:16 | none | internationalconnectionsacademy.com | R11 |
| Pearson | pearson:17 | none | longman.ch | R11 |
| Pearson | pearson:18 | none | mut.ch | R11 |
| Pearson | pearson:19 | none | myhelpinglab.com | R11 |
| Pearson | pearson:2 | none | activelearnprimary.com.au | R11 |
| Pearson | pearson:20 | none | mylogiclab.com | R11 |
| Pearson | pearson:21 | none | mypearson.com | R11 |
| Pearson | pearson:22 | none | mypearsonenglish.ch | R11 |
| Pearson | pearson:23 | none | mypearsonshop.com.mx | R11 |
| Pearson | pearson:24 | none | mypearsonshop.mx | R11 |
| Pearson | pearson:25 | none | mysocialworklab.com | R11 |
| Pearson | pearson:26 | none | netname.com.br | R11 |
| Pearson | pearson:27 | none | pearson-anaya.com | R11 |
| Pearson | pearson:29 | none | pearson-schule.ch | R11 |
| Pearson | pearson:3 | none | activeteachonline.com | R11 |
| Pearson | pearson:30 | none | pearson-studium.ch | R11 |
| Pearson | pearson:33 | none | pearson.co.in | R11 |
| Pearson | pearson:36 | none | pearson.com.ar | R12 |
| Pearson | pearson:4 | none | addison-wesley.ch | R11 |
| Pearson | pearson:40 | none | pearson.com.uy | R11 |
| Pearson | pearson:41 | none | pearson.es | R11 |
| Pearson | pearson:49 | none | pearsonassessment.nl | R11 |
| Pearson | pearson:5 | none | adobepress.ch | R11 |
| Pearson | pearson:6 | none | btec.co.uk | R11 |
| Pearson | pearson:68 | none | pearsoncmg.com | R11 |
| Pearson | pearson:69 | none | pearsoncred.com | R11 |
| Pearson | pearson:7 | none | ciscopress.ch | R11 |
| Pearson | pearson:71 | none | pearsoned.com | R11 |
| Pearson | pearson:72 | none | pearsoneducacion.net | R11 |
| Pearson | pearson:73 | none | pearsoneducationbooks.com | R11 |
| Pearson | pearson:74 | none | pearsonelt.ch | R11 |
| Pearson | pearson:76 | none | pearsonenespanol.com | R11 |
| Pearson | pearson:78 | none | pearsoninstitute.ac.za | R11 |
| Pearson | pearson:79 | none | pearsonlongman.ch | R11 |
| Pearson | pearson:81 | none | pearsonperu.pe | R11 |
| Pearson | pearson:85 | none | pearsonvue.net | R11 |
| Pearson | pearson:86 | none | pobl-content.com | R11 |
| Pearson | pearson:87 | none | pvue1.com | R11 |
| Pearson | pearson:88 | none | pvue2.com | R11 |
| Pearson | pearson:89 | none | quatrum.com.br | R11 |
| Pearson | pearson:90 | none | stark-verlag.ch | R11 |
| Pearson | pearson:92 | none | themathsfactor.com | R11 |
| Pearson | pearson:93 | none | xn--pearsonenespaol-brb.com | R11 |
| Razer | razer:2 | @cn | razerapi.com | R07 |
| Razer | razer:3 | none | razerofficial.com | R11 |
| Razer | razer:4 | @cn | razersynapse.com | R07 |
| Razer | razer:5 | none | razersupport.com | R11 |
| Razer | razer:7 | none | razerzone.jp | R11 |
| Vercel | vercel:10 | none | vercel-dns.com | R13 |
| Vercel | vercel:13 | none | vercel.blog | R13 |
| Vercel | vercel:15 | none | vercel.dev | R13 |
| Vercel | vercel:16 | none | vercel.events | R13 |
| Vercel | vercel:18 | none | vercel.pub | R13 |
| Vercel | vercel:19 | none | vercel.sh | R13 |
| Vercel | vercel:2 | none | err.sh | R13 |
| Vercel | vercel:21 | none | zeit-world.co.uk | R13 |
| Vercel | vercel:22 | none | zeit-world.com | R13 |
| Vercel | vercel:23 | none | zeit-world.net | R13 |
| Vercel | vercel:24 | none | zeit-world.org | R13 |
| Vercel | vercel:25 | none | zeit.co | R13 |
| Vercel | vercel:26 | none | zeit.sh | R13 |
| Vercel | vercel:27 | none | zeitworld.com | R13 |
| Vercel | vercel:3 | none | hyper.is | R13 |
| Vercel | vercel:7 | none | static.fun | R13 |
| Vercel | vercel:8 | none | title.sh | R13 |
| Vercel | vercel:9 | none | turborepo.org | R13 |
| Volvo | volvo:10 | none | vfsco.be | R14 |
| Volvo | volvo:100 | @cn | volvogroup.com.cn | R07 |
| Volvo | volvo:101 | none | volvogroup.de | R15 |
| Volvo | volvo:102 | none | volvogroup.fr | R15 |
| Volvo | volvo:103 | none | volvogroup.jp | R15 |
| Volvo | volvo:104 | none | volvogroup.kr | R15 |
| Volvo | volvo:105 | none | volvogroup.mx | R15 |
| Volvo | volvo:106 | none | volvogroup.nl | R15 |
| Volvo | volvo:107 | none | volvogroup.pe | R15 |
| Volvo | volvo:108 | none | volvogroup.pl | R15 |
| Volvo | volvo:109 | none | volvogroup.ru | R15 |
| Volvo | volvo:11 | none | vfsco.bg | R14 |
| Volvo | volvo:110 | none | volvogroup.se | R15 |
| Volvo | volvo:111 | none | volvogrouptruckcenter.nl | R15 |
| Volvo | volvo:112 | none | volvomerchandise.com | R15 |
| Volvo | volvo:114 | none | volvopenta.com.br | R15 |
| Volvo | volvo:115 | none | volvopenta.de | R15 |
| Volvo | volvo:116 | none | volvopenta.es | R15 |
| Volvo | volvo:117 | none | volvopenta.fr | R15 |
| Volvo | volvo:118 | none | volvopenta.it | R15 |
| Volvo | volvo:119 | none | volvopenta.nl | R15 |
| Volvo | volvo:12 | none | vfsco.ca | R14 |
| Volvo | volvo:120 | none | volvopenta.se | R15 |
| Volvo | volvo:121 | none | volvopenta.us | R15 |
| Volvo | volvo:122 | none | volvosaatio.fi | R15 |
| Volvo | volvo:123 | none | volvospares.com | R15 |
| Volvo | volvo:128 | none | volvotrucks.az | R15 |
| Volvo | volvo:13 | none | vfsco.ch | R14 |
| Volvo | volvo:132 | none | volvotrucks.by | R15 |
| Volvo | volvo:14 | none | vfsco.cl | R14 |
| Volvo | volvo:15 | none | vfsco.co.uk | R14 |
| Volvo | volvo:152 | none | volvotrucks.com.kw | R15 |
| Volvo | volvo:16 | none | vfsco.co.za | R14 |
| Volvo | volvo:175 | none | volvotrucks.kz | R15 |
| Volvo | volvo:179 | none | volvotrucks.md | R15 |
| Volvo | volvo:18 | none | vfsco.com.au | R14 |
| Volvo | volvo:183 | none | volvotrucks.net | R15 |
| Volvo | volvo:19 | none | vfsco.com.br | R14 |
| Volvo | volvo:194 | none | volvotrucks.ru | R15 |
| Volvo | volvo:20 | @cn | vfsco.com.cn | R07 |
| Volvo | volvo:206 | none | volvotruckcenter.it | R15 |
| Volvo | volvo:207 | none | volvotruckcenter.kr | R15 |
| Volvo | volvo:208 | none | volvotruckcenter.kz | R15 |
| Volvo | volvo:209 | none | volvotruckcenter.nl | R15 |
| Volvo | volvo:21 | none | vfsco.com.tr | R14 |
| Volvo | volvo:212 | none | volvotruckrental.be | R15 |
| Volvo | volvo:215 | none | udtrucksmeena.com | R15 |
| Volvo | volvo:22 | none | vfsco.cz | R14 |
| Volvo | volvo:23 | none | vfsco.de | R14 |
| Volvo | volvo:24 | none | vfsco.dk | R14 |
| Volvo | volvo:25 | none | vfsco.ee | R14 |
| Volvo | volvo:26 | none | vfsco.es | R14 |
| Volvo | volvo:27 | none | vfsco.fi | R14 |
| Volvo | volvo:28 | none | vfsco.fr | R14 |
| Volvo | volvo:29 | none | vfsco.hu | R14 |
| Volvo | volvo:30 | none | vfsco.ie | R14 |
| Volvo | volvo:31 | none | vfsco.in | R14 |
| Volvo | volvo:32 | none | vfsco.it | R14 |
| Volvo | volvo:33 | none | vfsco.jp | R14 |
| Volvo | volvo:34 | none | vfsco.kr | R14 |
| Volvo | volvo:35 | none | vfsco.lt | R14 |
| Volvo | volvo:36 | none | vfsco.lv | R14 |
| Volvo | volvo:37 | none | vfsco.mx | R14 |
| Volvo | volvo:38 | none | vfsco.nl | R14 |
| Volvo | volvo:39 | none | vfsco.no | R14 |
| Volvo | volvo:4 | none | dynafleetonline.com | R15 |
| Volvo | volvo:40 | none | vfsco.pe | R14 |
| Volvo | volvo:41 | none | vfsco.pl | R14 |
| Volvo | volvo:42 | none | vfsco.ro | R14 |
| Volvo | volvo:43 | none | vfsco.ru | R14 |
| Volvo | volvo:44 | none | vfsco.se | R14 |
| Volvo | volvo:45 | none | vfsco.sk | R14 |
| Volvo | volvo:46 | none | vfsco.us | R14 |
| Volvo | volvo:47 | none | vgcareers.net | R15 |
| Volvo | volvo:48 | none | volvo-truck.nl | R15 |
| Volvo | volvo:49 | none | volvo.ca | R15 |
| Volvo | volvo:5 | none | escandinavia-arg.com | R15 |
| Volvo | volvo:50 | @cn | volvo.cn | R07 |
| Volvo | volvo:52 | @cn | volvo.com.cn | R07 |
| Volvo | volvo:53 | none | volvo.se | R15 |
| Volvo | volvo:57 | none | volvobuses.ca | R16 |
| Volvo | volvo:59 | none | volvobuses.co | R16 |
| Volvo | volvo:6 | none | independentoperatorcn.com | R15 |
| Volvo | volvo:67 | none | volvobuses.com.kw | R16 |
| Volvo | volvo:7 | none | road-crew.com | R15 |
| Volvo | volvo:71 | none | volvobuses.dk | R16 |
| Volvo | volvo:78 | none | volvobuses.it | R16 |
| Volvo | volvo:79 | none | volvobuses.jo | R16 |
| Volvo | volvo:8 | none | udfs.com | R15 |
| Volvo | volvo:81 | none | volvobuses.ma | R16 |
| Volvo | volvo:85 | none | volvobuses.om | R16 |
| Volvo | volvo:88 | none | volvobuses.pl | R16 |
| Volvo | volvo:89 | none | volvobuses.ru | R16 |
| Volvo | volvo:9 | none | vfsco.at | R14 |
| Volvo | volvo:90 | none | volvobuses.se | R16 |
| Volvo | volvo:97 | @cn | volvogroup.cn | R07 |
| Zendesk | zendesk:1 | none | outbound.io | R13 |
| Zendesk | zendesk:3 | none | zdusercontent.com | R13 |
| Zendesk | zendesk:5 | none | zndsk.com | R13 |
| Zendesk | zendesk:6 | none | zopim.com | R13 |
| Zscaler | zscaler:10 | none | zscaler.jp | R13 |
| Zscaler | zscaler:13 | none | zscalergov.net | R13 |
| Zscaler | zscaler:15 | none | zscalershift.com | R13 |
| Zscaler | zscaler:2 | none | securecloudtransformation.com | R13 |
| Zscaler | zscaler:3 | none | securitypreview.com | R13 |
| Zscaler | zscaler:4 | none | threatlabz.com | R13 |
| Zscaler | zscaler:5 | none | zdxbeta.net | R13 |
| Zscaler | zscaler:6 | none | zdxcloud.net | R13 |
| Zscaler | zscaler:7 | none | zpagov.net | R13 |
| Zscaler | zscaler:8 | none | zpath.com | R13 |

[Inference] BMW、Volvo、Pearson、Bridgestone 的 deferred 记录数量大，主要是地区站、金融入口、经销商、活动站或历史域名；不能因为名字相似就补入宽品牌。

## 8. company_tags 与 brand_candidates 缺口

[Fact] category-companies 共 116 个标签：38 个已由品牌目录映射，78 个进入 brand_candidates。另有 24 个现有品牌 source tag 不在 category-companies，但已经由业务目录显式管理。
[Fact] 78 个候选的处置计数为：ADD-CANDIDATE 53 个，NARROW-FIRST 6 个，SPLIT-FIRST 8 个，RECLASSIFY-CATEGORY 1 个，DEFER 10 个；后四类合计 15 个，均不直接加入品牌总包。

已映射 company tags：acer, adobe, amazon, amd, apple, asus, atlassian, autodesk, broadcom, canon, cisco, dell, digitalocean, duolingo, hetzner, hp, ibm, intel, intuit, kakao, lg, logitech, meta, microsoft, mozilla, nvidia, oracle, qnap, qualcomm, razer, salesforce, samsung, sony, spacex, synology, vultr, yahoo, zscaler。

现有品牌但未出现在 category-companies 的 source tags：akamai, blender, bmw, bridgestone, cloudconvert, cloudflare, coursera, edx, evernote, fastly, figma, google, khanacademy, mapbox, notion, pearson, tesla, udemy, vercel, volvo, zendesk, zoho, zoom, zotero。

| Candidate tag | 固定源文件/行号 | 属性与记录 | 代表值 | 官方用途判断 | 处置 / 发布影响 |
|---|---|---:|---|---|---|
| **2gis** | 2gis: lines 2-15; resolved 14 | 14; domain=14; none | 2gis.ae, 2gis.am, 2gis.az, 2gis.by, 2gis.com, 2gis.com.cy… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **alibabacloud** | alibabacloud: lines 1-9,11-14; resolved 13 | 13; domain=9, full=4; @!cn=9, @cn=4 | alibabacloud.co.in, alibabacloud.com, alibabacloud.com.au, alibabacloud.com.hk, alibabacloud.com.my, alibabacloud.com.sg… | [Fact] contains cloud/hosting or multi-service namespaces。[Inference] add only verified control-plane/product hosts。 | NARROW-FIRST |
| **alphabet** | alphabet: lines 6-15; resolved 1146 | 1146; domain=899, full=245, regexp=2; @!cn=7, @ads=55, @cn=126, @telemetry=5 | abc.xyz, calicolabs.com, capitalg.com, gfiber.com, gv.com, isomorphiclabs.com… | [Fact] combines parent, child products, ads, certificates or multiple services。[Inference] split before brand aggregate。 | SPLIT-FIRST |
| **anexia** | anexia: lines 3-11; resolved 33 | 33; domain=33; none | anexia.at, anexia.com, anexia-engine.com, anexia-it.com, fifthns.com, firstns.cc… | [Unknown] self-use, tenant boundary or product role is not strong enough for a new brand bundle。 | DEFER |
| **att** | att: lines 4-64,67-70,75-138,141; resolved 135 | 135; domain=135; @cn=2 | accbusiness.com, atandt.com, att-bundles.com, att-japan.com, att-mail.com, att-promotions.com… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **bandwagonhost** | bandwagonhost: lines 1-7; resolved 7 | 7; domain=7; none | bandwagonhost.com, bwh1.net, bwh8.net, bwh81.net, bwh88.net, bwh89.net… | [Unknown] self-use, tenant boundary or product role is not strong enough for a new brand bundle。 | DEFER |
| **beget** | beget: lines 1-14; resolved 14 | 14; domain=14; none | beget.app, beget.cloud, beget.com, beget.de, beget.email, beget.hosting… | [Unknown] self-use, tenant boundary or product role is not strong enough for a new brand bundle。 | DEFER |
| **blurams** | blurams: lines 1-2; resolved 2 | 2; domain=2; none | blurams.app, blurams.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **canva** | canva: lines 2-5,7-8; resolved 6 | 6; domain=6; none | affinity.api.serifservices.com, affinity.studio, affinity-beta.s3.amazonaws.com, affinity-lessons.s3.amazonaws.com, canva.com, canvastatus.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **carrotquest** | carrotquest: lines 1-12,15-25; resolved 23 | 23; domain=12, full=11; @ads=11 | carrot-mail.io, carrotquest-mail.io, carrotquest.app, carrotquest.io, carrottrack.app, dashly.app… | [Fact] combines parent, child products, ads, certificates or multiple services。[Inference] split before brand aggregate。 | SPLIT-FIRST |
| **category-remote-control** | category-remote-control: lines 3-5; resolved 8 | 8; domain=6, full=2; @cn=1 | anydesk.com, nomachine.com, rustdesk.com, teamviewer.cn, teamviewer.com, teamviewer.us… | [Fact] use category, not one company。[Inference] keep under Remote Control。 | RECLASSIFY-CATEGORY |
| **chegg** | chegg: lines 1-2; resolved 2 | 2; domain=2; none | chegg.com, cheggcdn.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **cloudcone** | cloudcone: lines 1-4; resolved 4 | 4; domain=4; none | clco.cc, cloudc.one, cloudcone.com, cloudcone.net | [Unknown] self-use, tenant boundary or product role is not strong enough for a new brand bundle。 | DEFER |
| **collabora** | collabora: lines 1-4; resolved 4 | 4; domain=4; none | collabora.co.uk, collabora.com, collabora.org, collaboraoffice.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **comodo** | comodo: lines 1-2; resolved 2 | 2; domain=2; none | comodo.com, comodo.net | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **corel** | corel: lines 1-5; resolved 5 | 5; domain=5; none | corel.com, corel.net, coreldraw.app, coreldraw.com, corelstore.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **dmit** | dmit: lines 1-2; resolved 2 | 2; domain=2; none | dmit.io, dmit.sh | [Unknown] self-use, tenant boundary or product role is not strong enough for a new brand bundle。 | DEFER |
| **drweb** | drweb: lines 1-12; resolved 12 | 12; domain=12; none | drweb.by, drweb.cn, drweb.co.jp, drweb.com, drweb.fr, drweb.kz… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **envybox** | envybox: lines 1-20,23; resolved 21 | 21; domain=21; none | bananacall.ru, beesbfl.ru, beescrm.ru, bimsaas.ru, callbackkiller.com, cbkiller.com… | [Unknown] self-use, tenant boundary or product role is not strong enough for a new brand bundle。 | DEFER |
| **faronics** | faronics: lines 1-17,19; resolved 18 | 18; domain=17, full=1; none | clickedu.co.uk, deepfreeze.co.uk, deepfreeze.com, deepfreeze.com.br, deepfreeze.eu, deepfreeze.net… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **genotek-ru** | genotek-ru: lines 1-6,9-11; resolved 9 | 9; domain=9; none | genetic-technologies.am, genotek.am, genotek.es, genotek.eu, genotek.health, genotek.ru… | [Unknown] self-use, tenant boundary or product role is not strong enough for a new brand bundle。 | DEFER |
| **giffgaff** | giffgaff: lines 1-2; resolved 2 | 2; domain=2; none | giffgaff.com, giffgaff.design | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **gigabyte** | gigabyte: lines 1-4,6-8; resolved 7 | 7; domain=4, full=3; @cn=2 | aorus.com, aoruszone.cn, gigabyte.cn, gigabyte.com, gigabyte2.azureedge.net, sa78gs.wpc.edgecastcdn.net… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **gmo-internet** | gmo-internet: lines 6,16-150; resolved 157 | 157; domain=155, full=2; @cn=7 | alphassl.com, easy-signing.com, globalsign-media.com, globalsign.be, globalsign.ch, globalsign.cloud… | [Fact] combines parent, child products, ads, certificates or multiple services。[Inference] split before brand aggregate。 | SPLIT-FIRST |
| **godaddy** | godaddy: lines 2,4-7; resolved 5 | 5; domain=5; none | godaddy, godaddy.com, godaddy.net, wsimg.com, x.co | [Fact] contains cloud/hosting or multi-service namespaces。[Inference] add only verified control-plane/product hosts。 | NARROW-FIRST |
| **group-ib** | group-ib: lines 1-24,27-32; resolved 30 | 30; domain=30; none | antiphishing.nl, antiphishing.ru, cert-gib.com, cert-gib.ru, cybercrimecon.com, gibdev.net… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **headhunter** | headhunter: lines 1-8; resolved 8 | 8; domain=8; none | hh.by, hh.kz, hh.ru, hhcdn.ru, rabota.by, setka.ru… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **hinet** | hinet: lines 3-7; resolved 10 | 10; domain=10; none | cht.com.tw, chtf.org.tw, emome.net, hinet.net, xuite.net, eca.hinet.net… | [Fact] combines parent, child products, ads, certificates or multiple services。[Inference] split before brand aggregate。 | SPLIT-FIRST |
| **hkbn** | hkbn: lines 1-6; resolved 6 | 6; domain=6; none | csifund.org, hkbn.com.hk, hkbn.net, hkbnes.net, jos.com, speedtest.com.hk | [Fact] contains cloud/hosting or multi-service namespaces。[Inference] add only verified control-plane/product hosts。 | NARROW-FIRST |
| **hpe** | hpe: lines 2-16,18; resolved 16 | 16; domain=15, full=1; none | greenlakeaas.com, greenlakehybridcloud.com, hewlett-packard.asia, hewlett-packard.ch, hewlett-packard.co.il, hewlett-packard.co.uk… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **hubblephone** | hubblephone: lines 1-2; resolved 2 | 2; domain=2; none | hubblephone.com, tsi.ai | [Unknown] self-use, tenant boundary or product role is not strong enough for a new brand bundle。 | DEFER |
| **ibkr** | ibkr: lines 1-21; resolved 21 | 21; domain=21; none | ibkr.ca, ibkr.co.in, ibkr.co.uk, ibkr.com, ibkr.com.au, ibkr.com.hk… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **ideco-ru** | ideco-ru: lines 1-3; resolved 3 | 3; domain=3; none | ideco.dev, ideco.ru, idecosoftware.ru | [Unknown] self-use, tenant boundary or product role is not strong enough for a new brand bundle。 | DEFER |
| **inshot** | inshot: lines 1-3; resolved 3 | 3; domain=3; none | inshot.cc, inshot.com, inshotapp.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **ixsystems** | ixsystems: lines 1-2; resolved 2 | 2; domain=2; none | ixsystems.com, truenas.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **kaspersky** | kaspersky: lines 1-2,5-38,40-43,45-136; resolved 132 | 132; domain=36, full=96; @cn=97 | kaspersky-labs.com, kaspersky.com, kaspersky.be, kaspersky.ca, kaspersky.co.in, kaspersky.co.jp… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **louisvuitton** | louisvuitton: lines 1-3; resolved 3 | 3; domain=3; @cn=2 | louisvuitton.cn, louisvuitton.com, lvcampaign.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **mailru-group** | mailru-group: lines 6-38,41-42,45-48,51-104,107-121,126-130,133-136,139-153,156-160,163-218,221-224,227-228,231-236,239-241,244-245,250-255,258,261-262,265-266,269-271,274-275; resolved 301 | 301; domain=253, full=48; @ads=70, @telemetry=14 | dzen.ru, log.dzen.ru, ms.dzen.ru, dzeninfra.ru, armgs.team, bargipsy.com… | [Fact] combines parent, child products, ads, certificates or multiple services。[Inference] split before brand aggregate。 | SPLIT-FIRST |
| **megafon** | megafon: lines 1-14,17-19; resolved 17 | 17; domain=17; none | inplat.ru, megafon.cloud, megafon.com, megafon.ru, megafonpro.ru, megapbx.ru… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **mikrotik** | mikrotik: lines 1-4; resolved 4 | 4; domain=4; none | mikrotik.com, mt.lv, mynetname.net, routerboard.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **mindbox** | mindbox: lines 1-12,15-24; resolved 22 | 22; domain=15, full=7; @ads=10, @telemetry=2 | botmechanic.io, ceosummit.ru, mind-box.ru, mindbox-notifications.ru, mindbox.cloud, mindbox.group… | [Fact] combines parent, child products, ads, certificates or multiple services。[Inference] split before brand aggregate。 | SPLIT-FIRST |
| **mindgeek** | mindgeek: lines 3; resolved 47 | 47; domain=47; none | brazzer.com, brazzers.com, brazzers.xxx, brazzersnetwork.com, mofos.com, digitalplayground.com… | [Fact] combines parent, child products, ads, certificates or multiple services。[Inference] split before brand aggregate。 | SPLIT-FIRST |
| **motorola** | motorola: lines 2-23,25-27; resolved 25 | 25; domain=25; none | hellomoto.com, moto.com, motorola.ca, motorola.cl, motorola.co, motorola.co.id… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **msi** | msi: lines 1-2; resolved 2 | 2; domain=2; none | msi.cn, msi.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **mts-ru** | mts-ru: lines 1-3,6-7,10-11,14-17,20,23-24,27; resolved 15 | 15; domain=15; @ads=2 | mts-ws.net, mts.ru, mymts.ru, mgts.ru, spd-mgts.ru, a.mts.ru… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **musixmatch** | musixmatch: lines 1-2; resolved 2 | 2; domain=2; none | musixmatch.com, mxmcdn.net | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **mxroute** | mxroute: lines 1-5; resolved 5 | 5; domain=5; none | mxlogin.com, mxroute.com, mxroutedocs.com, mxroutehelp.com, mxrouting.net | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **naver** | naver: lines 5-11,15-19,23,27-29,33-37,41-49; resolved 50 | 50; domain=50; none | gcld-line.com, lin.ee, line-apps-beta.com, line-apps-rc.com, line-apps.com, line-beta.me… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **neuralink** | neuralink: lines 1; resolved 1 | 1; domain=1; none | neuralink.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **nic-ru** | nic-ru: lines 1-4; resolved 4 | 4; domain=4; none | nichost.ru, nic.ru, r01.ru, sweb.ru | [Unknown] self-use, tenant boundary or product role is not strong enough for a new brand bundle。 | DEFER |
| **openweather** | openweather: lines 1-2; resolved 2 | 2; domain=2; none | openweather.co.uk, openweathermap.org | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **panasonic** | panasonic: lines 2,4-7; resolved 5 | 5; domain=5; @cn=1 | panasonic, panasonic.cn, panasonic.com, panasonic.jp, technics.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **pccw** | pccw: lines 6,8-10,13; resolved 31 | 31; domain=26, full=4, regexp=1; none | hkt, 1010.com.hk, esmarthealth.com, hkcsl.com, hkt-enterprise.com, hkt-eye.com… | [Fact] combines parent, child products, ads, certificates or multiple services。[Inference] split before brand aggregate。 | SPLIT-FIRST |
| **plex** | plex: lines 3-6; resolved 4 | 4; domain=4; none | plex.com, plex.services, plex.tv, plexapp.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **progress** | progress: lines 3-8; resolved 6 | 6; domain=6; none | chef.io, getfiddler.com, kemptechnologies.com, progress.com, sharefile.com, telerik.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **qwant** | qwant: lines 1-4; resolved 4 | 4; domain=4; none | qwant.com, qwant.de, qwant.fr, qwant.it | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **regru** | regru: lines 1-3; resolved 3 | 3; domain=3; none | reg.cloud, reg.com, reg.ru | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **rostelecom** | rostelecom: lines 3-9,12; resolved 13 | 13; domain=12, full=1; @ads=1, @telemetry=1 | azbukainterneta.ru, o7.com, onlime.ru, rostelecom-rb.ru, rostelecom.ru, rt.ru… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **selectel** | selectel: lines 1-24; resolved 24 | 24; domain=24; none | chipcore.com, chipcore.ru, haicomdc.com, haicomdc.ru, haicomgroup.ru, itirex.ru… | [Fact] contains cloud/hosting or multi-service namespaces。[Inference] add only verified control-plane/product hosts。 | NARROW-FIRST |
| **skyperfect** | skyperfect: lines 2,5,8,11-12,15,18; resolved 7 | 7; domain=7; none | skyperfectjsat.space, sptvbroadcast.com, spcc-sp.com, skyperfectv.co.jp, hominis.media, jsati.com… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **smartone** | smartone: lines 1-15; resolved 15 | 15; domain=15; none | barkadahansasmartone.com, healthreach.hk, hkcircleapp.com, homephoneplus.com, ip73.com, s-cashonmobile.com… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **snap** | snap: lines 1,3-9,11; resolved 9 | 9; domain=8, full=1; @ads=1 | snapads.com, sc-cdn.net, sc-gw.com, sc-static.net, snap-dev.net, snap.com… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **spaceship** | spaceship: lines 3; resolved 2 | 2; domain=2; none | spacemail.com, spaceship.com | [Fact] contains cloud/hosting or multi-service namespaces。[Inference] add only verified control-plane/product hosts。 | NARROW-FIRST |
| **st** | st: lines 1-2; resolved 2 | 2; domain=2; @cn=1 | st.com, stmicroelectronics.com.cn | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **symantec** | symantec: lines 1-2; resolved 2 | 2; domain=2; none | symantec.com, symantecliveupdate.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **t2-ru** | t2-ru: lines 1-3; resolved 3 | 3; domain=3; none | b2c-digest.ru, t2.ru, tele2.ru | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **theboringcompany** | theboringcompany: lines 1; resolved 1 | 1; domain=1; none | boringcompany.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **timeweb** | timeweb: lines 1-10; resolved 10 | 10; domain=10; none | timeweb.cloud, timeweb.com, timeweb.org, timeweb.tech, timewebcloud.kz, tw1.ru… | [Fact] contains cloud/hosting or multi-service namespaces。[Inference] add only verified control-plane/product hosts。 | NARROW-FIRST |
| **tonec** | tonec: lines 1-3; resolved 3 | 3; domain=3; none | internetdownloadmanager.com, registeridm.com, tonec.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **uber** | uber: lines 1-3; resolved 3 | 3; domain=3; none | uber-assets.com, uber.com, ubereats.com | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **ubiquiti** | ubiquiti: lines 1-13; resolved 13 | 13; domain=13; @cn=7 | amplifi.com, amplifi.com.cn, frontrow.com.cn, frontrow.com, ubncloud.com, ubnt.com… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **ucoz** | ucoz: lines 3-24,27-28,31-32,35-38,41-47; resolved 37 | 37; domain=37; none | ucoz.ae, ucoz.club, ucoz.co, ucoz.co.il, ucoz.co.uk, ucoz.com… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **verisign** | verisign: lines 1-33; resolved 33 | 33; domain=33; none | verisign.asia, verisign.biz, verisign.ch, verisign.co.in, verisign.co.uk, verisign.com… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **verizon** | verizon: lines 2-16; resolved 15 | 15; domain=15; none | oath.cloud, oath.com, ouroath.com, static-verizon.com, uplynk.com, verizon.com… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **westerndigital** | westerndigital: lines 1-23; resolved 23 | 23; domain=23; @cn=1 | g-technology.com, sandisk.ae, sandisk.it, sandisk.cn, sandisk.co.jp, sandisk.co.kr… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **wisekey** | wisekey: lines 1-4; resolved 4 | 4; domain=4; none | wisecoin.com, wiseid.com, wisekey.com, wisekey.com.hk | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **xtom** | xtom: lines 1-12; resolved 12 | 12; domain=12; none | v.ps, vps.hosting, xtom.au, xtom.com, xtom.de, xtom.ee… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |
| **yandex** | yandex: lines 4,7,9-117,120-140,143-162; resolved 157 | 157; domain=139, full=18; @ads=41, @cn=1, @telemetry=18 | kinopoisk.ru, kinopoisk-ru.clstorage.net, kp.yandex.net, kp-config-smart-tv.akamaized.net, kp-configs-smart-tv.s3.eu-central-1.amazonaws.com, yandex… | [Fact] clean first-party-looking roots without dominant ads/telemetry。[Inference] suitable for next catalog after official page and child/region review。 | ADD-CANDIDATE |

### 可优先补入的候选

ADD-CANDIDATE 第一批：2gis, att, blurams, canva, chegg, collabora, comodo, corel, drweb, faronics, giffgaff, gigabyte, group-ib, headhunter, hpe, ibkr, inshot, ixsystems, kaspersky, louisvuitton, megafon, mikrotik, motorola, msi, mts-ru, musixmatch, mxroute, naver, neuralink, openweather, panasonic, plex, progress, qwant, regru, rostelecom, skyperfect, smartone, snap, st, symantec, t2-ru, theboringcompany, tonec, uber, ubiquiti, ucoz, verisign, verizon, westerndigital, wisekey, xtom, yandex。 [Inference] 这些标签适合先建独立品牌/服务目录条目，但仍要给出官方证据、子域边界、地区属性和共享 CDN 处理。

NARROW-FIRST / SPLIT-FIRST：alibabacloud, alphabet, carrotquest, category-remote-control, gmo-internet, godaddy, hinet, hkbn, mailru-group, mindbox, mindgeek, pccw, selectel, spaceship, timeweb。alibabacloud、alphabet、mailru-group、pccw、gmo-internet、hinet、mindbox、carrotquest、mindgeek 不能把全部源记录塞进一个宽品牌。

DEFER：anexia, bandwagonhost, beget, cloudcone, dmit, envybox, genotek-ru, hubblephone, ideco-ru, nic-ru。这些条目需要官方自用证明或租户边界证据。

- alphabet：包含 Google/Alphabet 体系的大量子标签和广告、遥测、地区记录；它是企业父级聚合线索，不应取代 Google、Google AI、YouTube 等细分。
- alibabacloud：同时有 @!cn 国际根域和 @cn 控制面；Alibaba Cloud 可以独立存在，但 OSS/对象存储客户租户不能被当成 Alibaba 官方业务。
- category-remote-control：包含 AnyDesk、NoMachine、RustDesk、TeamViewer，是用途集合，不是一个品牌。
- gmo-internet、hinet、pccw、mailru-group：一个源标签聚合多个子品牌、证书、通信或媒体服务，先拆分再决定品牌。
- carrotquest、mindbox、yandex：源记录含广告/遥测或多产品域，只有排除广告/遥测并写清产品用途后才能进入品牌总包。

## 9. 官方用途证据登记

一方来源证明产品或服务存在，不自动证明所有上游辅助域名的所有权。

| 编号 | 适用品牌 | 一方来源 | 证明范围 |
|---|---|---|---|
| BR01 | AMD | [www.amd.com/en/products/processors](https://www.amd.com/en/products/processors) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR02 | ASUS | [www.asus.com](https://www.asus.com/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR03 | Acer | [www.acer.com.cn/user-agreement.html](https://www.acer.com.cn/user-agreement.html) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR04 | Adobe | [www.adobe.com/creativecloud.html](https://www.adobe.com/creativecloud.html) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR05 | Akamai | [www.akamai.com/products/content-delivery-network](https://www.akamai.com/products/content-delivery-network) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 [Inference] 云/CDN/平台客户命名空间按共享基础设施处理。 |
| BR06 | Amazon | [www.aboutamazon.com/what-we-do](https://www.aboutamazon.com/what-we-do) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 [Inference] 云/CDN/平台客户命名空间按共享基础设施处理。 |
| BR07 | Apple | [www.apple.com/services](https://www.apple.com/services/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR08 | Atlassian | [www.atlassian.com/software](https://www.atlassian.com/software) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR09 | Autodesk | [www.autodesk.com/products](https://www.autodesk.com/products) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR10 | BMW | [www.miniusa.com](https://www.miniusa.com/)<br>[www.bmw.com.cn](https://www.bmw.com.cn/)<br>[www.press.bmwgroup.com/global](https://www.press.bmwgroup.com/global) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR11 | Blender | [docs.blender.org](https://docs.blender.org/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR12 | Bridgestone | [www.bridgestone.com](https://www.bridgestone.com/)<br>[www.bridgestone.co.jp](https://www.bridgestone.co.jp/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR13 | Broadcom | [www.broadcom.com/products/software/cloud-foundation](https://www.broadcom.com/products/software/cloud-foundation) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR14 | Canon | [global.canon/en](https://global.canon/en/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR15 | Cisco | [www.cisco.com/c/en/us/products/index.html](https://www.cisco.com/c/en/us/products/index.html) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR16 | CloudConvert | [cloudconvert.com](https://cloudconvert.com/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR17 | Cloudflare | [www.cloudflare.com/products](https://www.cloudflare.com/products/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 [Inference] 云/CDN/平台客户命名空间按共享基础设施处理。 |
| BR18 | Coursera | [www.coursera.org](https://www.coursera.org/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR19 | Dell | [www.dell.com/en-us/shop](https://www.dell.com/en-us/shop) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR20 | DigitalOcean | [www.digitalocean.com/products](https://www.digitalocean.com/products) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 [Inference] 云/CDN/平台客户命名空间按共享基础设施处理。 |
| BR21 | Duolingo | [www.duolingo.com](https://www.duolingo.com/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR22 | Evernote | [evernote.com](https://evernote.com/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR23 | Fastly | [www.fastly.com/products](https://www.fastly.com/products) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 [Inference] 云/CDN/平台客户命名空间按共享基础设施处理。 |
| BR24 | Figma | [www.figma.com/design](https://www.figma.com/design/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR25 | Google | [about.google/products](https://about.google/products/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR26 | HP | [www.hp.com/us-en/shop](https://www.hp.com/us-en/shop) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR27 | Hetzner | [www.hetzner.com/cloud](https://www.hetzner.com/cloud) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 [Inference] 云/CDN/平台客户命名空间按共享基础设施处理。 |
| BR28 | IBM | [www.ibm.com/products](https://www.ibm.com/products) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR29 | Intel | [www.intel.com/content/www/us/en/products/overview.html](https://www.intel.com/content/www/us/en/products/overview.html) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR30 | Intuit | [www.intuit.com](https://www.intuit.com/)<br>[turbotax.intuit.com](https://turbotax.intuit.com/)<br>[www.turbotax.com](https://www.turbotax.com/)<br>[developer.intuit.com/docs/api/accounting/account](https://developer.intuit.com/docs/api/accounting/account)<br>…（catalog 另有 3 个来源） | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR31 | Kakao | [www.kakaocorp.com/page/service/service](https://www.kakaocorp.com/page/service/service)<br>[www.kakaoenterprise.com](https://www.kakaoenterprise.com/)<br>[www.kakaobank.com](https://www.kakaobank.com/)<br>[www.kakaopay.com](https://www.kakaopay.com/)<br>…（catalog 另有 10 个来源） | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR32 | Khan Academy | [github.com/Khan/perseus/blob/091a0a598898d27a49498c4693eb68f683b57edd/packages/perseus-editor/src/widgets/image-editor/components/image-url-input.tsx](https://github.com/Khan/perseus/blob/091a0a598898d27a49498c4693eb68f683b57edd/packages/perseus-editor/src/widgets/image-editor/components/image-url-input.tsx)<br>[github.com/Khan/live-editor/blob/a994de841d1e3dc9d956cb2d0b5c851b11d04aee/demos/simple/test-audio.json](https://github.com/Khan/live-editor/blob/a994de841d1e3dc9d956cb2d0b5c851b11d04aee/demos/simple/test-audio.json) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR33 | LG | [www.lg.com/us](https://www.lg.com/us) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR34 | Logitech | [www.logitech.com](https://www.logitech.com/)<br>[www.logitechg.com](https://www.logitechg.com/)<br>[www.logi.com](https://www.logi.com/)<br>[www.logicool.co.jp](https://www.logicool.co.jp/)<br>…（catalog 另有 3 个来源） | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR35 | Mapbox | [www.mapbox.com](https://www.mapbox.com/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR36 | Meta | [about.meta.com/technologies](https://about.meta.com/technologies/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR37 | Microsoft | [www.microsoft.com/en-us/microsoft-365/business](https://www.microsoft.com/en-us/microsoft-365/business) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR38 | Mozilla | [www.mozilla.org/en-US/products](https://www.mozilla.org/en-US/products/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR39 | NVIDIA | [www.nvidia.com/en-us](https://www.nvidia.com/en-us/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR40 | Notion | [www.notion.so/product](https://www.notion.so/product) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR41 | Oracle | [www.oracle.com/products](https://www.oracle.com/products/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR42 | Pearson | [www.pearson.com/en-gb.html](https://www.pearson.com/en-gb.html)<br>[www.pearson.com.cn/About/LegalNotice](https://www.pearson.com.cn/About/LegalNotice)<br>[www.pearsonvue.com](https://www.pearsonvue.com/)<br>[www.pearsonassessments.com](https://www.pearsonassessments.com/)<br>…（catalog 另有 29 个来源） | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR43 | QNAP | [www.qnap.com/en-us](https://www.qnap.com/en-us/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR44 | Qualcomm | [www.qualcomm.com/products](https://www.qualcomm.com/products) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR45 | Razer | [www.razer.com](https://www.razer.com/)<br>[www.razerzone.com](https://www.razerzone.com/)<br>[cn.razerzone.com](https://cn.razerzone.com/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR46 | Salesforce | [www.salesforce.com/products](https://www.salesforce.com/products/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR47 | Samsung | [www.samsung.com/us/mobile](https://www.samsung.com/us/mobile/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR48 | Sony | [www.sony.com/en/SonyInfo/Products](https://www.sony.com/en/SonyInfo/Products/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR49 | SpaceX | [www.starlink.com](https://www.starlink.com/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR50 | Synology | [www.synology.com/en-us/products](https://www.synology.com/en-us/products) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR51 | Tesla | [www.tesla.com](https://www.tesla.com/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR52 | Udemy | [api.github.com/orgs/udemy](https://api.github.com/orgs/udemy)<br>[github.com/v2fly/domain-list-community/blob/de0da556efcedcde5a4f8e8499207418de689981/data/udemy](https://github.com/v2fly/domain-list-community/blob/de0da556efcedcde5a4f8e8499207418de689981/data/udemy) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR53 | Vercel | [vercel.com](https://vercel.com/)<br>[www.vercel-status.com](https://www.vercel-status.com/)<br>[nextjs.org](https://nextjs.org/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 [Inference] 云/CDN/平台客户命名空间按共享基础设施处理。 |
| BR54 | Volvo | [www.volvogroup.com](https://www.volvogroup.com/)<br>[www.volvogroup.com/en/about-us/brands.html](https://www.volvogroup.com/en/about-us/brands.html) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR55 | Vultr | [www.vultr.com/products](https://www.vultr.com/products/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 [Inference] 云/CDN/平台客户命名空间按共享基础设施处理。 |
| BR56 | Yahoo | [www.yahoo.com](https://www.yahoo.com/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR57 | Zendesk | [www.zendesk.com](https://www.zendesk.com/)<br>[api.github.com/orgs/zendesk](https://api.github.com/orgs/zendesk) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR58 | Zoho | [www.zoho.com](https://www.zoho.com/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR59 | Zoom | [www.zoom.com/en/products](https://www.zoom.com/en/products/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR60 | Zotero | [www.zotero.org/support/sync](https://www.zotero.org/support/sync)<br>[www.zotero.org](https://www.zotero.org/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR61 | Zscaler | [www.zscaler.com](https://www.zscaler.com/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |
| BR62 | edX | [www.edx.org](https://www.edx.org/) | [Fact] 官方公司/产品/网络文档；[Unknown] 未逐主机证明的辅助域名仍需单独核实。 |

### 本轮关键网络与共享云来源

| 编号 | 来源 | 链接 | 证据范围 |
|---|---|---|---|
| G1 | Google Gemini App firewall settings | [knowledge.workspace.google.com/admin/generative-ai/gemini-app/gemini-app-firewall-settings](https://knowledge.workspace.google.com/admin/generative-ai/gemini-app/gemini-app-firewall-settings) | Gemini 连接所需主机；不证明专属用途。 |
| G2 | Google Android Enterprise network requirements | [support.google.com/work/android/answer/10513641](https://support.google.com/work/android/answer/10513641) | 账户认证与 Android 企业网络要求。 |
| A1 | Apple products on enterprise networks | [support.apple.com/en-us/101555](https://support.apple.com/en-us/101555) | APNs、账户与企业网络主机要求。 |
| M1 | Microsoft WNS firewall allowlist | [learn.microsoft.com/en-us/windows/apps/develop/notifications/push-notifications/firewall-allowlist-config](https://learn.microsoft.com/en-us/windows/apps/develop/notifications/push-notifications/firewall-allowlist-config) | WNS notify.windows.com / wns.windows.com 服务空间。 |
| AWS1 | AWS products | [aws.amazon.com/products](https://aws.amazon.com/products/) | AWS 产品存在；不能证明客户租户归 AWS 所有。 |
| AZ1 | Azure products | [azure.microsoft.com/en-us/products](https://azure.microsoft.com/en-us/products/) | Azure 产品存在；客户站点仍是共享云边界。 |
| CF1 | Cloudflare CDN | [www.cloudflare.com/products/cdn](https://www.cloudflare.com/products/cdn/) | CDN 服务第三方内容；不能证明具体站点属于 Cloudflare。 |
| AK1 | Akamai CDN | [www.akamai.com/products/content-delivery-network](https://www.akamai.com/products/content-delivery-network) | CDN/边缘交付共享基础设施。 |
| FA1 | Fastly products | [www.fastly.com/products](https://www.fastly.com/products) | 边缘交付与安全平台；具体站点需要独立证据。 |
| BLOG1 | Blogger | [www.blogger.com](https://www.blogger.com/) | Blogspot/Blogger 产品存在。 |
| REG1 | Google Registry | [www.registry.google](https://www.registry.google/) | Google Registry 产品存在。 |
| DEP1 | Open Source Insights / deps.dev | [deps.dev](https://deps.dev/) | 开发者依赖与供应链分析服务。 |
| WF1 | Whole Foods Market | [www.wholefoodsmarket.com](https://www.wholefoodsmarket.com/) | Whole Foods 零售服务存在；与 Amazon 的关系单独记录。 |

## 10. 发布影响与下一步

- [Fact] 本轮审计没有改生产规则；结论只落在本报告。
- [Inference] 下一轮优先处理第 6 节官方锚点和第 8 节 ADD-CANDIDATE 标签；加入前建立 registry 记录和 source evidence。
- [Inference] 第 7 节 891 条 deferred 继续暂缓；先补 host-level official evidence，再决定 catalog、approved、limited、excluded 或继续 deferred。
- [Fact] 已确认的品牌、产品、地区和用途重叠都保留；不要因为首匹配顺序而从其他普通订阅删除。
- [Inference] 共享云/CDN 记录若要收缩，需要明确迁移记录和同批次发布证明；本报告没有授权直接删改。

## 11. 审计限制

- [Unknown] 本报告不能证明设备实际加载了哪一个订阅版本，也不能替代客户端运行时路由测试。
- [Unknown] DNS 解析结果、CDN 节点和云租户归属会变化；它们不替代固定上游行号和官方用途证据。
- [Fact] 远端 origin/main 与工作树存在版本差异；当前版一律指本地草稿，不指代 GitHub 已发布内容。
