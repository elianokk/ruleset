# `csci.hk` 独立归属核查

审计日期：2026-12-20。

## 结论

- [Fact] 固定上游 `v2fly/domain-list-community` commit `eed93f0164d3309ec4e987dbac484223820e1b14` 的 `data/citic` 第 20 行收录 `csci.hk @!cn`；第 21 行是 `ecitic.com`。
- [Fact] `https://www.csci.hk/` 是 China Securities (International) 的官方站点入口。
- [Fact] `csci.hk` 与已登记的 `citics.com.hk` 属于不同的证券业务入口，不能因为同处 `citic` 上游标签就合并成同一品牌规则。
- [Inference] 规则文件使用 `China Securities Intl`，可以表达“中信建投国际”这条独立国际金融业务，同时避免误称为 CITIC Securities International。

## 发布处置

新增一条 `Banks` 外部批准记录：`DOMAIN-SUFFIX,csci.hk`。保留 `@!cn` 的国际范围，不扩展到 `citic`、`csci` 的其他相似域，也不修改 `CITIC Bank` 或 `CITIC Securities Intl`。该记录会由现有 `tools/classify.py` 进入 canonical、八客户端产物和目录。

## 证据

- 上游源文件：[data/citic](https://github.com/v2fly/domain-list-community/blob/eed93f0164d3309ec4e987dbac484223820e1b14/data/citic#L20)
- 官方站点：[China Securities (International)](https://www.csci.hk/)

## 附带发现：ecitic.com

ecitic.com 是同一上游文件的独立记录，官方资料将 E-CITIC 描述为覆盖银行、证券、保险、基金、信托及其他业务的集团平台。它不应被视为 CITIC Bank 的独占域名。当前先保留现有 CITIC Bank 命中，并把它作为后续 CITIC Holdings 独立细则的候选；在完成新的品牌证据、目录和迁移记录前，不从现有规则删除。

