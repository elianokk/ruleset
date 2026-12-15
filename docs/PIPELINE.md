# 自动更新、缓存与生命周期

[返回首页](../README.md)

GitHub Actions 的主任务安排在每天北京时间 03:30，实际启动时间以运行记录为准。04:47 再检查一次。如果当天 03:30 之后启动的完整更新已经通过核验并推送到 `main`，就跳过补跑。否则重新执行完整流程。

06:17，独立的只读任务核对 `main` 上的发布记录和 GitHub 的运行结果。分支、工作流、运行编号、重试次数或结果不符时，检查会报错。三次任务都依赖 GitHub 调度，调度延迟时，告警也可能推迟。

只改动 `icons/` 的提交仅更新图标清单和首页数量。仅更新图标、手动跳过测试、上游下载失败后回退到旧快照，都不会写入当天的完整更新记录。

## 一次构建会做什么

[规则质量报告](QUALITY.md) 列出跨分类匹配、待复核域名、网段交叉与上游分组覆盖。

构建工具先更新平台 IP 和全国网段，校验缓存后生成 [IP 覆盖表](IP-COVERAGE.md)。处理上游指定版本和 [fastoo](https://www.nodeseek.com/space/6028) 的清单快照时，工具会展开 `include`，按分类、属性和业务区域整理规则。

每次完整构建都会重算全部拦截集合，并核对公共 DNS 端点。`user_rules.yaml` 中的域名及子域同时进入 Ads 和 Business Allow，其他拦截集合排除这些域名。通过检查后，工具生成八款客户端的规则文件、GeoSite、订阅示例和 README。

手动运行只可跳过单元测试和新编译文件的可选往返检查。放行、订阅内容、DNS、二进制摘要和 GeoSite 发布核验始终执行。

### GeoSite 来源与差异复核

`python tools/loyalsoldier.py` 读取官方发布版本，校验文件大小、SHA-256、分组和属性数量。网络暂时不可用时只使用通过复验的缓存。校验失败、版本回退，或关键指标较上个版本下降超过 10% 时停止发布。`python tools/geo.py` 根据同一份缓存生成 GeoSite 和差异报告，`python tools/verify.py` 复核全部客户端范围、属性、兼容分组和差异明细。

首次同步建立分类基线。以后每个版本记录新增、移除和本仓库未映射的分组。国内、广告、国际 AI 和品牌差异只供复核。相同主机的精确匹配不能代表后缀，正则和关键词仅按相同类型和原式比较。

质量报告分开列出两类缺口。`upstream.groups` 比较未映射分组与全部订阅，`upstream.same_name` 只比较同名订阅。精确匹配几个主机仍可能无法覆盖上游后缀。`apple_brand_only` 列出移出产品细则、仍由 Apple 总订阅覆盖的后缀。每次构建都会检查这些后缀是否误回产品细则。

## 持久保存的文件

| 文件或目录 | 用途 |
| :---: | :---: |
| `.ruleset/cache/` | 最近成功的来源快照及下载元数据 |
| `.ruleset/source-lock.json` | 来源提交、文件摘要与引用关系 |
| `.ruleset/registry/brand-reviews.json` | 记录品牌归属、来源、核对日期、证据及允许匹配的主机 |
| `.ruleset/brand-coverage.json` | `brand_review` 列出新增、变更和移除的记录。已排除或暂缓收录的域名保留在审核表中 |
| `.ruleset/quality-report.json` | 订阅顺序、正常业务样本、网段交叉和上游分组的逐项结果 |
| `.ruleset/publication-changes.json` | 以上次更新完整发布记录的提交为基准，列出订阅增删、域名和 IP 变化及大幅变动的订阅 |
| `.ruleset/quality-held.json` | 分类时暂缓收录的规则、原因和来源 |
| `.ruleset/catalog-audit.json` | 最终订阅的品牌漏项、相同内容及直连覆盖变化 |
| `.ruleset/compiler-input-hashes.json` | 各规则的编译输入及输出 SHA-256 |
| `.ruleset/rule-updates.json` | 规则内容摘要与上次变化时间，细则表格按北京时间显示 |
| `.ruleset/lifecycle-report.json` | 最近一次检查的范围、跳过数、解析结果和待复查数 |
| `.ruleset/temporary.jsonl` | 历史检查记录、失败日和复查时间，含已暂停复查的域名 |
| `.ruleset/dead.jsonl` | 确定失效记录 |
| `.ruleset/build-manifest.json` | 本次生成的全部规则、分类、动作和条数 |
| `.ruleset/last-full-check.json` | 最近一次通过完整核验的任务编号、重试次数和起止时间 |
| `.ruleset/blocking-tags.json` | Ads / Telemetry 属性的原始文件与行号及 Peter Lowe 去重、放行和暂缓记录 |
| `.ruleset/cache/loyalsoldier-geosite/` | 上游原件、来源、版本、SHA-256、分类基线和数量 |
| `.ruleset/loyalsoldier-sync.json` | 当前同步结果或缓存回退原因 |
| `.ruleset/geosite-audit.json` | 分类变化、双向差异统计、各组属性数量与处理结果 |
| `.ruleset/geosite-differences.tsv.gz` | 解压后按分组、方向、类型、域名或模式、处理结果查看明细 |
| `.ruleset/cache/network-lock.json` | Peter Lowe 两份清单的地址、PT-depiler 提交与快照摘要 |
| `.ruleset/*-report.json` | 拦截集合去重及各格式覆盖情况 |

编译输入的哈希值未变时，构建工具复用已有的 MRS 和 SRS。下载失败时保留最近一次成功的快照。缓存随 `main` 分支一起提交。

## 如何判定直连域名失效

**fastoo 当前快照中的域名暂停复查。** 即使其他直连清单也收录了同名域名，构建工具仍保留原检查记录，跳过 DNS 复查、失效剔除和域名归属复核。快照照常同步，区域冲突和拦截规则照常检查。域名移出快照后，工具会把它放入历史保留清单，重新纳入复查。

其他直连域名和登记的 IP 端点每次默认最多检查 5,000 条。优先复查失败记录。正常记录通常在 30 天后复查。若同一天到期的记录过多，工具会把部分复查提前到有空余的日期。

连续失败 10 个自然日后，分别在观察期的第 3、6、9 天复查。三次复查仍失败才移入失效清单。期间只要恢复一次，失败天数就从零开始算。

如果本次新增失败至少 30 条，且占全部检查的三分之一或以上，工具会暂停本次剔除，次日复查。若同时有至少 100 条记录在最后一次复查时失败，首次遇到这批记录时也会暂缓。此后若仍达到 100 条，每次最多处理 99 条已暂缓且再次失败的记录，其余留到次日。

只有多个独立且工作正常的 DNS 解析器都返回 `NXDOMAIN`，才算域名解析失败。超时、`SERVFAIL`、缺少 A 记录、HTTP 403 或 404、`ping` 失败都不足以判定域名失效。仅对明确标注端口的 IP 端点检查 TCP 连接。

只查到 NS 记录时，工具会标记为 `delegated`。这表示域名有 DNS 托管信息，网页能否打开还要看具体服务。例如，多邻国英语考试中国站使用 `englishtest.duolingo.cn`，不能从另一个根域名的 NS 记录推断考试入口是否可用。

GitHub Actions 能访问某个域名，无法说明大陆网络也能直连。构建工具分别记录域名解析状态、业务区域和 IP 所在地。

## 如何收录新平台

候选报告记录 V2Fly 文件和 `category-*` 分类的变化，也参考 SukkaW 的变更和国内清单的覆盖差异。按分类和业务范围生成新服务的细则，遇到冲突时保留来源供复核。转载同一来源的记录只算一份证据。
