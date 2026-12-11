# sing-box 规则订阅

[返回首页](../README.md) · [跨客户端索引](../CATALOG.md) · [格式差异](../docs/COMPATIBILITY.md)

当前生成 828 份规则，其中平台细则 814 份。订阅列均为可复制的 Raw 地址。

## 规则格式

每份规则同时提供 `.srs` 二进制和 `.json` 源文件，两者表达同一组条件。SRS 适合订阅，JSON 方便查看。拦截集合保留关键词和正则。

建议顺序：PCDN → Ads → Telemetry → 国际业务与例外 → China（或拆分直连集合）→ 本机兜底。

## 总类汇总

| 规则 | 域名条数 | 说明 | sing-box |
| --- | ---: | --- | --- |
| AI Intl | 204 | 国际 AI 平台与开发者服务 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/AI%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/AI%20Intl.json) |
| Games Intl | 837 | 国际游戏平台、游戏服务与社区 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Games%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Games%20Intl.json) |
| News-Intl | 390 | 国际新闻、通讯社、新闻直播与新闻音频 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/News-Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/News-Intl.json) |
| Media Intl | 584 | 国际影视、音乐、播客与非新闻直播 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Media%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Media%20Intl.json) |
| Social Intl | 867 | 国际社交、即时通信与社区 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Social%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Social%20Intl.json) |
| Payments Intl | 627 | 国际支付、收单、钱包与汇款 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Payments%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Payments%20Intl.json) |
| Crypto | 176 | 加密资产平台、钱包与相关网络服务 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Crypto.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Crypto.json) |
| Banks | 129 | 中国大陆以外的银行服务 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Banks.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Banks.json) |

## 直连集合

| 规则 | 域名条数 | 说明 | sing-box |
| --- | ---: | --- | --- |
| China | 48,006 | 本土与外国企业大陆业务的直连合集 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/China.json) |
| China-Native | 47,714 | 中国大陆本土业务，包含国内补充清单 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/China-Native.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/China-Native.json) |
| Foreign Direct | 294 | 外国企业在中国大陆运营的业务 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Foreign%20Direct.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Foreign%20Direct.json) |

China 已包含 China-Native 和 Foreign Direct，按需选择合并或拆分订阅。

## 拦截集合

| 规则 | 域名条数 | sing-box |
| --- | ---: | --- |
| pcdn | 170 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/pcdn.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/pcdn.json) |
| Ads | 841 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ads.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ads.json) |
| Telemetry | 45 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Telemetry.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Telemetry.json) |
| 集合 | 当前格式表达条数 | 未表达原式 |
| --- | ---: | ---: |
| pcdn | 269 | 0 |
| Ads | 842 | 0 |
| Telemetry | 45 | 0 |

上表按当前主订阅计数；Mihomo、Stash 的 PCDN、Ads 以完整 YAML 为准，Telemetry 以 MRS 为准。域名条数与高级匹配分开统计。未表达原式保存在[格式差异](../docs/COMPATIBILITY.md)和 `.ruleset/*-report.json`。

## 全部平台细则

条数为精确域名与域名后缀的条目数。总类订阅已包含对应细则；下面完整列出当前产物。

| 细则 | 所属集合 | 域名条数 | 订阅 |
| --- | --- | ---: | --- |
| 115 | China-Native | 14 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/115.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/115.json) |
| 17zuoye | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/17zuoye.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/17zuoye.json) |
| 1inch | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/1inch.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/1inch.json) |
| 360 Nami AI | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/360%20Nami%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/360%20Nami%20AI.json) |
| 36kr | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/36kr.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/36kr.json) |
| 4399 | China-Native | 63 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/4399.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/4399.json) |
| 4chan | Social Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/4chan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/4chan.json) |
| 51job | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/51job.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/51job.json) |
| 58tongcheng | China-Native | 47 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/58tongcheng.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/58tongcheng.json) |
| 800best | China-Native | 29 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/800best.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/800best.json) |
| 8btc | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/8btc.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/8btc.json) |
| aamgame | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/aamgame.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/aamgame.json) |
| Aave | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Aave.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Aave.json) |
| ABC News US | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ABC%20News%20US.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ABC%20News%20US.json) |
| Abema | Media Intl | 21 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Abema.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Abema.json) |
| ABN AMRO | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ABN%20AMRO.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ABN%20AMRO.json) |
| acfun | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/acfun.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/acfun.json) |
| Activision | Games Intl | 21 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Activision.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Activision.json) |
| Adidas China | Foreign Direct | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Adidas%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Adidas%20China.json) |
| Adyen | Payments Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Adyen.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Adyen.json) |
| afdian | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/afdian.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/afdian.json) |
| Affirm | Payments Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Affirm.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Affirm.json) |
| AFP | News Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/AFP.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/AFP.json) |
| Afterpay | Payments Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Afterpay.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Afterpay.json) |
| agora | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/agora.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/agora.json) |
| aiqicha | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/aiqicha.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/aiqicha.json) |
| airchina | China-Native | 12 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/airchina.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/airchina.json) |
| aisiku | China-Native | 14 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/aisiku.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/aisiku.json) |
| aixcoder | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/aixcoder.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/aixcoder.json) |
| akiko | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/akiko.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/akiko.json) |
| Al Jazeera | News Intl | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Al%20Jazeera.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Al%20Jazeera.json) |
| Alchemy | Crypto | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Alchemy.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Alchemy.json) |
| Alibaba | China-Native | 334 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Alibaba.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Alibaba.json) |
| aligames | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/aligames.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/aligames.json) |
| Alipay | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Alipay.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Alipay.json) |
| Alipay Intl | Payments Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Alipay%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Alipay%20Intl.json) |
| Alipay Macau | Payments Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Alipay%20Macau.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Alipay%20Macau.json) |
| Aliyun | China-Native | 63 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Aliyun.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Aliyun.json) |
| aliyun-drive | China-Native | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/aliyun-drive.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/aliyun-drive.json) |
| amap | China-Native | 11 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/amap.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/amap.json) |
| Amazon Luna | Games Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Amazon%20Luna.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Amazon%20Luna.json) |
| Amazon Music | Media Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Amazon%20Music.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Amazon%20Music.json) |
| Amazon Pay | Payments Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Amazon%20Pay.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Amazon%20Pay.json) |
| AMC | Media Intl | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/AMC.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/AMC.json) |
| anker | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/anker.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/anker.json) |
| Ankr | Crypto | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ankr.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ankr.json) |
| Ant Afu | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ant%20Afu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ant%20Afu.json) |
| Anthropic | AI Intl | 19 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Anthropic.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Anthropic.json) |
| ANZ | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ANZ.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ANZ.json) |
| AP News | News Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/AP%20News.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/AP%20News.json) |
| apifox | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/apifox.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/apifox.json) |
| apipost | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/apipost.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/apipost.json) |
| Apple China | Foreign Direct | 60 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Apple%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Apple%20China.json) |
| Apple News | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Apple%20News.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Apple%20News.json) |
| Apple TV Plus | Media Intl | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Apple%20TV%20Plus.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Apple%20TV%20Plus.json) |
| applysquare | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/applysquare.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/applysquare.json) |
| Arbiscan | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Arbiscan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Arbiscan.json) |
| Asahi Shimbun | News Intl | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Asahi%20Shimbun.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Asahi%20Shimbun.json) |
| askdiandian | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/askdiandian.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/askdiandian.json) |
| Audible | Media Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Audible.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Audible.json) |
| Augment Code | AI Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Augment%20Code.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Augment%20Code.json) |
| auxgroup | China-Native | 24 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/auxgroup.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/auxgroup.json) |
| AWS China | Foreign Direct | 26 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/AWS%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/AWS%20China.json) |
| Axios | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Axios.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Axios.json) |
| b3log | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/b3log.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/b3log.json) |
| Baichuan | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Baichuan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Baichuan.json) |
| Baidu | China-Native | 80 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Baidu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Baidu.json) |
| Baidu DuMate | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Baidu%20DuMate.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Baidu%20DuMate.json) |
| Baidu Faxingbao | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Baidu%20Faxingbao.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Baidu%20Faxingbao.json) |
| Baidu Miaoda | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Baidu%20Miaoda.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Baidu%20Miaoda.json) |
| Baidu Wenxin | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Baidu%20Wenxin.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Baidu%20Wenxin.json) |
| baishancloud | China-Native | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/baishancloud.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/baishancloud.json) |
| baltamatica | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/baltamatica.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/baltamatica.json) |
| Bandai Namco | Games Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bandai%20Namco.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bandai%20Namco.json) |
| Bandcamp | Media Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bandcamp.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bandcamp.json) |
| Bank of China | China-Native | 19 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bank%20of%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bank%20of%20China.json) |
| Barclays | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Barclays.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Barclays.json) |
| Barrons | News Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Barrons.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Barrons.json) |
| Base Network | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Base%20Network.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Base%20Network.json) |
| BattlEye | Games Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/BattlEye.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/BattlEye.json) |
| beisen | China-Native | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/beisen.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/beisen.json) |
| bestore | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/bestore.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/bestore.json) |
| bestv | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/bestv.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/bestv.json) |
| Bethesda | Games Intl | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bethesda.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bethesda.json) |
| Bilibili | China-Native | 49 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bilibili.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bilibili.json) |
| Bilibili Intl | Media Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bilibili%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bilibili%20Intl.json) |
| Binance | Crypto | 45 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Binance.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Binance.json) |
| bitauto | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/bitauto.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/bitauto.json) |
| Bitcoin | Crypto | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bitcoin.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bitcoin.json) |
| Bitfinex | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bitfinex.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bitfinex.json) |
| Bitget | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bitget.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bitget.json) |
| Bitstamp | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bitstamp.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bitstamp.json) |
| bjyouth | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/bjyouth.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/bjyouth.json) |
| Black Forest Labs | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Black%20Forest%20Labs.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Black%20Forest%20Labs.json) |
| Blizzard | Games Intl | 25 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Blizzard.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Blizzard.json) |
| Bloomberg | News Intl | 61 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bloomberg.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bloomberg.json) |
| Blue Archive | Games Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Blue%20Archive.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Blue%20Archive.json) |
| bluepoch | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/bluepoch.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/bluepoch.json) |
| bluepoch-games | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/bluepoch-games.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/bluepoch-games.json) |
| Bluesky | Social Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bluesky.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bluesky.json) |
| BNU Macau | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/BNU%20Macau.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/BNU%20Macau.json) |
| BOCHK | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/BOCHK.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/BOCHK.json) |
| Bohemia Interactive | Games Intl | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bohemia%20Interactive.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bohemia%20Interactive.json) |
| Bolt | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bolt.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bolt.json) |
| Boosteroid | Games Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Boosteroid.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Boosteroid.json) |
| bootcdn | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/bootcdn.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/bootcdn.json) |
| Braintree | Payments Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Braintree.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Braintree.json) |
| Bunq | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bunq.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bunq.json) |
| Business Insider | News Intl | 16 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Business%20Insider.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Business%20Insider.json) |
| Bybit | Crypto | 20 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bybit.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Bybit.json) |
| ByteDance | China-Native | 845 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ByteDance.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ByteDance.json) |
| cainiao | China-Native | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cainiao.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cainiao.json) |
| Canon China | Foreign Direct | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Canon%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Canon%20China.json) |
| Capcom | Games Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Capcom.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Capcom.json) |
| Capital One | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Capital%20One.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Capital%20One.json) |
| capitalonline | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/capitalonline.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/capitalonline.json) |
| cas | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cas.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cas.json) |
| Castbox | Media Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Castbox.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Castbox.json) |
| Castro | Media Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Castro.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Castro.json) |
| CatchPlay | Media Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CatchPlay.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CatchPlay.json) |
| CBS News | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CBS%20News.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CBS%20News.json) |
| CCB Seoul | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CCB%20Seoul.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CCB%20Seoul.json) |
| cctv | China-Native | 46 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cctv.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cctv.json) |
| CD Projekt | Games Intl | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CD%20Projekt.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CD%20Projekt.json) |
| Cerebras | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Cerebras.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Cerebras.json) |
| Chainlink | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Chainlink.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Chainlink.json) |
| changyou | China-Native | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/changyou.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/changyou.json) |
| chaoxing | China-Native | 35 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chaoxing.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chaoxing.json) |
| Chatterfly | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Chatterfly.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Chatterfly.json) |
| Checkout.com | Payments Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Checkout.com.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Checkout.com.json) |
| cheetahmobile | China-Native | 11 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cheetahmobile.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cheetahmobile.json) |
| China Construction Bank | China-Native | 14 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/China%20Construction%20Bank.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/China%20Construction%20Bank.json) |
| China Education | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/China%20Education.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/China%20Education.json) |
| China Government | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/China%20Government.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/China%20Government.json) |
| China Merchants Bank | China-Native | 20 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/China%20Merchants%20Bank.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/China%20Merchants%20Bank.json) |
| China Post | China-Native | 20 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/China%20Post.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/China%20Post.json) |
| chinabroadnet | China-Native | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chinabroadnet.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chinabroadnet.json) |
| chinamobile | China-Native | 38 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chinamobile.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chinamobile.json) |
| chinanews | China-Native | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chinanews.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chinanews.json) |
| chinaso | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chinaso.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chinaso.json) |
| chinatelecom | China-Native | 15 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chinatelecom.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chinatelecom.json) |
| chinatower | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chinatower.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chinatower.json) |
| chinaunicom | China-Native | 20 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chinaunicom.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chinaunicom.json) |
| chinaz | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chinaz.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/chinaz.json) |
| CIBC | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CIBC.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CIBC.json) |
| Citi HK | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Citi%20HK.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Citi%20HK.json) |
| Citibank China | Foreign Direct | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Citibank%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Citibank%20China.json) |
| Citibank US | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Citibank%20US.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Citibank%20US.json) |
| CITIC Bank | China-Native | 14 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CITIC%20Bank.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CITIC%20Bank.json) |
| CITIC Bank International | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CITIC%20Bank%20International.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CITIC%20Bank%20International.json) |
| Civitai | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Civitai.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Civitai.json) |
| ciweimao | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ciweimao.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ciweimao.json) |
| ClawHub China | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ClawHub%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ClawHub%20China.json) |
| Cloudflare AI Gateway | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Cloudflare%20AI%20Gateway.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Cloudflare%20AI%20Gateway.json) |
| Cloudflare China | Foreign Direct | 18 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Cloudflare%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Cloudflare%20China.json) |
| Clubhouse | Social Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Clubhouse.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Clubhouse.json) |
| CMB Wing Lung | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CMB%20Wing%20Lung.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CMB%20Wing%20Lung.json) |
| CNA Taiwan | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CNA%20Taiwan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CNA%20Taiwan.json) |
| cnb | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cnb.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cnb.json) |
| CNBC | News Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CNBC.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CNBC.json) |
| cnblogs | China-Native | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cnblogs.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cnblogs.json) |
| cnki | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cnki.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cnki.json) |
| CNN | News Intl | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CNN.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CNN.json) |
| CodeRabbit | AI Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CodeRabbit.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CodeRabbit.json) |
| coding | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/coding.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/coding.json) |
| Cohere | AI Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Cohere.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Cohere.json) |
| CoinGecko | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CoinGecko.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CoinGecko.json) |
| CoinMarketCap | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CoinMarketCap.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CoinMarketCap.json) |
| colorfulclouds | China-Native | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/colorfulclouds.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/colorfulclouds.json) |
| Commonwealth Bank | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Commonwealth%20Bank.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Commonwealth%20Bank.json) |
| Compound | Crypto | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Compound.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Compound.json) |
| coolapk | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/coolapk.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/coolapk.json) |
| cowlevel | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cowlevel.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cowlevel.json) |
| cowtransfer | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cowtransfer.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/cowtransfer.json) |
| Coze Intl | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Coze%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Coze%20Intl.json) |
| Crypto.com | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Crypto.com.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Crypto.com.json) |
| csdn | China-Native | 16 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/csdn.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/csdn.json) |
| Ctrip | China-Native | 29 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ctrip.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ctrip.json) |
| ctyun | China-Native | 67 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ctyun.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ctyun.json) |
| Currenxie | Payments Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Currenxie.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Currenxie.json) |
| CurseForge | Games Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CurseForge.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/CurseForge.json) |
| Cursor | AI Intl | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Cursor.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Cursor.json) |
| Curve Finance | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Curve%20Finance.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Curve%20Finance.json) |
| Cygames | Games Intl | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Cygames.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Cygames.json) |
| Dailymotion | Media Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Dailymotion.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Dailymotion.json) |
| dangdang | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dangdang.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dangdang.json) |
| DAZN | Media Intl | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/DAZN.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/DAZN.json) |
| DBS HK | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/DBS%20HK.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/DBS%20HK.json) |
| DBS SG | Banks | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/DBS%20SG.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/DBS%20SG.json) |
| ddmaicai | China-Native | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ddmaicai.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ddmaicai.json) |
| dedao | China-Native | 10 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dedao.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dedao.json) |
| deepin | China-Native | 13 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/deepin.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/deepin.json) |
| DeepSeek | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/DeepSeek.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/DeepSeek.json) |
| DeepWiki | AI Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/DeepWiki.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/DeepWiki.json) |
| Deezer | Media Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Deezer.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Deezer.json) |
| DeFiLlama | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/DeFiLlama.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/DeFiLlama.json) |
| Dell China | Foreign Direct | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Dell%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Dell%20China.json) |
| deppon | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/deppon.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/deppon.json) |
| Der Spiegel | News Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Der%20Spiegel.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Der%20Spiegel.json) |
| Deribit | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Deribit.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Deribit.json) |
| Deutsche Welle | News Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Deutsche%20Welle.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Deutsche%20Welle.json) |
| Devin | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Devin.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Devin.json) |
| dewu | China-Native | 44 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dewu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dewu.json) |
| DiDi | China-Native | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/DiDi.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/DiDi.json) |
| Dify Intl | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Dify%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Dify%20Intl.json) |
| Diners Club | Payments Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Diners%20Club.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Diners%20Club.json) |
| dingdatech | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dingdatech.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dingdatech.json) |
| dingtalk | China-Native | 11 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dingtalk.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dingtalk.json) |
| Discord | Social Intl | 28 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Discord.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Discord.json) |
| Discover Payments | Payments Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Discover%20Payments.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Discover%20Payments.json) |
| Discovery Plus | Media Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Discovery%20Plus.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Discovery%20Plus.json) |
| discuz | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/discuz.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/discuz.json) |
| Disney China | Foreign Direct | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Disney%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Disney%20China.json) |
| Disney Plus | Media Intl | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Disney%20Plus.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Disney%20Plus.json) |
| dji | China-Native | 10 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dji.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dji.json) |
| dnspod | China-Native | 14 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dnspod.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dnspod.json) |
| Dola | AI Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Dola.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Dola.json) |
| dongchedi | China-Native | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dongchedi.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dongchedi.json) |
| dongjiao | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dongjiao.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dongjiao.json) |
| Douban | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Douban.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Douban.json) |
| Doubao | China-Native | 33 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Doubao.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Doubao.json) |
| Douyin | China-Native | 71 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Douyin.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Douyin.json) |
| douyu | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/douyu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/douyu.json) |
| DUI AI | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/DUI%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/DUI%20AI.json) |
| duitang | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/duitang.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/duitang.json) |
| Dune Analytics | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Dune%20Analytics.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Dune%20Analytics.json) |
| duowan | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/duowan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/duowan.json) |
| dwion | China-Native | 14 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dwion.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dwion.json) |
| dYdX | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dYdX.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/dYdX.json) |
| EA | Games Intl | 163 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/EA.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/EA.json) |
| eastmoney | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/eastmoney.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/eastmoney.json) |
| Easy Anti-Cheat | Games Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Easy%20Anti-Cheat.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Easy%20Anti-Cheat.json) |
| Eleme | China-Native | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Eleme.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Eleme.json) |
| ElevenLabs | AI Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ElevenLabs.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ElevenLabs.json) |
| Embark | Games Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Embark.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Embark.json) |
| ENS | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ENS.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ENS.json) |
| Epic Games | Games Intl | 30 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Epic%20Games.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Epic%20Games.json) |
| EQ Bank | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/EQ%20Bank.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/EQ%20Bank.json) |
| Escape from Tarkov | Games Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Escape%20from%20Tarkov.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Escape%20from%20Tarkov.json) |
| espressif | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/espressif.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/espressif.json) |
| Ethereum | Crypto | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ethereum.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ethereum.json) |
| Eurogamer | Games Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Eurogamer.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Eurogamer.json) |
| Euronews | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Euronews.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Euronews.json) |
| everbright | China-Native | 15 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/everbright.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/everbright.json) |
| Facebook | Social Intl | 394 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Facebook.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Facebook.json) |
| Facebook Messenger | Social Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Facebook%20Messenger.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Facebook%20Messenger.json) |
| FACEIT | Games Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/FACEIT.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/FACEIT.json) |
| FastSpring | Payments Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/FastSpring.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/FastSpring.json) |
| Favonis | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Favonis.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Favonis.json) |
| fcbox | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/fcbox.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/fcbox.json) |
| Feishu | China-Native | 84 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Feishu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Feishu.json) |
| fengxing | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/fengxing.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/fengxing.json) |
| Financial Times | News Intl | 22 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Financial%20Times.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Financial%20Times.json) |
| Fireworks AI | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Fireworks%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Fireworks%20AI.json) |
| Flipboard | News Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Flipboard.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Flipboard.json) |
| flowus | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/flowus.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/flowus.json) |
| focuschina | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/focuschina.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/focuschina.json) |
| Forbes | News Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Forbes.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Forbes.json) |
| Fox News | News Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Fox%20News.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Fox%20News.json) |
| fqnovel | China-Native | 32 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/fqnovel.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/fqnovel.json) |
| Fusion Bank | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Fusion%20Bank.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Fusion%20Bank.json) |
| Gaijin | Games Intl | 13 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Gaijin.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Gaijin.json) |
| gamersky | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/gamersky.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/gamersky.json) |
| Gamesplanet | Games Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Gamesplanet.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Gamesplanet.json) |
| ganji | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ganji.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ganji.json) |
| Garena | Games Intl | 16 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Garena.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Garena.json) |
| Gate IO | Crypto | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Gate%20IO.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Gate%20IO.json) |
| geetest | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/geetest.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/geetest.json) |
| GeForce NOW | Games Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/GeForce%20NOW.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/GeForce%20NOW.json) |
| Gemini | AI Intl | 50 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Gemini.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Gemini.json) |
| Gemini Exchange | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Gemini%20Exchange.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Gemini%20Exchange.json) |
| getui | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/getui.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/getui.json) |
| gitee | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/gitee.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/gitee.json) |
| GitHub Copilot | AI Intl | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/GitHub%20Copilot.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/GitHub%20Copilot.json) |
| gitv | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/gitv.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/gitv.json) |
| GMX | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/GMX.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/GMX.json) |
| GOG | Games Intl | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/GOG.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/GOG.json) |
| Google News | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Google%20News.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Google%20News.json) |
| goproxy | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/goproxy.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/goproxy.json) |
| gracg | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/gracg.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/gracg.json) |
| gree | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/gree.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/gree.json) |
| Groq | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Groq.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Groq.json) |
| Ground News | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ground%20News.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ground%20News.json) |
| growingio | China-Native | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/growingio.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/growingio.json) |
| GRYPHLINE | Games Intl | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/GRYPHLINE.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/GRYPHLINE.json) |
| guokr | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/guokr.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/guokr.json) |
| GXS Bank | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/GXS%20Bank.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/GXS%20Bank.json) |
| Hacker News | Social Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Hacker%20News.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Hacker%20News.json) |
| haier | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/haier.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/haier.json) |
| hainanairlines | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hainanairlines.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hainanairlines.json) |
| Hami Video | Media Intl | 19 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Hami%20Video.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Hami%20Video.json) |
| Hang Seng | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Hang%20Seng.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Hang%20Seng.json) |
| hanyi | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hanyi.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hanyi.json) |
| Happy Horse | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Happy%20Horse.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Happy%20Horse.json) |
| HashKey Exchange | Crypto | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/HashKey%20Exchange.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/HashKey%20Exchange.json) |
| Helius | Crypto | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Helius.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Helius.json) |
| herogame | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/herogame.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/herogame.json) |
| hikvision | China-Native | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hikvision.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hikvision.json) |
| hisense | China-Native | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hisense.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hisense.json) |
| Hong Kong Free Press | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Hong%20Kong%20Free%20Press.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Hong%20Kong%20Free%20Press.json) |
| honor | China-Native | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/honor.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/honor.json) |
| HoYoverse | Games Intl | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/HoYoverse.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/HoYoverse.json) |
| HP China | Foreign Direct | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/HP%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/HP%20China.json) |
| HSBC China | Foreign Direct | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/HSBC%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/HSBC%20China.json) |
| HSBC HK | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/HSBC%20HK.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/HSBC%20HK.json) |
| HSBC UK | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/HSBC%20UK.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/HSBC%20UK.json) |
| HTX | Crypto | 10 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/HTX.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/HTX.json) |
| Huawei | China-Native | 298 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Huawei.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Huawei.json) |
| Huawei Cloud | China-Native | 246 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Huawei%20Cloud.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Huawei%20Cloud.json) |
| HuffPost | News Intl | 18 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/HuffPost.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/HuffPost.json) |
| hugecore | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hugecore.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hugecore.json) |
| Hugging Face | AI Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Hugging%20Face.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Hugging%20Face.json) |
| hujiang | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hujiang.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hujiang.json) |
| Hulu | Media Intl | 48 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Hulu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Hulu.json) |
| Humble Bundle | Games Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Humble%20Bundle.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Humble%20Bundle.json) |
| hunantv | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hunantv.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hunantv.json) |
| hupu | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hupu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hupu.json) |
| hupun | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hupun.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/hupun.json) |
| huya | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/huya.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/huya.json) |
| Hypergryph | China-Native | 12 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Hypergryph.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Hypergryph.json) |
| Hyperliquid | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Hyperliquid.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Hyperliquid.json) |
| ICBC | China-Native | 13 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ICBC.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ICBC.json) |
| ICBC Intl | Banks | 45 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ICBC%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ICBC%20Intl.json) |
| Ideogram | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ideogram.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ideogram.json) |
| ifanr | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ifanr.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ifanr.json) |
| iFAST Global Bank | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/iFAST%20Global%20Bank.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/iFAST%20Global%20Bank.json) |
| iflytek | China-Native | 11 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/iflytek.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/iflytek.json) |
| iFlytek Spark | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/iFlytek%20Spark.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/iFlytek%20Spark.json) |
| IGN | Games Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/IGN.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/IGN.json) |
| ihuman | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ihuman.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ihuman.json) |
| IKEA China | Foreign Direct | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/IKEA%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/IKEA%20China.json) |
| Inflection Pi | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Inflection%20Pi.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Inflection%20Pi.json) |
| Infura | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Infura.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Infura.json) |
| Initium Media | News Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Initium%20Media.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Initium%20Media.json) |
| Instagram | Social Intl | 72 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Instagram.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Instagram.json) |
| Intel China | Foreign Direct | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Intel%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Intel%20China.json) |
| intsig | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/intsig.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/intsig.json) |
| ipip | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ipip.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ipip.json) |
| iQIYI | China-Native | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/iQIYI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/iQIYI.json) |
| iQIYI Intl | Media Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/iQIYI%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/iQIYI%20Intl.json) |
| ishumei | China-Native | 10 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ishumei.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ishumei.json) |
| Itch IO | Games Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Itch%20IO.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Itch%20IO.json) |
| Japan Times | News Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Japan%20Times.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Japan%20Times.json) |
| Jasper | AI Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Jasper.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Jasper.json) |
| JD | China-Native | 243 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/JD.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/JD.json) |
| JetBrains AI | AI Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/JetBrains%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/JetBrains%20AI.json) |
| jianshu | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jianshu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jianshu.json) |
| jibencaozuo | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jibencaozuo.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jibencaozuo.json) |
| jiemian | China-Native | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jiemian.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jiemian.json) |
| jiguang | China-Native | 18 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jiguang.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jiguang.json) |
| jinshuju | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jinshuju.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jinshuju.json) |
| jlc | China-Native | 43 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jlc.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jlc.json) |
| JOOX | Media Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/JOOX.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/JOOX.json) |
| JPMorgan Chase | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/JPMorgan%20Chase.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/JPMorgan%20Chase.json) |
| jtexpress | China-Native | 22 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jtexpress.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jtexpress.json) |
| juejin | China-Native | 12 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/juejin.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/juejin.json) |
| Jupiter Crypto | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Jupiter%20Crypto.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Jupiter%20Crypto.json) |
| jushuitan | China-Native | 24 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jushuitan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jushuitan.json) |
| jutongbao | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jutongbao.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/jutongbao.json) |
| KakaoTalk | Social Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/KakaoTalk.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/KakaoTalk.json) |
| Kakaxing AI | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kakaxing%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kakaxing%20AI.json) |
| KB Bank Korea | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/KB%20Bank%20Korea.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/KB%20Bank%20Korea.json) |
| kechuang | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/kechuang.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/kechuang.json) |
| keep | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/keep.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/keep.json) |
| Keplr | Crypto | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Keplr.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Keplr.json) |
| Keybase | Social Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Keybase.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Keybase.json) |
| Keystone | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Keystone.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Keystone.json) |
| Kick | Media Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kick.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kick.json) |
| Kimi | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kimi.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kimi.json) |
| Kimi Intl | AI Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kimi%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kimi%20Intl.json) |
| King Games | Games Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/King%20Games.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/King%20Games.json) |
| kingsoft | China-Native | 45 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/kingsoft.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/kingsoft.json) |
| KKBOX | Media Intl | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/KKBOX.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/KKBOX.json) |
| KKTV | Media Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/KKTV.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/KKTV.json) |
| Klarna | Payments Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Klarna.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Klarna.json) |
| Kling AI | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kling%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kling%20AI.json) |
| Konami | Games Intl | 19 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Konami.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Konami.json) |
| koolearn | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/koolearn.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/koolearn.json) |
| Kotaku | Games Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kotaku.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kotaku.json) |
| Kraken | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kraken.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kraken.json) |
| ku6 | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ku6.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ku6.json) |
| kuaidi100 | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/kuaidi100.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/kuaidi100.json) |
| kuaikan | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/kuaikan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/kuaikan.json) |
| Kuaishou | China-Native | 31 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kuaishou.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kuaishou.json) |
| kuaiyikeji | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/kuaiyikeji.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/kuaiyikeji.json) |
| KuCoin | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/KuCoin.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/KuCoin.json) |
| kugou | China-Native | 16 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/kugou.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/kugou.json) |
| Kuro Games | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kuro%20Games.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kuro%20Games.json) |
| Kuro Games Intl | Games Intl | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kuro%20Games%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kuro%20Games%20Intl.json) |
| kuwo | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/kuwo.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/kuwo.json) |
| Kyodo News | News Intl | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kyodo%20News.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Kyodo%20News.json) |
| lagou | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/lagou.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/lagou.json) |
| landian | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/landian.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/landian.json) |
| LangChain LangSmith | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/LangChain%20LangSmith.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/LangChain%20LangSmith.json) |
| lanzou | China-Native | 28 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/lanzou.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/lanzou.json) |
| Lark Intl | Social Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Lark%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Lark%20Intl.json) |
| le | China-Native | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/le.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/le.json) |
| Le Monde | News Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Le%20Monde.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Le%20Monde.json) |
| Ledger | Crypto | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ledger.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ledger.json) |
| Lemon Squeezy | Payments Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Lemon%20Squeezy.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Lemon%20Squeezy.json) |
| lenovo | China-Native | 61 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/lenovo.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/lenovo.json) |
| lianjia | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/lianjia.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/lianjia.json) |
| Liberty Times | News Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Liberty%20Times.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Liberty%20Times.json) |
| LibLib AI | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/LibLib%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/LibLib%20AI.json) |
| Lido | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Lido.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Lido.json) |
| liepin | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/liepin.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/liepin.json) |
| linakesi | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/linakesi.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/linakesi.json) |
| LINE | Social Intl | 20 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/LINE.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/LINE.json) |
| LinkA2A | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/LinkA2A.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/LinkA2A.json) |
| LinkedIn | Social Intl | 10 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/LinkedIn.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/LinkedIn.json) |
| LiTV | Media Intl | 11 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/LiTV.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/LiTV.json) |
| LivePerson | AI Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/LivePerson.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/LivePerson.json) |
| Livi Bank | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Livi%20Bank.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Livi%20Bank.json) |
| lizhi | China-Native | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/lizhi.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/lizhi.json) |
| lkcoffee | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/lkcoffee.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/lkcoffee.json) |
| Lowiro | Games Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Lowiro.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Lowiro.json) |
| Luma Labs | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Luma%20Labs.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Luma%20Labs.json) |
| mafengwo | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/mafengwo.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/mafengwo.json) |
| Mainichi Shimbun | News Intl | 10 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mainichi%20Shimbun.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mainichi%20Shimbun.json) |
| manhuaren | China-Native | 10 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/manhuaren.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/manhuaren.json) |
| Manus | AI Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Manus.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Manus.json) |
| maocloud | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/maocloud.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/maocloud.json) |
| MarketWatch | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MarketWatch.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MarketWatch.json) |
| MarsCode Intl | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MarsCode%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MarsCode%20Intl.json) |
| Mastercard | Payments Intl | 178 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mastercard.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mastercard.json) |
| Mastercard China | Foreign Direct | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mastercard%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mastercard%20China.json) |
| Mastodon | Social Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mastodon.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mastodon.json) |
| Matrix Element | Social Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Matrix%20Element.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Matrix%20Element.json) |
| Max HBO | Media Intl | 65 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Max%20HBO.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Max%20HBO.json) |
| mcdonalds | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/mcdonalds.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/mcdonalds.json) |
| McDonalds China | Foreign Direct | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/McDonalds%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/McDonalds%20China.json) |
| MCP World | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MCP%20World.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MCP%20World.json) |
| Medium | Social Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Medium.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Medium.json) |
| meipian | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/meipian.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/meipian.json) |
| meitu | China-Native | 12 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/meitu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/meitu.json) |
| Meituan | China-Native | 19 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Meituan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Meituan.json) |
| meizu | China-Native | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/meizu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/meizu.json) |
| Mempool Space | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mempool%20Space.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mempool%20Space.json) |
| Meta AI | AI Intl | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Meta%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Meta%20AI.json) |
| MetaLaw | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MetaLaw.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MetaLaw.json) |
| MetaMask | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MetaMask.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MetaMask.json) |
| Metaso | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Metaso.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Metaso.json) |
| MEXC | Crypto | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MEXC.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MEXC.json) |
| miaomiaozhe | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/miaomiaozhe.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/miaomiaozhe.json) |
| Miaoyan AI | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Miaoyan%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Miaoyan%20AI.json) |
| Microsoft China | Foreign Direct | 101 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Microsoft%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Microsoft%20China.json) |
| Microsoft Copilot | AI Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Microsoft%20Copilot.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Microsoft%20Copilot.json) |
| midea | China-Native | 13 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/midea.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/midea.json) |
| Midjourney | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Midjourney.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Midjourney.json) |
| miHoYo | China-Native | 15 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/miHoYo.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/miHoYo.json) |
| MiniMax | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MiniMax.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MiniMax.json) |
| MiniMax Intl | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MiniMax%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MiniMax%20Intl.json) |
| Misskey | Social Intl | 34 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Misskey.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Misskey.json) |
| Mistral AI | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mistral%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mistral%20AI.json) |
| Mixi | Social Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mixi.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mixi.json) |
| Mizuho Japan | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mizuho%20Japan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mizuho%20Japan.json) |
| Modrinth | Games Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Modrinth.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Modrinth.json) |
| mogujie | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/mogujie.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/mogujie.json) |
| moji | China-Native | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/moji.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/moji.json) |
| Monzo | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Monzo.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Monzo.json) |
| moonvy | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/moonvy.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/moonvy.json) |
| Mox Bank | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mox%20Bank.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Mox%20Bank.json) |
| MUBI | Media Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MUBI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MUBI.json) |
| MUFG Japan | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MUFG%20Japan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/MUFG%20Japan.json) |
| myTV SUPER | Media Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/myTV%20SUPER.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/myTV%20SUPER.json) |
| N26 | Banks | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/N26.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/N26.json) |
| NAB | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/NAB.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/NAB.json) |
| Nansen | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Nansen.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Nansen.json) |
| narwal | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/narwal.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/narwal.json) |
| NatWest | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/NatWest.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/NatWest.json) |
| NBC News | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/NBC%20News.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/NBC%20News.json) |
| NetEase | China-Native | 41 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/NetEase.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/NetEase.json) |
| NetEase Games Intl | Games Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/NetEase%20Games%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/NetEase%20Games%20Intl.json) |
| Neteller | Payments Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Neteller.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Neteller.json) |
| Netflix | Media Intl | 24 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Netflix.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Netflix.json) |
| New York Times | News Intl | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/New%20York%20Times.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/New%20York%20Times.json) |
| Nexon | Games Intl | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Nexon.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Nexon.json) |
| Nexus Mods | Games Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Nexus%20Mods.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Nexus%20Mods.json) |
| nga | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/nga.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/nga.json) |
| Niconico | Media Intl | 10 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Niconico.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Niconico.json) |
| Nike China | Foreign Direct | 20 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Nike%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Nike%20China.json) |
| NIKKE | Games Intl | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/NIKKE.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/NIKKE.json) |
| Nikkei Asia | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Nikkei%20Asia.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Nikkei%20Asia.json) |
| Nintendo | Games Intl | 112 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Nintendo.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Nintendo.json) |
| nowcoder | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/nowcoder.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/nowcoder.json) |
| NPR | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/NPR.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/NPR.json) |
| OCBC | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OCBC.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OCBC.json) |
| OFX | Payments Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OFX.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OFX.json) |
| okjike | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/okjike.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/okjike.json) |
| OKX | Crypto | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OKX.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OKX.json) |
| Ollama | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ollama.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ollama.json) |
| OneKey | Crypto | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OneKey.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OneKey.json) |
| oneplus | China-Native | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/oneplus.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/oneplus.json) |
| OP GG | Games Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OP%20GG.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OP%20GG.json) |
| OpenAI | AI Intl | 22 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OpenAI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OpenAI.json) |
| OpenCode | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OpenCode.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OpenCode.json) |
| OpenRouter | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OpenRouter.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OpenRouter.json) |
| OPPO | China-Native | 44 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OPPO.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/OPPO.json) |
| oschina | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/oschina.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/oschina.json) |
| osu | Games Intl | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/osu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/osu.json) |
| Overcast | Media Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Overcast.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Overcast.json) |
| Paddle | Payments Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Paddle.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Paddle.json) |
| PancakeSwap | Crypto | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/PancakeSwap.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/PancakeSwap.json) |
| Pandanet | Games Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pandanet.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pandanet.json) |
| Pandora | Media Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pandora.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pandora.json) |
| Paramount Plus | Media Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Paramount%20Plus.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Paramount%20Plus.json) |
| Patreon | Social Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Patreon.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Patreon.json) |
| Payoneer | Payments Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Payoneer.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Payoneer.json) |
| PayPal | Payments Intl | 232 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/PayPal.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/PayPal.json) |
| PayPal China | Foreign Direct | 12 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/PayPal%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/PayPal%20China.json) |
| PC Gamer | Games Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/PC%20Gamer.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/PC%20Gamer.json) |
| Peacock | Media Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Peacock.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Peacock.json) |
| Perplexity | AI Intl | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Perplexity.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Perplexity.json) |
| petrochina | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/petrochina.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/petrochina.json) |
| pgyer | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/pgyer.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/pgyer.json) |
| Phantom | Crypto | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Phantom.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Phantom.json) |
| phoenix | China-Native | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/phoenix.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/phoenix.json) |
| Pika | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pika.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pika.json) |
| Pinduoduo | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pinduoduo.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pinduoduo.json) |
| Pinecone | AI Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pinecone.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pinecone.json) |
| pingan | China-Native | 18 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/pingan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/pingan.json) |
| pingcap | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/pingcap.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/pingcap.json) |
| Pinkcore | Games Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pinkcore.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pinkcore.json) |
| Pinterest | Social Intl | 52 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pinterest.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pinterest.json) |
| PlayStation | Games Intl | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/PlayStation.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/PlayStation.json) |
| Pluto TV | Media Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pluto%20TV.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pluto%20TV.json) |
| Pocket Casts | Media Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pocket%20Casts.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Pocket%20Casts.json) |
| Poe | AI Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Poe.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Poe.json) |
| Politico | News Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Politico.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Politico.json) |
| Polygon Games | Games Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Polygon%20Games.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Polygon%20Games.json) |
| Polymarket | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Polymarket.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Polymarket.json) |
| polyv | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/polyv.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/polyv.json) |
| pptv | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/pptv.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/pptv.json) |
| Prime Video | Media Intl | 22 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Prime%20Video.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Prime%20Video.json) |
| Princess Connect Japan | Games Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Princess%20Connect%20Japan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Princess%20Connect%20Japan.json) |
| Project Moon | Games Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Project%20Moon.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Project%20Moon.json) |
| Project Sekai | Games Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Project%20Sekai.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Project%20Sekai.json) |
| PUBG | Games Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/PUBG.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/PUBG.json) |
| qcc | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/qcc.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/qcc.json) |
| qianxin | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/qianxin.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/qianxin.json) |
| qihoo360 | China-Native | 106 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/qihoo360.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/qihoo360.json) |
| qimao | China-Native | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/qimao.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/qimao.json) |
| qingcloud | China-Native | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/qingcloud.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/qingcloud.json) |
| QingtingFM | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/QingtingFM.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/QingtingFM.json) |
| qiniu | China-Native | 10 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/qiniu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/qiniu.json) |
| qixin | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/qixin.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/qixin.json) |
| Qobuz | Media Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Qobuz.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Qobuz.json) |
| Qoder | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Qoder.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Qoder.json) |
| QQ | China-Native | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/QQ.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/QQ.json) |
| Quark CueMe | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Quark%20CueMe.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Quark%20CueMe.json) |
| QuickNode | Crypto | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/QuickNode.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/QuickNode.json) |
| Quora | Social Intl | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Quora.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Quora.json) |
| qweather | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/qweather.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/qweather.json) |
| Qwen | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Qwen.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Qwen.json) |
| Qwen Intl | AI Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Qwen%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Qwen%20Intl.json) |
| Rabby | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Rabby.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Rabby.json) |
| Radiko | Media Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Radiko.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Radiko.json) |
| Radio Free Asia | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Radio%20Free%20Asia.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Radio%20Free%20Asia.json) |
| Rainbow | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Rainbow.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Rainbow.json) |
| Rakuten Bank Japan | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Rakuten%20Bank%20Japan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Rakuten%20Bank%20Japan.json) |
| Raydium | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Raydium.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Raydium.json) |
| RBC Canada | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/RBC%20Canada.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/RBC%20Canada.json) |
| Reddit | Social Intl | 12 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Reddit.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Reddit.json) |
| Rednote Intl | Social Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Rednote%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Rednote%20Intl.json) |
| RedotPay | Payments Intl | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/RedotPay.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/RedotPay.json) |
| Remitly | Payments Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Remitly.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Remitly.json) |
| renren | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/renren.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/renren.json) |
| Replicate | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Replicate.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Replicate.json) |
| Replit | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Replit.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Replit.json) |
| Reuters | News Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Reuters.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Reuters.json) |
| RFE RL | News Intl | 30 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/RFE%20RL.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/RFE%20RL.json) |
| RFI | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/RFI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/RFI.json) |
| Riot China | Foreign Direct | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Riot%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Riot%20China.json) |
| Riot Games | Games Intl | 52 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Riot%20Games.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Riot%20Games.json) |
| Roblox | Games Intl | 51 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Roblox.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Roblox.json) |
| Rockstar Games | Games Intl | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Rockstar%20Games.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Rockstar%20Games.json) |
| Roku | Media Intl | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Roku.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Roku.json) |
| ruanmei | China-Native | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ruanmei.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ruanmei.json) |
| rubychina | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/rubychina.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/rubychina.json) |
| Runway | AI Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Runway.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Runway.json) |
| RWKV | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/RWKV.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/RWKV.json) |
| Safe Wallet | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Safe%20Wallet.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Safe%20Wallet.json) |
| Safepal | Crypto | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Safepal.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Safepal.json) |
| SafeSkill | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SafeSkill.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SafeSkill.json) |
| sakurafrp | China-Native | 58 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/sakurafrp.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/sakurafrp.json) |
| SambaNova | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SambaNova.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SambaNova.json) |
| Samsung China | Foreign Direct | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Samsung%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Samsung%20China.json) |
| Sankei | News Intl | 30 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Sankei.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Sankei.json) |
| Santander | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Santander.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Santander.json) |
| Scale AI | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Scale%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Scale%20AI.json) |
| schoopia | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/schoopia.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/schoopia.json) |
| SCMP | News Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SCMP.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SCMP.json) |
| seasun | China-Native | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/seasun.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/seasun.json) |
| Sega | Games Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Sega.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Sega.json) |
| segmentfault | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/segmentfault.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/segmentfault.json) |
| SenseAvatar | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SenseAvatar.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SenseAvatar.json) |
| SenseCore | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SenseCore.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SenseCore.json) |
| SenseFoundry | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SenseFoundry.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SenseFoundry.json) |
| SenseNova | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SenseNova.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SenseNova.json) |
| SenseTime | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SenseTime.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SenseTime.json) |
| Session Messenger | Social Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Session%20Messenger.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Session%20Messenger.json) |
| SF Express | China-Native | 15 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SF%20Express.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SF%20Express.json) |
| shanbay | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/shanbay.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/shanbay.json) |
| Shinhan Bank Korea | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Shinhan%20Bank%20Korea.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Shinhan%20Bank%20Korea.json) |
| ShiZai AI | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ShiZai%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ShiZai%20AI.json) |
| Shunjing AI | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Shunjing%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Shunjing%20AI.json) |
| shuqi | China-Native | 10 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/shuqi.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/shuqi.json) |
| Signal | Social Intl | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Signal.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Signal.json) |
| Sina | China-Native | 26 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Sina.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Sina.json) |
| sinopec | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/sinopec.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/sinopec.json) |
| Skrill | Payments Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Skrill.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Skrill.json) |
| Sky MakerDAO | Crypto | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Sky%20MakerDAO.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Sky%20MakerDAO.json) |
| skyworth | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/skyworth.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/skyworth.json) |
| Slack | Social Intl | 11 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Slack.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Slack.json) |
| Sling | Media Intl | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Sling.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Sling.json) |
| SMBC Japan | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SMBC%20Japan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SMBC%20Japan.json) |
| smzdm | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/smzdm.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/smzdm.json) |
| Snapchat | Social Intl | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Snapchat.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Snapchat.json) |
| SNK | Games Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SNK.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SNK.json) |
| snodehome | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/snodehome.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/snodehome.json) |
| sogou | China-Native | 32 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/sogou.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/sogou.json) |
| sohu | China-Native | 18 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/sohu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/sohu.json) |
| Solscan | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Solscan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Solscan.json) |
| Sony Bank Japan | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Sony%20Bank%20Japan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Sony%20Bank%20Japan.json) |
| SoundCloud | Media Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SoundCloud.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SoundCloud.json) |
| Spotify | Media Intl | 24 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Spotify.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Spotify.json) |
| Square | Payments Intl | 12 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Square.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Square.json) |
| Square Enix | Games Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Square%20Enix.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Square%20Enix.json) |
| Stability AI | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Stability%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Stability%20AI.json) |
| Stack Exchange | Social Intl | 25 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Stack%20Exchange.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Stack%20Exchange.json) |
| stage1st | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/stage1st.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/stage1st.json) |
| Starbucks China | Foreign Direct | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Starbucks%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Starbucks%20China.json) |
| Starling Bank | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Starling%20Bank.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Starling%20Bank.json) |
| starworld | China-Native | 25 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/starworld.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/starworld.json) |
| staticfile | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/staticfile.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/staticfile.json) |
| Steam | Games Intl | 44 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Steam.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Steam.json) |
| Steam China | Foreign Direct | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Steam%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Steam%20China.json) |
| Steam Inventory Helper | Games Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Steam%20Inventory%20Helper.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Steam%20Inventory%20Helper.json) |
| SteamDB | Games Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SteamDB.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/SteamDB.json) |
| sto-express | China-Native | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/sto-express.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/sto-express.json) |
| Straits Times | News Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Straits%20Times.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Straits%20Times.json) |
| Stripe | Payments Intl | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Stripe.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Stripe.json) |
| Substack | Social Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Substack.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Substack.json) |
| suishouji | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/suishouji.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/suishouji.json) |
| sumkoo | China-Native | 10 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/sumkoo.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/sumkoo.json) |
| suning | China-Native | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/suning.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/suning.json) |
| Suno | AI Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Suno.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Suno.json) |
| Supercell | Games Intl | 23 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Supercell.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Supercell.json) |
| sxl | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/sxl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/sxl.json) |
| taihe | China-Native | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/taihe.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/taihe.json) |
| taikang | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/taikang.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/taikang.json) |
| Take-Two 2K | Games Intl | 17 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Take-Two%202K.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Take-Two%202K.json) |
| Taobao | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Taobao.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Taobao.json) |
| taomee | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/taomee.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/taomee.json) |
| TapNow AI | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/TapNow%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/TapNow%20AI.json) |
| TapTap | China-Native | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/TapTap.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/TapTap.json) |
| TapTap Intl | Games Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/TapTap%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/TapTap%20Intl.json) |
| tcl | China-Native | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/tcl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/tcl.json) |
| teambition | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/teambition.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/teambition.json) |
| TeamSpeak | Social Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/TeamSpeak.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/TeamSpeak.json) |
| Telegram | Social Intl | 19 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Telegram.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Telegram.json) |
| Tencent | China-Native | 556 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent.json) |
| Tencent Cloud | China-Native | 290 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent%20Cloud.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent%20Cloud.json) |
| Tencent Games | China-Native | 84 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent%20Games.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent%20Games.json) |
| Tencent Games Intl | Games Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent%20Games%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent%20Games%20Intl.json) |
| Tencent Hunyuan | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent%20Hunyuan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent%20Hunyuan.json) |
| Tencent Music | China-Native | 32 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent%20Music.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent%20Music.json) |
| Tencent SkillHub | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent%20SkillHub.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent%20SkillHub.json) |
| Tencent Yuanbao | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent%20Yuanbao.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent%20Yuanbao.json) |
| Tencent Yuanqi | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent%20Yuanqi.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tencent%20Yuanqi.json) |
| tendcloud | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/tendcloud.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/tendcloud.json) |
| Tesla China | Foreign Direct | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tesla%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tesla%20China.json) |
| tgbus | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/tgbus.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/tgbus.json) |
| The Atlantic | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/The%20Atlantic.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/The%20Atlantic.json) |
| The Economist | News Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/The%20Economist.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/The%20Economist.json) |
| The Guardian | News Intl | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/The%20Guardian.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/The%20Guardian.json) |
| The New Yorker | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/The%20New%20Yorker.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/The%20New%20Yorker.json) |
| The Times | News Intl | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/The%20Times.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/The%20Times.json) |
| Threads | Social Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Threads.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Threads.json) |
| Threema | Social Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Threema.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Threema.json) |
| tiancity | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/tiancity.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/tiancity.json) |
| Tiangong AI | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tiangong%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tiangong%20AI.json) |
| tianyancha | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/tianyancha.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/tianyancha.json) |
| Tidal | Media Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tidal.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tidal.json) |
| TikTok | Social Intl | 39 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/TikTok.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/TikTok.json) |
| Time | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Time.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Time.json) |
| Tmall | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tmall.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tmall.json) |
| tmtpost | China-Native | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/tmtpost.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/tmtpost.json) |
| Together AI | AI Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Together%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Together%20AI.json) |
| TON Network | Crypto | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/TON%20Network.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/TON%20Network.json) |
| tongcheng | China-Native | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/tongcheng.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/tongcheng.json) |
| tongfang | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/tongfang.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/tongfang.json) |
| Toss Bank | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Toss%20Bank.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Toss%20Bank.json) |
| Trae | China-Native | 12 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Trae.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Trae.json) |
| Trae Intl | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Trae%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Trae%20Intl.json) |
| Trezor | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Trezor.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Trezor.json) |
| Truist | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Truist.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Truist.json) |
| Trust Bank SG | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Trust%20Bank%20SG.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Trust%20Bank%20SG.json) |
| Trust Wallet | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Trust%20Wallet.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Trust%20Wallet.json) |
| trustasia | China-Native | 11 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/trustasia.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/trustasia.json) |
| Tumblr | Social Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tumblr.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Tumblr.json) |
| TVer | Media Intl | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/TVer.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/TVer.json) |
| Twitch | Media Intl | 35 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Twitch.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Twitch.json) |
| U-NEXT | Media Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/U-NEXT.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/U-NEXT.json) |
| Ubisoft | Games Intl | 31 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ubisoft.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Ubisoft.json) |
| UBS | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/UBS.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/UBS.json) |
| ubuntukylin | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ubuntukylin.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ubuntukylin.json) |
| uc | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/uc.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/uc.json) |
| ucloud | China-Native | 54 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ucloud.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ucloud.json) |
| Udio | AI Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Udio.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Udio.json) |
| umeng | China-Native | 10 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/umeng.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/umeng.json) |
| UnionPay | China-Native | 14 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/UnionPay.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/UnionPay.json) |
| Uniswap | Crypto | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Uniswap.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Uniswap.json) |
| United Daily News | News Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/United%20Daily%20News.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/United%20Daily%20News.json) |
| Unity China | Foreign Direct | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Unity%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Unity%20China.json) |
| UOB | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/UOB.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/UOB.json) |
| upai | China-Native | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/upai.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/upai.json) |
| Upbit | Crypto | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Upbit.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Upbit.json) |
| US Bank | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/US%20Bank.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/US%20Bank.json) |
| USA Today | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/USA%20Today.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/USA%20Today.json) |
| vancl | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/vancl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/vancl.json) |
| vaptcha | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/vaptcha.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/vaptcha.json) |
| Venmo | Payments Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Venmo.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Venmo.json) |
| Verifone | Payments Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Verifone.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Verifone.json) |
| vgtime | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/vgtime.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/vgtime.json) |
| Viber | Social Intl | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Viber.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Viber.json) |
| Vimeo | Media Intl | 16 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Vimeo.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Vimeo.json) |
| Visa | Payments Intl | 151 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Visa.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Visa.json) |
| Visa China | Foreign Direct | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Visa%20China.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Visa%20China.json) |
| Viu ViuTV | Media Intl | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Viu%20ViuTV.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Viu%20ViuTV.json) |
| Vivo | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Vivo.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Vivo.json) |
| VK | Social Intl | 37 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/VK.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/VK.json) |
| VOA | News Intl | 48 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/VOA.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/VOA.json) |
| Volcengine | China-Native | 278 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Volcengine.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Volcengine.json) |
| VRChat | Games Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/VRChat.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/VRChat.json) |
| vrzwk | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/vrzwk.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/vrzwk.json) |
| Wall Street Journal | News Intl | 13 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Wall%20Street%20Journal.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Wall%20Street%20Journal.json) |
| WalletConnect | Crypto | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/WalletConnect.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/WalletConnect.json) |
| wanfang | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/wanfang.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/wanfang.json) |
| wangsu | China-Native | 27 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/wangsu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/wangsu.json) |
| wanmei | China-Native | 14 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/wanmei.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/wanmei.json) |
| Wargaming | Games Intl | 12 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Wargaming.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Wargaming.json) |
| Washington Post | News Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Washington%20Post.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Washington%20Post.json) |
| wasu | China-Native | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/wasu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/wasu.json) |
| WB Games | Games Intl | 6 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/WB%20Games.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/WB%20Games.json) |
| weathercn | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/weathercn.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/weathercn.json) |
| Weibo | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Weibo.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Weibo.json) |
| Weibo Intl | Social Intl | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Weibo%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Weibo%20Intl.json) |
| weiphone | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/weiphone.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/weiphone.json) |
| Weixin | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Weixin.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Weixin.json) |
| WeLab Bank | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/WeLab%20Bank.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/WeLab%20Bank.json) |
| Wells Fargo | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Wells%20Fargo.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Wells%20Fargo.json) |
| wenshushu | China-Native | 12 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/wenshushu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/wenshushu.json) |
| Westpac | Banks | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Westpac.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Westpac.json) |
| WeTV | Media Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/WeTV.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/WeTV.json) |
| WhatsApp | Social Intl | 11 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/WhatsApp.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/WhatsApp.json) |
| Windsurf | AI Intl | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Windsurf.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Windsurf.json) |
| Wise | Payments Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Wise.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Wise.json) |
| wiwide | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/wiwide.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/wiwide.json) |
| wjx | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/wjx.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/wjx.json) |
| wolai | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/wolai.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/wolai.json) |
| WorkBuddy | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/WorkBuddy.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/WorkBuddy.json) |
| Worldpay | Payments Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Worldpay.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Worldpay.json) |
| WorldRemit | Payments Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/WorldRemit.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/WorldRemit.json) |
| WPS | China-Native | 13 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/WPS.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/WPS.json) |
| X Twitter | Social Intl | 23 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/X%20Twitter.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/X%20Twitter.json) |
| xAI | AI Intl | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/xAI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/xAI.json) |
| Xbox | Games Intl | 41 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Xbox.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Xbox.json) |
| xd | China-Native | 11 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/xd.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/xd.json) |
| xedge | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/xedge.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/xedge.json) |
| xiaoheihe | China-Native | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/xiaoheihe.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/xiaoheihe.json) |
| Xiaohongshu | China-Native | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Xiaohongshu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Xiaohongshu.json) |
| Xiaomi | China-Native | 50 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Xiaomi.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Xiaomi.json) |
| xiaoyuzhou | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/xiaoyuzhou.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/xiaoyuzhou.json) |
| Xiezuocat | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Xiezuocat.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Xiezuocat.json) |
| ximalaya | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ximalaya.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ximalaya.json) |
| Xoom | Payments Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Xoom.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Xoom.json) |
| xueersi | China-Native | 15 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/xueersi.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/xueersi.json) |
| xueqiu | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/xueqiu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/xueqiu.json) |
| xunlei | China-Native | 11 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/xunlei.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/xunlei.json) |
| Yazui AI | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Yazui%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Yazui%20AI.json) |
| ymtc | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ymtc.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ymtc.json) |
| ynet | China-Native | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ynet.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ynet.json) |
| YNOproject | Games Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/YNOproject.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/YNOproject.json) |
| yokaverse | China-Native | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yokaverse.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yokaverse.json) |
| Yomiuri Shimbun | News Intl | 13 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Yomiuri%20Shimbun.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Yomiuri%20Shimbun.json) |
| Yostar Intl | Games Intl | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Yostar%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Yostar%20Intl.json) |
| Youku | China-Native | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Youku.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Youku.json) |
| Youku Intl | Media Intl | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Youku%20Intl.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Youku%20Intl.json) |
| YouMind | AI Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/YouMind.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/YouMind.json) |
| youquan | China-Native | 10 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/youquan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/youquan.json) |
| YouTube | Media Intl | 176 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/YouTube.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/YouTube.json) |
| youzan | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/youzan.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/youzan.json) |
| yto-express | China-Native | 43 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yto-express.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yto-express.json) |
| yuanbei | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yuanbei.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yuanbei.json) |
| yuanfudao | China-Native | 12 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yuanfudao.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yuanfudao.json) |
| yuewen | China-Native | 21 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yuewen.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yuewen.json) |
| yuketang | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yuketang.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yuketang.json) |
| yundaex | China-Native | 9 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yundaex.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yundaex.json) |
| yunfanjiasu | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yunfanjiasu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yunfanjiasu.json) |
| yy | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yy.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/yy.json) |
| Z.ai | AI Intl | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Z.ai.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Z.ai.json) |
| ZA Bank | Banks | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ZA%20Bank.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ZA%20Bank.json) |
| Zaobao | News Intl | 3 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Zaobao.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Zaobao.json) |
| zdns | China-Native | 12 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/zdns.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/zdns.json) |
| zhangtao | China-Native | 8 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/zhangtao.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/zhangtao.json) |
| Zhihe AI | China-Native | 1 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Zhihe%20AI.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Zhihe%20AI.json) |
| Zhihu | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Zhihu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Zhihu.json) |
| Zhipu | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Zhipu.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/Zhipu.json) |
| zhubajie | China-Native | 5 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/zhubajie.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/zhubajie.json) |
| ziroom | China-Native | 2 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ziroom.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/ziroom.json) |
| zte | China-Native | 7 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/zte.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/zte.json) |
| zto-express | China-Native | 13 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/zto-express.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/zto-express.json) |
| zuoyebang | China-Native | 4 | [SRS](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/zuoyebang.srs) · [JSON](https://raw.githubusercontent.com/elianokk/ruleset/main/sing-box/zuoyebang.json) |

[来源与标签](../docs/SOURCES.md) · [缓存与生命周期](../docs/PIPELINE.md) · [授权](../NOTICE.md)
