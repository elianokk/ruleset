# Round 13 Actions、构建、provenance 与同批次发布审计

审计时点：2026-12-19
实际工作树：C:/Users/靓仔刘刘/.codex/worktrees/ruleset-main/ruleset
审计范围：.github/workflows/build-and-publish.yml、tools/daily_refresh.py、tools/publication_changes.py、tools/quality_report.py、tools/verify.py，以及 build、GeoSite、锁定文件、报告和分支发布链。
写入边界：本次只新增本文件，没有修改生产规则、生成产物、锁定文件或工作流。

文中使用以下判定标签：

- [Fact] 已由当前工作树、GitHub 运行记录或可重复命令直接证明。
- [Inference] 由代码路径和事实推导出的风险或因果关系。
- [Unknown] 当前材料不能证明，不能当作已修复或已发布。

## 结论

[Fact] 线上最近两个调度运行 50405869770 和 50413876124 都在 tools/build.py --fetch-only 失败，失败点是 Microsoft endpoint mapping changed。域名源和中国 IP 源均为 fresh，Microsoft 被降级为 fallback，因此 tools/build.py:444-447 主动拒绝继续构建。

[Fact] 当前本地工作树不是可发布基线：HEAD 是 14cedfb259b9e775145d7df5df29e22e352c0934，origin/main 是 11a46c3fc289b079e0b9fc243e785c1138e87b84，分支 behind 25；工作树有 352 个已跟踪改动和 102 个未跟踪路径。线上运行使用 origin/main 的旧定义，本地未提交的工作流和脚本修复不会影响线上。

[Fact] 当前报告链不是同一批次。sync-report、lifecycle-report 和 last-full-check.json 指向 49758505773/1；build-manifest、Geo/manifest.json、loyalsoldier-sync.json、quality-report.json 和 publication-changes.json 的运行身份为空。publication_changes.py 在没有 GitHub 环境变量时仍返回 passed，这是一个可复现的空身份误通过。

[Fact] 当前 GeoSite.dat 的自身 SHA256 与 Geo/manifest.json 一致，但它与当前 build-manifest 的组清单不一致：期望 1640 组，实际 1633 组，缺少 BLOGSPOT、DIDI-GLOBAL、GOOGLE-REGISTRY、MANGO-TV、OPEN-SOURCE-INSIGHTS、WEIBO-CDN、WHOLE-FOODS-MARKET、WINDOWS-PUSH-NOTIFICATIONS，并残留 HUNANTV。tools/verify.py 当前退出 1，输出 GeoSite group inventory mismatch。

[Inference] 线上自动更新失败的直接根因是 Microsoft 解析器把 endpoint ID 11、12 的 serviceArea 固定成 Skype；当前官方响应使用 MicrosoftTeams。旧 GeoSite 发布风险来自三个组合缺口：Geo manifest 没有绑定 build inventory，verify.py 没有扫描所有客户端目录的允许集合外文件，工作流又使用 git add -A。只要某次流程跳过 verify 或留下未被旧 manifest 清理的文件，旧产物就可能进入提交。

[Unknown] 当前失败运行没有把旧 GeoSite 发布到 main；最新两个运行都在 fetch-only 阶段退出。下面的旧产物结论是结构性发布风险，不是对这两次运行已经发布旧文件的断言。

## 1. 分支和线上 Actions 基线

| 项目 | 现状 | 证据 |
| --- | --- | --- |
| 本地 HEAD | 14cedfb259b9e775145d7df5df29e22e352c0934 | git rev-parse HEAD |
| origin/main | 11a46c3fc289b079e0b9fc243e785c1138e87b84 | git rev-parse origin/main |
| 分支关系 | ahead 0，behind 25 | git rev-list --left-right --count HEAD...origin/main |
| 工作树 | 352 个已跟踪改动，102 个未跟踪路径 | git status --porcelain |
| 审计文件 | 开始审计时不存在，本次只新增此文件 | 目标路径状态 |

线上实际使用的是 origin/main 上的工作流。gh run list 显示：

- 50413876124：schedule，failure，head 11a46c3fc289b079e0b9fc243e785c1138e87b84。
- 50405869770：schedule，failure，head 11a46c3fc289b079e0b9fc243e785c1138e87b84。
- 50187318078：schedule，failure，Loyalsoldier GOOGLE 从 1090 缩到 970。

线上工作流与本地文件的关键差异：

| 项目 | origin/main 上的线上定义 | 当前本地定义 | 影响 |
| --- | --- | --- | --- |
| 调度 | 03:30 和 04:47 两个 schedule | 只保留 03:30 | 本地删除了自动补跑，但 docs/PIPELINE.md 仍声称有 04:47；删除是否符合预期尚未完成发布审查 |
| checkout | checkout main 后直接构建 | 增加 fetch origin/main 和 reset 到 origin/main | 本地能更明确地消除 checkout 时点落后，但尚未在线生效 |
| concurrency | queue: max | cancel-in-progress: false | 两个定义不同，不能把本地行为当作线上行为 |
| 推送 | commit 后直接 git push origin HEAD:main | commit 后检查 HEAD^ 等于 origin/main，再用 force-with-lease 推送 | 本地增加了构建基线门禁，但尚未在线生效 |
| 手动运行 | run_checks=false 时跳过测试和 record 条件仍存在 | 本地同样保留该条件 | 生成步骤和 commit 仍可能执行，而 last-full-check 不会被记录 |

相关位置：.github/workflows/build-and-publish.yml:10-11、44-46、56-67、149-186、192-214；docs/PIPELINE.md:5-7。

## 2. 自动更新失败的根因

### 2.1 Microsoft endpoint 解析器过度绑定展示字段

tools/ip_rules.py:256-260 对 office 和 teams 取固定 endpoint ID，其中 11、12 必须满足 serviceArea == Skype。最新线上日志显示：

- Using verified fallback for office: Microsoft endpoint mapping changed
- BUILD FAILED: Incomplete refresh: domains=fresh, China IP=fresh, platform fallback=['Microsoft']

tools/build.py:444-447 规定只要平台源不是 fresh 就在 --fetch-only 阶段失败。因此这不是网络重试问题，也不是域名源或中国 IP 源失败，而是官方字段变更触发的保护性失败。

修复要求：以 endpoint ID、用途、IP 字段形状和数量为核心校验；对已经审查确认的 Skype 到 MicrosoftTeams 展示名变化更新固定样本；未知 ID、用途变化、地址格式变化和数量异常仍必须失败。修复后的 fetch-only 结果必须是全部必要源 fresh、platform fallback 为空，并且不再出现 Microsoft endpoint mapping changed。

### 2.2 Loyalsoldier 收缩门禁是另一个独立阻塞点

50187318078 的失败信息是 Loyalsoldier GOOGLE shrank unexpectedly: 1090 -> 970。当前未提交工作树已经有 .ruleset/registry/geosite-release-migrations.json，记录 202612152204 到 202612182203 的官方构建切换、源提交和 Google 1090 到 970 的证据；锁文件和 loyalsoldier-sync.json 也指向 202612182203。

这份证据只解决“该收缩是否被审查并记录”的问题，不能替代 Microsoft fetch-only 修复，也不能证明这批文件已经在 Actions 中使用。运行时必须要求目标 tag、锁文件 SHA、migration 记录和当前 run identity 同时成立。

## 3. 同批次 provenance 审计

### 3.1 当前文件的身份链

| 文件 | 当前身份或内容 | 判定 |
| --- | --- | --- |
| .ruleset/build-manifest.json | event=local，github_run_id=null，github_run_attempt=null；built_at_utc=2026-12-19T16:56:37Z；source mode=cached，source SHA256=45dded7f... | 没有发布运行身份 |
| .ruleset/sync-report.json | event=schedule，run_id=49758505773，run_attempt=1 | 属于旧批次 |
| .ruleset/lifecycle-report.json | event=schedule，run_id=49758505773，run_attempt=1 | 属于旧批次 |
| .ruleset/last-full-check.json | status=verified，run_id=49758505773，attempt=1 | 旧批次的 full-check 标记 |
| Geo/manifest.json | run_id=null，run_attempt=null；GeoSite tag=202612182203，SHA256=c2ca0b42... | 内容有锁定关系，批次身份为空 |
| .ruleset/cache/loyalsoldier-geosite/lock.json | tag=202612182203，SHA256=c2ca0b42... | 与 GeoSite 内容一致，但没有 run identity |
| .ruleset/loyalsoldier-sync.json | tag=202612182203，SHA256=c2ca0b42...，run_id=null，run_attempt=null | 内容一致，批次身份为空 |
| .ruleset/quality-report.json | provenance 的 run_id 和 attempt 均为空；source、v2fly、tag、GeoSite SHA 有值 | 只绑定内容，未绑定当前构建运行 |
| .ruleset/publication-changes.json | provenance.status=passed，但 run_id、attempt 和 provenance identity 均为空 | 空身份误通过 |

[Fact] 当前存在一条部分有效的内容链：source SHA 45dded7f... 在 build、quality 和 publication 中一致；Loyalsoldier tag 202612182203 及 GeoSite SHA c2ca0b42... 在 lock、sync、quality 和 Geo manifest 中一致。

[Fact] 这条内容链不能证明同批次。内容 hash 只能说明文件互相引用了同一份内容，不能说明它们在同一个 GitHub run/attempt 中生成，也不能说明 GeoSite 是由当前 build-manifest 的组清单生成。

### 3.2 两个门禁的差异

- tools/daily_refresh.py:80-86、110-129 要求 sync、lifecycle、build、Geo、Loyalsoldier 的 run_id/run_attempt 等于当前运行，并要求 publication-changes 也带当前身份。用 49758505773/1 检查当前文件时，得到 Missing current-run report for build (49758505773/1)。这个门禁正确拒绝了混批 build。
- tools/publication_changes.py:72-104 只在环境变量存在时校验 build 的 run_id；当 build 的身份为 null 且环境变量为空时，后续比较也接受 null==null，函数返回 passed。实测无环境变量返回 status=passed；设置 GITHUB_RUN_ID=49758505773、GITHUB_RUN_ATTEMPT=1 后，返回 Build manifest belongs to a different GitHub run。

修复要求：任何发布路径都必须把缺失、null、非数字的 run_id/run_attempt 视为失败。空身份只能用于本地研究输出，不能进入 publication-changes passed、last-full-check 或 commit 步骤。

### 3.3 quality 和 publication 使用的基线并不相同

tools/quality_report.py:645-654 的 previous_risk_candidates 使用 HEAD:.ruleset/quality-report.json；tools/publication_changes.py:127-139 则从最近一次修改 .ruleset/last-full-check.json 的提交读取旧质量报告和旧 build-manifest。脏工作树、未发布的规则变更或非 full-check 提交存在时，这两个基线可以不同。

修复要求：风险基线和发布差异基线都必须由同一个已验证 full-check 提交提供，或者在报告中写出并校验同一个 baseline commit。不能用 HEAD 作为隐含基线。

## 4. GeoSite 和旧产物发布风险

### 4.1 当前已经复现的旧 GeoSite

tools/geosite.py:213-224 要求 GeoSite 组集合等于当前 build base 加上 aliases 和 imports。当前计算结果：

- 当前 build base：1635 组。
- aliases：3 组。
- imports：2 组。
- 期望总数：1640 组。
- GeoSite.dat 实际总数：1633 组。
- 缺少：BLOGSPOT、DIDI-GLOBAL、GOOGLE-REGISTRY、MANGO-TV、OPEN-SOURCE-INSIGHTS、WEIBO-CDN、WHOLE-FOODS-MARKET、WINDOWS-PUSH-NOTIFICATIONS。
- 多出：HUNANTV。
- GeoSite.dat 的 SHA256 仍与 Geo/manifest.json 一致。

这说明“文件自洽的 checksum”不足以证明“文件由当前 build 生成”。tools/verify.py:280-304 会调用 verify_site；当前运行 PYTHONDONTWRITEBYTECODE=1 python tools/verify.py 的结果是：

VERIFICATION FAILED: GeoSite group inventory mismatch

### 4.2 客户端 orphan 文件扫描不完整

tools/build.py:671-687 只根据上一份 build-manifest 的 client_artifacts 清理旧文件。tools/verify.py:165-187 主要验证当前 manifest 要求的文件，并针对部分 IP MRS 做单项 orphan 检查；它没有把每个客户端目录完整扫描成“允许集合”，因此上一份 manifest 没有记录的遗留文件、人工留下的文件或新命名方式产生的文件可能绕过清理。

工作流的 git add -A 会把这些文件一起加入提交。当前这次 audit 没有把客户端目录判定为已经存在 orphan；这里确认的是代码门禁缺口，不是当前目录已有 orphan 的事实。

### 4.3 workflow_dispatch 的 run_checks=false 可以绕过 full-check 记录

工作流在 .github/workflows/build-and-publish.yml:182-186 只在非 workflow_dispatch 或 run_checks=true 时运行 daily_refresh.py record，但 commit 步骤在 192-214 只检查 daily gate 的 skip 状态。手动运行设置 run_checks=false 时，仍可能执行 build、Geo、verify、publication-changes 和 commit，而不生成新的 last-full-check.json。

这会产生一个已提交但未被 full refresh marker 认可的发布。修复前，run_checks=false 必须禁止进入发布，或必须无条件执行同批次 record 并让 commit 依赖 record 成功。

## 5. 根因分级

### 直接阻塞自动更新

1. tools/ip_rules.py 对 Microsoft endpoint serviceArea 的硬编码与当前官方响应不兼容。
2. tools/build.py 把该 fallback 正确升级成 Incomplete refresh，因此所有最新调度在 fetch-only 阶段停止。

### 会导致旧产物或未验证产物进入发布链的结构缺口

1. publication_changes.py 对空 run identity 返回 passed。
2. Geo/manifest.json 只有 GeoSite 自身 checksum 和上游 tag，没有 build inventory fingerprint 和同批次身份。
3. quality-report provenance 没有 build rule inventory 和客户端 artifact inventory 指纹。
4. verify.py 没有完整 orphan 文件集合扫描。
5. workflow_dispatch run_checks=false 可以不 record 仍 commit。
6. 线上仍使用没有 checkout 基线刷新和 push 前 base 检查的旧 workflow；本地修复尚未部署。
7. quality_report 和 publication_changes 的 baseline 来源不同。

## 6. 可验证的修复顺序和每个门禁的预期结果

以下顺序把“能抓到失败”放在“允许提交”之前。每一步都必须得到预期结果后才能进入下一步。

| 顺序 | 操作或门禁 | 预期结果 |
| --- | --- | --- |
| 1 | 先形成可审查的修复提交，并确认 origin/main 实际包含它；用 gh workflow view 和 git show origin/main:.github/workflows/build-and-publish.yml 检查线上定义 | 线上工作流包含所决定的调度策略、checkout 基线刷新、同批次门禁和 push 前 base 检查；如果保留 04:47 retry，线上与 docs/PIPELINE.md 一致；如果删除，必须有等价补跑机制和文档更新。仅本地 diff 不算部署完成 |
| 2 | 在当前 run 中运行 python tools/build.py --fetch-only | 域名、China IP 和所有必需平台源均为 fresh；platform fallback 为空；没有 Microsoft endpoint mapping changed；没有 Incomplete refresh |
| 3 | 运行 sync 和 lifecycle，并立即检查报告身份 | sync-report.json、lifecycle-report.json、平台源报告都写入同一个当前 GITHUB_RUN_ID/GITHUB_RUN_ATTEMPT；事件和源 SHA 可追溯 |
| 4 | 运行完整 build | build-manifest.json 的 run identity 非空且等于当前 run；source SHA 等于 fetch-only 保存的源快照；build inventory、client artifact inventory 和构建基线 SHA 被记录 |
| 5 | 运行 Loyalsoldier migration gate | lock.json、loyalsoldier-sync.json 和 migration 记录的 tag、SHA、from/to 关系一致；GOOGLE 1090 到 970 只因已记录的官方构建切换而通过；任何未记录收缩仍失败 |
| 6 | 运行 tools/geo.py | Geo/manifest.json 与 GeoSite.dat、lock、Loyalsoldier tag、当前 run 和 build inventory fingerprint 一致；GeoSite 组集合恰好等于当前 build base 加 aliases/imports；八个缺失组和 HUNANTV 残留均消失 |
| 7 | 运行 PYTHONDONTWRITEBYTECODE=1 python tools/verify.py | 退出码 0；所有 manifest 必需的客户端文件存在、非空、语义内容和编译 hash 一致；GeoSite inventory、Geo manifest totals 和 provenance 全部通过 |
| 8 | 加强 publication_changes.py 和 daily_refresh.py 的身份门禁 | run_id、run_attempt 缺失、null、非数字或任意文件不一致都退出非零；无环境变量的本地 publication check 也必须失败；当前 run 的所有报告才允许返回 passed |
| 9 | 统一 quality 和 publication 的 baseline，并增加 inventory 指纹比较 | quality report、publication changes 和 last-full-check 使用同一个 baseline commit；quality provenance 同时匹配 source SHA、v2fly commit、Loyalsoldier tag、GeoSite SHA、build inventory fingerprint 和 client artifact inventory fingerprint |
| 10 | 扫描所有客户端目录的允许文件集合 | 当前 build-manifest 加特殊文件形成的允许集合之外，orphan_count=0；新增、删除和重命名都必须在 manifest 中显式出现；git add -A 不再能把未登记产物悄悄带入发布 |
| 11 | 运行 daily_refresh.py record | last-full-check.json 的 status=verified，run_id、attempt、event、started_at、sources_ready_at 和 verified_at 都属于当前 run；record 失败时 commit 步骤不能继续。workflow_dispatch run_checks=false 不得绕过此门禁 |
| 12 | commit 前后检查分支基线 | commit 前只包含本次生成结果和被允许的持久状态；commit 后 fetch origin/main，满足 HEAD^ == origin/main；不满足就退出，不推送 |
| 13 | 推送并验证远端 | 普通 push 预检通过后再实际 push；随后 git ls-remote origin refs/heads/main 返回的 SHA 等于本地 HEAD；gh run view 看到成功运行，远端新提交中的 last-full-check、publication-changes 和 build-manifest 属于同一 run |

## 7. 本次已运行的验证

- Python AST 解析：通过。
- 工作流 YAML 解析：通过。
- git diff --check：通过，无输出。
- tools/verify.py：失败，GeoSite group inventory mismatch，退出码 1。
- GeoSite 集合复算：期望 1640，实际 1633；缺少 8 组，多出 HUNANTV；文件 SHA 与 Geo manifest 一致。
- publication_changes.verify_current_batch：无环境变量时错误返回 passed；设置 49758505773/1 后拒绝当前 build-manifest。
- daily_refresh.verify_inputs：拒绝当前混批 build，报 Missing current-run report for build (49758505773/1)。
- GitHub 运行日志：50405869770、50413876124 在 fetch-only 阶段因 Microsoft fallback 失败；50187318078 因未获批准的 GOOGLE 收缩失败。

在第 1 步的线上基线、Microsoft fetch-only、同批次身份、GeoSite inventory、verify、record 和远端 SHA 全部达到预期前，不应把当前混批产物作为发布候选。
