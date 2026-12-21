# WeChat / Weixin official domain and IP evidence audit

**Checked:** 2026-12-21.
**Worktree:** C:/Users/靓仔刘刘/.codex/worktrees/ruleset-main/ruleset at 1cc0beada8ca8d1242fd5367b6cf03d273f39b4a.
**Scope:** evidence audit against the current worktree, the pinned V2Fly source, and first-party Tencent/WeChat material. The resulting implementation renames the subscription to WeChat and publishes the approved domain/IP decisions.

## Decision standard

A domain is included only when a first-party Tencent/WeChat page or a pinned upstream record identifies it as a product or documented endpoint. V2Fly membership proves source-list membership; it does not prove that every subdomain has the same product purpose. A domain name that merely resembles wechat or weixin is excluded.

The audit separates Weixin product, WeChat product, Weixin Pay/payment, Tencent public cloud/shared infrastructure, and Ads/telemetry/HTTPDNS/PCDN/Privacy.

## Executive findings

1. Confirmed product roots: weixin.qq.com is a Weixin product surface; wechat.com and www.wechat.com are the WeChat product surface. Tencent describes Weixin and WeChat as sister products with different primary markets. The geographic description does not authorize every subdomain under either parent.
2. Confirmed documented endpoint families: api.weixin.qq.com, mp.weixin.qq.com, and open.weixin.qq.com are Weixin developer/platform endpoints referenced by official developer material. api.mch.weixin.qq.com, api2.mch.weixin.qq.com, pay.weixin.qq.com, and wechatpay.cn are Weixin Pay/payment endpoints retained as the payment component inside the combined WeChat bundle.
3. Do not broaden from parent names: qq.com, tencent.com, tencentcloudapi.com, myqcloud.com, tencentcos.* and work.weixin.qq.com are not WeChat/Weixin product proof. They must not be added to a WeChat/Weixin bundle merely because they contain a Tencent or Weixin-looking label.
4. Ads and HTTPDNS are separate: ad.weixin.qq.com is pinned upstream with @ads. dns.weixin.qq.com and dns.weixin.qq.com.cn are pinned under category-httpdns-cn with @ads, and the repository review decision defers treating them as ordinary public DNS or ordinary WeChat traffic. Keep these in Ads/HTTPDNS review scope.
5. The locked V2Fly snapshot has no product IP list, but the official WeChat Face Pay network page publishes bounded WeChat service destinations. The repository may approve only those documented /32 and /128 addresses; generic Tencent ASN, cloud, CDN and DNS-derived ranges remain excluded.

## Local pinned-source evidence

The repository locks v2fly/domain-list-community at commit [091604b5a3d20aa5793bbb8fc92033f9c9f59208](https://github.com/v2fly/domain-list-community/tree/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data).

| Source row | Match / attribute | What it proves | Audit treatment |
|---|---|---|---|
| [tencent L26](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/tencent#L26) | qq.com | Tencent source membership for QQ | Tencent/QQ evidence only; not WeChat/Weixin endpoint evidence. |
| [tencent L32](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/tencent#L32) | servicewechat.com | Tencent source membership | Auxiliary platform candidate; no core-product expansion without host-specific first-party use evidence. |
| [tencent L46-L49](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/tencent#L46-L49) | wechat.com, wechatpay.cn, weixin.com | Tencent source membership for three roots | Product/payment candidates, each with its own first-party boundary. |
| [tencent L50-L54](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/tencent#L50-L54) | weixinsxy.com, wxcloudrun.com, wxgateway.com, wxlivecdn.com | Tencent source membership | Tencent or platform infrastructure candidates; not automatic Weixin product endpoints. |
| [tencent L114](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/tencent#L114) | ad.weixin.qq.com @ads | Ads classification | Keep in Ads; exclude from ordinary Weixin product routing. |
| [category-httpdns-cn L46-L48](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/category-httpdns-cn#L46-L48) | dns.weixin.qq.com, dns.weixin.qq.com.cn, httpdns.kg.qq.com @ads | HTTPDNS source classification | Keep in HTTPDNS/Ads review; not proof of a public user-facing DNS service. |
| [private L162-L164](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/private#L162-L164) | localhost.weixin.qq.com, localhost.work.weixin.qq.com | Local-client loopback login names | Private/local client behavior; not public service endpoints. |
| [tencent-dev L13-L17](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/tencent-dev#L13-L17) | weixinbridge.com, badjs.weixinbridge.com @ads @telemetry | Tencent developer/telemetry membership | Separate developer/telemetry scope; not core Weixin. |
| [greatfire L3](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/greatfire#L3) | freewechat.com | Third-party list entry | Not official Tencent/WeChat evidence; exclude. |

The current worktree publishes one combined WeChat.canonical.txt. It contains evidence-backed WeChat/Weixin product roots, exact developer/payment/location hosts, and the approved official service destinations and IP/CIDRs. weixin110.qq.com and weixinbridge.com remain outside the core bundle because this audit did not establish host-specific first-party product use.

## First-party domain conclusions

| Domain / family | Attribution | Evidence checked 2026-12-21 | Decision | Reason |
|---|---|---|---|---|
| weixin.qq.com | Weixin product | [Weixin official portal](https://weixin.qq.com/); [Tencent Weixin & WeChat](https://www.tencent.com/products/weixin-wechat/) | Include in combined WeChat bundle | First-party product surface and Tencent product identity. Do not infer purpose for every child. |
| weixin.com | Weixin product root | [Weixin official domain](https://weixin.com/); pinned [tencent L49](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/tencent#L49) | Include in combined WeChat bundle | Root is a first-party Weixin surface and pinned Tencent membership exists; ancillary children remain unproven. |
| wechat.com, www.wechat.com | WeChat product | [WeChat official portal](https://www.wechat.com/); [Tencent Weixin & WeChat](https://www.tencent.com/products/weixin-wechat/) | Include in combined WeChat bundle | First-party international product surface; keep its regional behavior separate through China-Native/China policy rather than a second brand file. |
| api.weixin.qq.com | Weixin developer/API platform | [Official Account access overview](https://developers.weixin.qq.com/doc/offiaccount/Basic_Information/Access_Overview.html); [Mini Program network docs](https://developers.weixin.qq.com/miniprogram/dev/framework/ability/network.html) | Include in Weixin API/platform scope | Official developer documentation uses the api.weixin.qq.com family. |
| mp.weixin.qq.com | Weixin Official Accounts platform | [Weixin developer documentation](https://developers.weixin.qq.com/doc/offiaccount/Basic_Information/Access_Overview.html); [Weixin portal](https://weixin.qq.com/) | Include in Weixin platform scope | Official Accounts management/developer surface; not Ads or generic cloud. |
| open.weixin.qq.com | Weixin Open Platform | [Open Platform API overview](https://developers.weixin.qq.com/doc/oplatform/Third-party_Platforms/Third_party_platform_api_overview.html) | Include in Weixin Open Platform scope | First-party developer platform endpoint. |
| servicewechat.com | Weixin platform/Mini Program auxiliary namespace | Pinned [tencent L32](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/tencent#L32); [Mini Program network docs](https://developers.weixin.qq.com/miniprogram/dev/framework/ability/network.html) | Include in combined WeChat bundle; do not expand blindly | Platform adjacency is supported, but every child host is not documented as a first-party endpoint. |
| api.mch.weixin.qq.com | Weixin Pay merchant API | [WeChat Pay docs](https://pay.wechatpay.cn/) | Include in combined WeChat bundle | Payment API namespace, retained as the payment component. |
| api2.mch.weixin.qq.com | Weixin Pay alternate/legacy API | [WeChat Pay docs](https://pay.wechatpay.cn/) | Include in combined WeChat bundle | Payment API family retained as an official documented endpoint. |
| pay.weixin.qq.com | Weixin Pay payment surface | [WeChat Pay docs](https://pay.wechatpay.cn/) | Include in combined WeChat bundle | Payment service surface retained as the payment component. |
| wechatpay.cn | Weixin Pay brand/docs | [WeChat Pay docs](https://pay.wechatpay.cn/); pinned [tencent L47](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/tencent#L47) | Include in combined WeChat bundle | Payment attribution is supported; messaging purpose is not. |
| weixin110.qq.com | Security/support candidate | Current canonical only; no exact first-party mapping found in this audit | Hold | Name similarity and local membership are insufficient. |
| weixinbridge.com | Tencent developer/bridge candidate | Pinned [tencent-dev L13-L17](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/tencent-dev#L13-L17) | Separate developer/infrastructure scope | No core Weixin product assignment; badjs child is Ads/telemetry. |
| work.weixin.qq.com | WeCom/WeChat Work | Pinned [private L162-L164](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/private#L162-L164); [WeCom site](https://work.weixin.qq.com/) | Exclude from WeChat/Weixin; separate WeCom product | Different Tencent product. Shared weixin label is not product identity. |
| qq.com and arbitrary *.qq.com | Tencent/QQ shared parent | Pinned [tencent L26-L27](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/tencent#L26-L27); [QQ portal](https://www.qq.com/) | Exclude from WeChat/Weixin product scope | QQ/Tencent parent evidence is not WeChat/Weixin evidence. |
| tencent.com, tencent.net, tencent.com.cn | Tencent corporate/shared | Pinned [tencent L33-L40](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/tencent#L33-L40); [Tencent corporate site](https://www.tencent.com/) | Exclude from WeChat/Weixin product scope | Corporate ownership is broader than product use. |
| wxcloudrun.com, wxgateway.com, wxlivecdn.com, weixinsxy.com | Tencent platform/infrastructure candidates | Pinned [tencent L50-L54](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/tencent#L50-L54) | Hold or separate infrastructure scope | Names and membership do not prove a Weixin client endpoint or a single-tenant product. |
| freewechat.com | Third-party site | Pinned [greatfire L3](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/greatfire#L3) | Exclude | No Tencent/WeChat first-party ownership or service evidence. |

## Purpose-specific boundaries

### Ads and telemetry

- ad.weixin.qq.com is explicitly @ads in the locked V2Fly tencent source at line 114. Keep it in Ads only.
- badjs.weixinbridge.com is explicitly @ads @telemetry in tencent-dev. Keep it out of ordinary WeChat routing.
- The local AGH allowlist contains ad.weixin.qq.com, dns.weixin.qq.com.cn, and aedns.weixin.qq.com as reviewed exceptions. That is a local policy artifact, not proof of ordinary Weixin product use.

### HTTPDNS

- dns.weixin.qq.com and dns.weixin.qq.com.cn are listed in locked category-httpdns-cn with @ads.
- The local review decision at [review-decisions.json L114-L122](../../.ruleset/registry/review-decisions.json#L114) defers ordinary China-Native approval because the source identifies an application HTTPDNS clue, not a confirmed public user-facing resolver.
- Keep both in HTTPDNS/Ads review. Do not copy them into the ordinary WeChat bundle or convert them into a general DNS direct rule without newer first-party documentation.

### PCDN and Privacy

No WeChat/Weixin-specific PCDN host was found in the locked PCDN source or current PCDN report. Do not infer PCDN status from wxlivecdn.com, wxcloudrun.com, or a host containing cdn. No exact WeChat/Weixin host was found in the locked Privacy source during this audit. Privacy routing requires a purpose-specific source record.

## IP and CIDR evidence

The official WeChat Face Pay network requirements page publishes wildcard service domains and a fixed IP allowlist. It identifies individual IPv4 and IPv6 destinations used by the terminal service. The repository records the non-HTTPDNS service addresses as /32 or /128 approvals for WeChat.

The aedns.weixin.qq.com IP group remains outside ordinary WeChat because it is the documented HTTPDNS path. The repository keeps dns.weixin.qq.com, dns.weixin.qq.com.cn and related resolver entries in the independent Ads/HTTPDNS scope. The same boundary applies to Ads, Privacy, Telemetry and PCDN entries.

The approved WeChat IP decisions flow through the existing aggregation path into Tencent, China-Native and China. They are service specific and do not claim that all Tencent-owned addresses belong to WeChat. No Tencent ASN, broad Tencent Cloud range, CDN range or current DNS answer is inferred into WeChat.

## Repository disposition

The repository publishes one combined WeChat brand subscription. It contains the verified WeChat and Weixin roots, documented developer/payment/location endpoints, exact shared-infrastructure hosts named by the official whitelist, and the approved non-HTTPDNS Face Pay service destinations. The same approved facts remain available through Tencent, China-Native and China.

1. Keep wechat.com, weixin.com, weixin.qq.com, servicewechat.com, wechatpay.cn, wechatpay.com and the reviewed exact service hosts in WeChat.
2. Keep ad.weixin.qq.com, dns.weixin.qq.com, dns.weixin.qq.com.cn, telemetry hosts, Privacy hosts and PCDN hosts in their purpose-specific subscriptions. They must not be reintroduced through a broad WeChat suffix.
3. Keep weixin110.qq.com, weixinbridge.com, wxcloudrun.com, wxgateway.com, wxlivecdn.com, weixinsxy.com, arbitrary *.qq.com and generic Tencent Cloud parents outside the core WeChat bundle unless a host-specific first-party decision is recorded.
4. Do not expand the approved IP list from Tencent ASN ownership, cloud tenant ranges, CDN edges or DNS observations.

## Source register

| Ref | First-party source | Evidence boundary | Checked |
|---|---|---|---|
| T1 | [Tencent: Weixin & WeChat](https://www.tencent.com/products/weixin-wechat/) | Distinguishes Weixin and WeChat markets and identifies Weixin Pay; does not enumerate every hostname. | 2026-12-21 |
| W1 | [Weixin official portal](https://weixin.qq.com/) | First-party Weixin surface. | 2026-12-21 |
| W2 | [WeChat official portal](https://www.wechat.com/) | First-party international WeChat surface. | 2026-12-21 |
| D1 | [Official Account access overview](https://developers.weixin.qq.com/doc/offiaccount/Basic_Information/Access_Overview.html) | Official developer/API documentation; not every child host. | 2026-12-21 |
| D2 | [Mini Program network documentation](https://developers.weixin.qq.com/miniprogram/dev/framework/ability/network.html) | Official network configuration; not a product CIDR. | 2026-12-21 |
| D3 | [Open Platform API overview](https://developers.weixin.qq.com/doc/oplatform/Third-party_Platforms/Third_party_platform_api_overview.html) | Official Open Platform documentation. | 2026-12-21 |
| P1 | [WeChat Pay documentation](https://pay.wechatpay.cn/) | First-party payment surface; payment attribution only. | 2026-12-21 |
| P2 | [WeChat Face Pay network requirements](https://pay.wechatpay.cn/wiki/doc/wxfacepay/faq/network.html) | Official terminal/backend domain and IP allowlist; service-specific evidence, not a Tencent-wide allocation. | 2026-12-21 |
| C1 | [Tencent Cloud COS endpoints](https://intl.cloud.tencent.com/document/product/436/30613) | Official shared/tenant endpoint forms; not a WeChat CIDR. | 2026-12-21 |
| U1 | [Pinned V2Fly tencent source](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/tencent) | Locked membership and source attributes; not standalone official use proof. | Snapshot locked locally |
| U2 | [Pinned V2Fly category-httpdns-cn source](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/category-httpdns-cn) | HTTPDNS classification and @ads attributes. | Snapshot locked locally |
| U3 | [Pinned V2Fly private source](https://github.com/v2fly/domain-list-community/blob/091604b5a3d20aa5793bbb8fc92033f9c9f59208/data/private) | Local loopback/login names; not public service endpoints. | Snapshot locked locally |

## Unresolved items

- Exact current function of weixin110.qq.com.
- Exact host scope under weixinbridge.com, wxcloudrun.com, wxgateway.com, wxlivecdn.com and weixinsxy.com.
- A general WeChat/Weixin product CIDR allocation beyond the official Face Pay service destinations. The current approved IP list is intentionally limited to the official page above.
