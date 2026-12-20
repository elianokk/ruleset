# Round 14：政策、内容与网络工具组旁路审计

审计日期：2026-12-20。
实际工作树：C:/Users/靓仔刘刘/.codex/worktrees/ruleset-main/ruleset。
写入边界：本轮只新增本研究文件；不修改生产规则、registry、canonical、客户端产物、工作流，不重建，不推送。

## 1. 固定审计快照

- [Fact] 上游：Loyalsoldier/v2ray-rules-dat tag 202612192203；v2fly commit eed93f0164d3309ec4e987dbac484223820e1b14。
- [Fact] 本报告读取固定临时快照，不再读取会被后台刷新覆盖的生产 registry。upstream-group-review.json SHA-256：cbcbc79ca41b68c3f57d17ac1897a4f54ea42ef87b69128b61f6894811ea10b0；source-dispositions.json SHA-256：d1c2736e21da76c85a6cf83487ddf89085f8c6d4dbbf0c79cbb1070b101ba434。
- [Fact] 该快照共有 1,569 个上游组：131 个 review_status=incomplete，1438 个 complete。交接摘要中的 340，以及此前中间读取到的 327、190、148，均不是本报告的事实基线。
- [Fact] 仍未完成且落入本轮政策范围的组为 17 个：公开 BT/下载/分享 8，抗审查研究/安全服务 1，短链 3，广告/跟踪 4，语义不明网络服务 1。成人内容、VPN/代理、TLD/地区/本地网络容器在该快照中没有剩余未完成组。
- [Fact] PrivateTracker 只收录私有 BT 站点和已登记 Tracker。公开 BT、镜像、下载站和文件/图片分享服务不会因为名称相似而进入 PrivateTracker。
- [Fact] Ads/PCDN/Privacy 普通订阅门禁继续有效：可证明 Ads/Privacy 命中从普通侧移除，Business Allow 是普通侧唯一例外。本报告不写入任何生产规则。

## 2. 范围变化核对

| 审计范围 | 当前仍未完成 | 已被快照标为 complete |
| --- | ---: | ---: |
| 成人内容 | 0 | 83 |
| 公开 BT / 下载 / 分享 | 8 | 14 |
| VPN / 代理 | 0 | 26 |
| 抗审查研究 / 安全服务 | 1 | 2 |
| 短链 | 3 | 4 |
| 广告 / 跟踪 | 4 | 118 |
| TLD / 地区 / 本地网络容器 | 0 | 5 |
| 语义不明的网络服务 | 1 | 1 |

这张表解释了为什么本轮只列 17 个组，不重复审计已经完成的政策候选。

## 3. 判定口径

- source_tag、固定上游 commit、源文件行号和原始匹配类型是成员关系证据。domain、full、regexp 分开记录；正则不能用宽后缀替代。
- “官方用途证据需要”指在新增普通品牌、扩大政策范围或确认镜像生命周期前是否必须补第一方资料。政策容器成员关系本身不能证明所有镜像、CDN、租户或历史域名仍有效。
- unknown 不代表国外；mainland-marked 也不代表可以替代 China-Native 全国网段。没有发现已知共享命名空间不等于品牌专属。
- 同时命中多个政策范围时保留多个命中。Ads/PCDN/Privacy 的普通侧例外规则不适用于删除成人内容、公开下载或 VPN/代理的独立政策命中。

## 4. 逐组审计

表中“当前覆盖”直接取 registry 的 coverage；“建议处置”是旁路结论，不代表已经写入生产规则。

### 公开 BT / 下载 / 分享

| 组名 | 源文件 / 行号 / 匹配类型 | 当前覆盖 | 归入范围 | 官方用途证据 | 地区 / 共享云边界 | 建议处置 |
| --- | --- | --- | --- | --- | --- | --- |
| IMAGEBAM | [imagebam](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/imagebam)；行 1；domain:1 | none, 0/1；routed=0；blocker_only=0 | 其他政策：Public Download / Share | 需要；主站、镜像和历史域名必须逐项确认后才能发布。 | 地区=unknown；共享云=未发现已知共享命名空间 | 保持普通规则外；不要放入 PrivateTracker（只收录私有 BT 站点和已登记 Tracker）。后续若建立 Public Download 规则，先核现行主站和镜像。 |
| IMAGESHACK | [imageshack](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/imageshack)；行 1-2；domain:2 | none, 0/2；routed=0；blocker_only=0 | 其他政策：Public Download / Share | 需要；主站、镜像和历史域名必须逐项确认后才能发布。 | 地区=unknown；共享云=未发现已知共享命名空间 | 保持普通规则外；不要放入 PrivateTracker（只收录私有 BT 站点和已登记 Tracker）。后续若建立 Public Download 规则，先核现行主站和镜像。 |
| IMAGETWIST | [imagetwist](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/imagetwist)；行 1；domain:1 | none, 0/1；routed=0；blocker_only=0 | 其他政策：Public Download / Share | 需要；主站、镜像和历史域名必须逐项确认后才能发布。 | 地区=unknown；共享云=未发现已知共享命名空间 | 保持普通规则外；不要放入 PrivateTracker（只收录私有 BT 站点和已登记 Tracker）。后续若建立 Public Download 规则，先核现行主站和镜像。 |
| IMGBB | [imgbb](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/imgbb)；行 1-3；domain:3 | none, 0/3；routed=0；blocker_only=0 | 其他政策：Public Download / Share | 需要；主站、镜像和历史域名必须逐项确认后才能发布。 | 地区=unknown；共享云=未发现已知共享命名空间 | 保持普通规则外；不要放入 PrivateTracker（只收录私有 BT 站点和已登记 Tracker）。后续若建立 Public Download 规则，先核现行主站和镜像。 |
| PICSEE | [picsee](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/picsee)；行 1-6；domain:6 | none, 0/6；routed=0；blocker_only=0 | 其他政策：Public Download / Share | 需要；主站、镜像和历史域名必须逐项确认后才能发布。 | 地区=unknown；共享云=未发现已知共享命名空间 | 保持普通规则外；不要放入 PrivateTracker（只收录私有 BT 站点和已登记 Tracker）。后续若建立 Public Download 规则，先核现行主站和镜像。 |
| PIXHOST | [pixhost](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/pixhost)；行 1；domain:1 | none, 0/1；routed=0；blocker_only=0 | 其他政策：Public Download / Share | 需要；主站、镜像和历史域名必须逐项确认后才能发布。 | 地区=unknown；共享云=未发现已知共享命名空间 | 保持普通规则外；不要放入 PrivateTracker（只收录私有 BT 站点和已登记 Tracker）。后续若建立 Public Download 规则，先核现行主站和镜像。 |
| POSTIMAGES | [postimages](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/postimages)；行 1-2；domain:2 | none, 0/2；routed=0；blocker_only=0 | 其他政策：Public Download / Share | 需要；主站、镜像和历史域名必须逐项确认后才能发布。 | 地区=unknown；共享云=未发现已知共享命名空间 | 保持普通规则外；不要放入 PrivateTracker（只收录私有 BT 站点和已登记 Tracker）。后续若建立 Public Download 规则，先核现行主站和镜像。 |
| PSTORAGE | [pstorage](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/pstorage)；行 1；domain:1 | none, 0/1；routed=0；blocker_only=0 | 其他政策：Public Download / Share | 需要；主站、镜像和历史域名必须逐项确认后才能发布。 | 地区=unknown；共享云=未发现已知共享命名空间 | 保持普通规则外；不要放入 PrivateTracker（只收录私有 BT 站点和已登记 Tracker）。后续若建立 Public Download 规则，先核现行主站和镜像。 |

### 抗审查研究 / 安全服务

| 组名 | 源文件 / 行号 / 匹配类型 | 当前覆盖 | 归入范围 | 官方用途证据 | 地区 / 共享云边界 | 建议处置 |
| --- | --- | --- | --- | --- | --- | --- |
| GREATFIRE | [greatfire](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/greatfire)；行 1-12；domain:12 | none, 0/12；routed=0；blocker_only=0 | 其他政策：Anticensorship research / Security | 需要；不能把抗审查分类直接等同于 VPN 或 Privacy。 | 地区=unknown；共享云=未发现已知共享命名空间 | 保留为抗审查资源候选；不自动等同于 VPN，也不并入 Privacy。 |

### 短链

| 组名 | 源文件 / 行号 / 匹配类型 | 当前覆盖 | 归入范围 | 官方用途证据 | 地区 / 共享云边界 | 建议处置 |
| --- | --- | --- | --- | --- | --- | --- |
| ISGD | [isgd](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/isgd)；行 1-2；domain:2 | none, 0/2；routed=0；blocker_only=0 | 其他政策：URL shortener | 需要；短链服务不是 Ads 或 Privacy 证据，不能按名称拦截。 | 地区=unknown；共享云=未发现已知共享命名空间 | 归入 URL shortener 专门政策候选；保持普通规则外，不自动并入 Ads 或 Trackers。 |
| REBRANDLY | [rebrandly](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/rebrandly)；行 1-2；domain:2 | none, 0/2；routed=0；blocker_only=0 | 其他政策：URL shortener | 需要；短链服务不是 Ads 或 Privacy 证据，不能按名称拦截。 | 地区=unknown；共享云=未发现已知共享命名空间 | 归入 URL shortener 专门政策候选；保持普通规则外，不自动并入 Ads 或 Trackers。 |
| REURL | [reurl](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/reurl)；行 1；domain:1 | none, 0/1；routed=0；blocker_only=0 | 其他政策：URL shortener | 需要；短链服务不是 Ads 或 Privacy 证据，不能按名称拦截。 | 地区=unknown；共享云=未发现已知共享命名空间 | 归入 URL shortener 专门政策候选；保持普通规则外，不自动并入 Ads 或 Trackers。 |

### 广告 / 跟踪

| 组名 | 源文件 / 行号 / 匹配类型 | 当前覆盖 | 归入范围 | 官方用途证据 | 地区 / 共享云边界 | 建议处置 |
| --- | --- | --- | --- | --- | --- | --- |
| ADBLOCK | [adblock](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/adblock)；行 1-2；domain:2 | none, 0/2；routed=0；blocker_only=0 | Ads / Trackers / Privacy（仅精确政策记录） | 需要；广告拦截软件站点不能按名称当作广告源。 | 地区=unknown；共享云=未发现已知共享命名空间 | 保持普通规则外；这是广告拦截软件站点，不是广告投放源，不能加入 Ads。 |
| KONTUR | [kontur](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/kontur)；行 1-5; 7-8；domain:5; full:2 | partial, 2/7；routed=0；blocker_only=2 | Ads / Trackers / Privacy（仅精确政策记录） | 仅 @ads 或 @telemetry 记录无需另补品牌证据；未标注的业务记录仍需逐域证据。 | 地区=unknown；共享云=未发现已知共享命名空间 | 拆分处理：@ads 进入 Ads，@telemetry 进入 Trackers 或 Privacy，其余业务域保留原归属；不得把整个品牌组塞进 Ads。 |
| SBER | [sber](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/sber)；行 6-11; 14-34; 37; 40; 43-44; 47-48; 51; 56-57; 60; 63; 66; 69-83; 86-87; 90; 93-94; 97-99; 102-103；domain:94; full:6 | partial, 28/100；routed=22；blocker_only=6 | Ads / Trackers / Privacy（仅精确政策记录） | 仅 @ads 或 @telemetry 记录无需另补品牌证据；未标注的业务记录仍需逐域证据。 | 地区=unknown；共享云=未发现已知共享命名空间 | 拆分处理：@ads 进入 Ads，@telemetry 进入 Trackers 或 Privacy，其余业务域保留原归属；不得把整个品牌组塞进 Ads。 |
| X5 | [x5](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/x5)；行 1-32; 35-37；full:3; domain:32 | partial, 4/35；routed=1；blocker_only=3 | Ads / Trackers / Privacy（仅精确政策记录） | 仅 @ads 或 @telemetry 记录无需另补品牌证据；未标注的业务记录仍需逐域证据。 | 地区=unknown；共享云=未发现已知共享命名空间 | 拆分处理：@ads 进入 Ads，@telemetry 进入 Trackers 或 Privacy，其余业务域保留原归属；不得把整个品牌组塞进 Ads。 |

### 语义不明的网络服务

| 组名 | 源文件 / 行号 / 匹配类型 | 当前覆盖 | 归入范围 | 官方用途证据 | 地区 / 共享云边界 | 建议处置 |
| --- | --- | --- | --- | --- | --- | --- |
| WEBTYPE | [webtype](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/webtype)；行 1；domain:1 | none, 0/1；routed=0；blocker_only=0 | 保持普通规则外，等待证据 | 需要；当前标签和域名不足以确定业务用途。 | 地区=unknown；共享云=未发现已知共享命名空间 | 保持普通规则外；先补官方用途、地区和共享云边界证据。 |

## 5. 当前快照下的关键结论

- 当前未完成的公开下载/分享候选是 IMAGEBAM、IMAGESHACK、IMAGETWIST、IMGBB、PICSEE、PIXHOST、POSTIMAGES、PSTORAGE；核心 BT 站点和其他下载站已经标为 complete，本轮不重复迁移。
- 当前未完成的抗审查研究/安全相关组只有 GREATFIRE；CITIZENLAB 和 HAVEIBEENPWNED 已在快照中完成，不能把它们或 GREATFIRE 直接当成 VPN。
- 当前未完成的短链组是 ISGD、REBRANDLY、REURL；BITLY、SHORTURL、TINYURL 已标为 complete。短链服务不是 Ads/Privacy 证据。
- ADBLOCK 已被上游名称筛选出来，但它是广告拦截软件站点，不是广告投放源。KONTUR、SBER、X5 是业务域与 @ads/@telemetry 混合的组，必须拆分标注记录，不能把整个品牌组塞进 Ads。
- WEBTYPE 不能只凭名字归入 Trackers；必须先补逐域用途证据。

## 6. 本轮未做的动作

- 没有修改 .ruleset/registry/upstream-group-review.json，所以这 17 个组仍然会显示为未完成；本报告是旁路审计结果，不是登记状态迁移。
- 其余 114 个未完成组仍保持原状态；本轮没有用组名相似性替它们完成官方用途、地区或共享云核实。
- 没有新增或修改 Adult、PublicTracker、Download、VPN/Proxy 等规则文件；是否建立这些产物要等政策范围和客户端表达能力单独审核。

## 7. 下一步建议（仍需另行授权）

1. 把本报告中的 17 个当前未完成政策候选作为下一轮逐域证据清单，不直接生成普通订阅。
2. 先补公开分享、GREATFIRE 和 WEBTYPE 的第一方用途与生命周期证据。
3. 对 KONTUR、SBER、X5 的 @ads/@telemetry 记录做逐条输出能力核验，确保 Ads、Trackers、Privacy 的阻断规则完整且普通侧只有 Business Allow 例外。
4. 证据、共享云边界和客户端匹配表达全部闭合后，才迁移 registry 状态并进入重建验证。
