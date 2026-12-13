# 自动更新、缓存与生命周期

[返回首页](../README.md)

每天北京时间 03:30（UTC+8）定时运行一次。构建输入变化触发完整流程，单独上传 icons 图片时只更新图标索引。

## 一次构建会做什么

刷新平台 IP 来源和全国网段，验证缓存后再生成 [IP 覆盖表](IP-COVERAGE.md)。同步上游固定提交与 [fastoo](https://www.nodeseek.com/space/6028) 清单快照，解析分类、属性和 include，按业务边界整理规则。每次都重新计算全部拦截集合，核对公共解析端点，并确保 `user_rules.yaml` 全部进入 Ads 与 Business Allow，其他拦截集合继续排除这些域名，再输出八种客户端格式、GeoSite、订阅示例和 README。

手动运行只可跳过单元测试和新编译文件的可选往返检查。放行、订阅内容、DNS、二进制摘要和 GeoSite 发布核验始终执行。

### GeoSite 来源与差异复核

`python tools/loyalsoldier.py` 读取官方发布版本，校验文件大小、SHA-256、分组和属性数量。网络暂时不可用时只使用通过复验的缓存。校验失败、版本回退，或关键指标较上个版本下降超过 10% 时停止发布。`python tools/geo.py` 根据同一份缓存生成 GeoSite 和差异报告，`python tools/verify.py` 复核全部客户端范围、属性、兼容分组和差异明细。

首次同步建立分类基线。以后每个版本记录新增、移除和本仓库未映射的分组。国内、广告、国际 AI 和品牌差异只供复核。相同主机的精确匹配不能代表后缀，正则和关键词仅按相同类型和原式比较。

## 持久保存的文件

| 文件或目录 | 用途 |
| :---: | :---: |
| `.ruleset/cache/` | 最近成功的来源快照及下载元数据 |
| `.ruleset/source-lock.json` | 来源提交、摘要和血缘 |
| `.ruleset/brand-coverage.json` | 品牌、关联产品与待核对的上游分类及服务 |
| `.ruleset/catalog-audit.json` | 最终订阅的品牌漏项、相同内容及直连覆盖变化 |
| `.ruleset/compiler-input-hashes.json` | 各规则的编译输入及输出 SHA-256 |
| `.ruleset/rule-updates.json` | 规则内容摘要与上次变化时间，细则表格按北京时间显示 |
| `.ruleset/temporary.jsonl` | 临时生命周期状态、失败日及下次观察时间 |
| `.ruleset/dead.jsonl` | 确定失效记录 |
| `.ruleset/build-manifest.json` | 本次生成的全部规则、分类、动作和条数 |
| `.ruleset/blocking-tags.json` | Ads / Telemetry 属性的原始文件与行号及 Peter Lowe 去重、放行和暂缓记录 |
| `.ruleset/cache/loyalsoldier-geosite/` | 上游原件、来源、版本、SHA-256、分类基线和数量 |
| `.ruleset/loyalsoldier-sync.json` | 当前同步结果或缓存回退原因 |
| `.ruleset/geosite-audit.json` | 分类变化、双向差异统计、各组属性数量与处理结果 |
| `.ruleset/geosite-differences.tsv.gz` | 解压后按分组、方向、类型、域名或模式、处理结果查看明细 |
| `.ruleset/cache/network-lock.json` | Peter Lowe 两份清单的地址、PT-depiler 提交与快照摘要 |
| `.ruleset/*-report.json` | 拦截集合去重及各格式覆盖情况 |

未变化且哈希一致的编译输入复用已有 MRS / SRS。来源拉取失败时保留最近成功快照；来源移除的国内域名进入保留与生命周期流程。缓存随 main 分支提交，后续运行可继续使用。

## 国内直连生命周期

每天只观察到期记录，保存每次结果。连续 10 个自然日失败后进入观察期，第 3、6、9 天再观察；仍持续失败才移入确定失效文件。恢复成功会重置失败过程。

域名失效要求健康的独立 DNS 解析器共同返回 NXDOMAIN。超时、SERVFAIL、仅缺少 A 记录、HTTP 403/404 或 ping 失败都不足以判死。IP 端点只有带明确端口时才做 TCP 观察。

GitHub 托管运行器无法证明大陆网络可直连。存活、业务区域和 GeoIP 是不同字段；归类不能只靠运行器访问成功或 IP 所在国家决定。

## 新平台如何进入

V2Fly 全文件和 category-* 的变化进入候选报告；SukkaW 变更信号及国内覆盖差集补充发现。新服务依分类映射和业务边界生成细则，冲突进入复核记录。发现记录保留来源，同源复制按同一血缘统计。
