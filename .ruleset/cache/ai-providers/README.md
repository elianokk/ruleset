# Clash Ruleset for AI Providers

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Ruleset: Clash Classical](https://img.shields.io/badge/Clash-Rule--Provider-orange.svg)](#-clash--mihomo-使用配置教程)

专为 **Clash** / **Clash Meta (Mihomo)** / **Clash Verge Rev** / **Clash Nyanpasu** / **Stash** / **Shadowrocket** 设计的高精度 AI Provider 分流规则集。

专注于纯粹的 **域名 (DOMAIN)** 与 **IP/ASN** 资源匹配，**不依赖** 客户端进程名，具备极佳的通用性与跨平台兼容性。

---

## 🎯 设计原则

- **以真实 IP 是否可见为准**：判断标准不是「域名是否 AI 厂商专有」，而是「该连接是否会让 AI Provider 侧看到真实 IP」。凡 Provider 能观察到的连接（含 API、Web、Dev/MCP、遥测与崩溃上报）一律收录走代理，确保 Provider 侧只看到代理 IP。第三方 AI Provider（Bedrock / Vertex AI / Foundry 等，不向 Anthropic 回传用户信息）与通用第三方源（`registry.npmjs.org` / `formulae.brew.sh` / `googlesource.com` 等）不在本规则集范围内。
- **隔离 Google 流量**：Antigravity 仅匹配其专有 PA 后端与 Gemini 接口，绝不使用 `google.com` / `googleapis.com` 泛后缀，不影响日常 Google 服务。
- **规则纯粹精准**：全面采用精准主机 (`DOMAIN`)、后缀 (`DOMAIN-SUFFIX`) 与厂商官方公布的 CIDR。仅在厂商专有、不可能误伤的前缀场景下才用关键词（`DOMAIN-KEYWORD`，如 ChatGPT Web 专属的 `chatgpt-async-webps-prod` WebPubSub 租户）。

---

## 📦 规则集列表与订阅链接

| 规则集名称 | 适用范围 | 条目数 | GitHub 官方直连订阅链接 |
| :--- | :--- | :---: | :--- |
| **AIProviders** | **三合一全量合集**（含 OpenAI、Anthropic、Antigravity 全部域名与官方出口 IP） | 132 | `https://raw.githubusercontent.com/zfdang/clash-ruleset-ai-providers/main/AIProviders.yaml` |
| **OpenAI** | ChatGPT、Sora、OpenAI API、LiveKit/WebPubSub 租户、专用 CDN、官方 Voice 出口 IP | 55 | `https://raw.githubusercontent.com/zfdang/clash-ruleset-ai-providers/main/OpenAI.yaml` |
| **Antigravity** | Google Antigravity 编辑器、Gemini、Cloud Code PA、AI Studio、NotebookLM | 47 | `https://raw.githubusercontent.com/zfdang/clash-ruleset-ai-providers/main/Antigravity.yaml` |
| **Anthropic** | Claude (Web/App)、Anthropic API、Dev/MCP 专用端点、Claude Code 遥测上报、官方 IPv4/IPv6 网段与 ASN | 30 | `https://raw.githubusercontent.com/zfdang/clash-ruleset-ai-providers/main/Anthropic.yaml` |

> 仓库根目录与 `rules/` 子目录下的文件完全一致，您可以按喜好引用。

---

## 🚀 Clash / Mihomo 使用配置教程

无论您使用的是 **Clash Verge Rev**、**Mihomo Party**、**Clash Nyanpasu** 还是 **原版 Clash**，只需将规则加入配置文件的 `rule-providers`、`proxy-groups` 与 `rules` 即可。

### 方案一：三类 Provider 独立分流（推荐）

各个 AI 厂商风控标准不一（如 Antigravity 对机房 IP 要求极严，Claude 偏好英美节点，OpenAI 支持多地区）。独立分流允许为每个 AI 平台指定不同的出口节点。

```yaml
# 1. 策略组配置 (proxy-groups)
proxy-groups:
  # Antigravity 策略组：强烈建议分配纯净家庭宽带 / 住宅 IP，避开常见数据中心机房
  - name: "🚀 Antigravity"
    type: select
    proxies:
      - "🇺🇸 美国住宅"
      - "🇸🇬 新加坡原生"
      - DIRECT

  # OpenAI 策略组：美国 / 日本 / 新加坡 等常用优质节点
  - name: "🤖 OpenAI"
    type: select
    proxies:
      - "🇺🇸 美国 01"
      - "🇯🇵 日本 01"
      - DIRECT

  # Anthropic 策略组：Claude 服务节点
  - name: "🧠 Anthropic"
    type: select
    proxies:
      - "🇺🇸 美国 01"
      - "🇬🇧 英国 01"
      - DIRECT

# 2. 规则提供者 (rule-providers)
rule-providers:
  antigravity-rules:
    type: http
    behavior: classical
    url: "https://raw.githubusercontent.com/zfdang/clash-ruleset-ai-providers/main/Antigravity.yaml"
    path: ./ruleset/Antigravity.yaml
    interval: 86400

  openai-rules:
    type: http
    behavior: classical
    url: "https://raw.githubusercontent.com/zfdang/clash-ruleset-ai-providers/main/OpenAI.yaml"
    path: ./ruleset/OpenAI.yaml
    interval: 86400

  anthropic-rules:
    type: http
    behavior: classical
    url: "https://raw.githubusercontent.com/zfdang/clash-ruleset-ai-providers/main/Anthropic.yaml"
    path: ./ruleset/Anthropic.yaml
    interval: 86400

# 3. 匹配规则 (rules)
rules:
  - RULE-SET,antigravity-rules,🚀 Antigravity
  - RULE-SET,openai-rules,🤖 OpenAI
  - RULE-SET,anthropic-rules,🧠 Anthropic
  # 其他常规规则（如 GEOIP,CN,DIRECT 等）
```

---

### 方案二：统一聚合分流

如果您只需要一个统管所有 AI 服务的策略组，使用 `AIProviders.yaml` 即可一步到位：

```yaml
# 1. 策略组配置
proxy-groups:
  - name: "✨ AI Services"
    type: select
    proxies:
      - "🇺🇸 美国 01"
      - "🇯🇵 日本 01"
      - "🇸🇬 新加坡 01"
      - DIRECT

# 2. 规则提供者
rule-providers:
  ai-providers:
    type: http
    behavior: classical
    url: "https://raw.githubusercontent.com/zfdang/clash-ruleset-ai-providers/main/AIProviders.yaml"
    path: ./ruleset/AIProviders.yaml
    interval: 86400

# 3. 匹配规则
rules:
  - RULE-SET,ai-providers,✨ AI Services
  # 其他常规规则
```

---

## 🔍 各 Provider 收录明细对照表

### 🤖 OpenAI
- **核心站点与产品**：`DOMAIN-SUFFIX,openai.com`, `DOMAIN-SUFFIX,chatgpt.com`, `DOMAIN-SUFFIX,chat.com`, `DOMAIN-SUFFIX,sora.com`, `DOMAIN-SUFFIX,oaistatic.com`, `DOMAIN-SUFFIX,oaiusercontent.com`, `DOMAIN-SUFFIX,oaistatsig.com`, `DOMAIN-SUFFIX,crixet.com`, `DOMAIN-SUFFIX,chatgpt.site`
- **实时语音通讯 (LiveKit 专属租户)**：`DOMAIN-SUFFIX,chatgpt.livekit.cloud`
- **人机验证 (ArkoseLabs 专用子域)**：`DOMAIN,openai-api.arkoselabs.com`, `DOMAIN,client-api.arkoselabs.com`
- **专用 CDN / 资源存储 / 精准埋点**：`DOMAIN,cdn.openaimerge.com`, `DOMAIN,chat.openai.com.cdn.cloudflare.net`, `DOMAIN,openai.com.cdn.cloudflare.net`, `DOMAIN,openaiassets.blob.core.windows.net`, `DOMAIN,openaicom-api-bdcpf8c6d2e9atf6.z01.azurefd.net`, `DOMAIN,openaicomproductionae4b.blob.core.windows.net`, `DOMAIN,production-openaicom-storage.azureedge.net`, `DOMAIN,openaiapi-site.azureedge.net`, `DOMAIN,openaicom.imgix.net`, `DOMAIN,browser-intake-datadoghq.com`, `DOMAIN,rum.browser-intake-datadoghq.com`, `DOMAIN,static.cloudflareinsights.com`, `DOMAIN,openai.qualtrics.com`, `DOMAIN,o33249.ingest.sentry.io`, `DOMAIN,o207216.ingest.sentry.io`
- **官方 ChatGPT Voice 出口 IP**：`4.151.200.38/32` 等共计 23 个 `/32`（数据来源：`https://openai.com/chatgpt-voice.json`）

### 🧠 Anthropic
- **核心站点与 Web**：`DOMAIN-SUFFIX,anthropic.com`, `DOMAIN-SUFFIX,claude.ai`, `DOMAIN-SUFFIX,claude.com`, `DOMAIN-SUFFIX,clau.de`, `DOMAIN-SUFFIX,claude.dev`, `DOMAIN-SUFFIX,claudeusercontent.com`
- **开发者与 MCP 专用**：`DOMAIN-SUFFIX,claudemcpclient.com`, `DOMAIN-SUFFIX,claudemcpcontent.com`
- **专用 CDN / 认证**：`DOMAIN,servd-anthropic-website.b-cdn.net`, `DOMAIN,anthropic.com.cdn.cloudflare.net`, `DOMAIN,anthropic.imgix.net`, `DOMAIN,anthropic.auth0.com`
- **Claude Code 遥测**：`DOMAIN,http-intake.logs.us5.datadoghq.com`, `DOMAIN,browser-intake-us5-datadoghq.com`, `DOMAIN,o1158394.ingest.us.sentry.io`
- **官方公布 IP 网段与 ASN**：`IP-CIDR,160.79.104.0/21`, `IP-CIDR,153.61.208.0/20`, `IP-CIDR,153.61.224.0/22`（IPv4）、`IP-CIDR6,2607:6bc0::/48`（IPv6）、`IP-ASN,399358`（数据来源：[Anthropic Docs](https://platform.claude.com/docs/en/api/ip-addresses)）

### 🚀 Antigravity (Google)
- **后端服务 (Cloud Code PA / 调度服务)**：`DOMAIN,antigravity-pa.googleapis.com`, `DOMAIN,antigravity.googleapis.com`, `DOMAIN,daily-cloudcode-pa.googleapis.com`, `DOMAIN,cloudcode-pa.googleapis.com`, `DOMAIN,cloudaicompanion.googleapis.com`, `DOMAIN,geller-pa.googleapis.com`, `DOMAIN,robinfrontend-pa.googleapis.com`, `DOMAIN,aisandbox-pa.googleapis.com`, `DOMAIN-SUFFIX,antigravity-unleash.goog`, `DOMAIN-SUFFIX,antigravity.google`
- **企业调度与更新检查**包含下方来源表所列的 4 个 `businessaicode` 主机和 2 个 App / CLI 更新主机，均按完整域名匹配。
- **推理与辅助接口**：`DOMAIN,antigravity.google.com`, `DOMAIN,aicode.googleapis.com`, `DOMAIN,aida.googleapis.com`, `DOMAIN,alkalicore-pa.clients6.google.com`, `DOMAIN,geminiweb-pa.clients.google.com`, `DOMAIN,geminiweb-pa.clients6.google.com`, `DOMAIN,webchannel-alkalimakersuite-pa.clients6.google.com`, `DOMAIN,alkalimakersuite-pa.clients6.google.com`, `DOMAIN,generativelanguage.googleapis.com`, `DOMAIN-SUFFIX,generativeai.google`, `DOMAIN,proactivebackend-pa.googleapis.com`, `DOMAIN,aiplatform.googleapis.com`
- **官方产品与平台**：`DOMAIN,aistudio.google.com`, `DOMAIN,makersuite.google.com`, `DOMAIN,ai.google.dev`, `DOMAIN-SUFFIX,ai.studio`, `DOMAIN-SUFFIX,jules.google`, `DOMAIN-SUFFIX,gemini.google.com`, `DOMAIN-SUFFIX,gemini.google`, `DOMAIN,gemini.gstatic.com`, `DOMAIN-SUFFIX,bard.google.com`, `DOMAIN-SUFFIX,deepmind.google`, `DOMAIN-SUFFIX,deepmind.com`
- **NotebookLM 专属端点**：`DOMAIN,notebooklm-pa.googleapis.com`, `DOMAIN,notebooklm.googleapis.com`, `DOMAIN,notebooklm.google.com`, `DOMAIN,labstailwind.pa.googleapis.com`, `DOMAIN-SUFFIX,notebooklm.google`, `DOMAIN-SUFFIX,notebook.google`, `DOMAIN,notebook.google.com`
- **身份认证**：`DOMAIN,oauth2.googleapis.com`

---

## 🌐 域名与 IP 来源出处深度解析 (Provenance & Sources)

本项目收录的所有域名与 IP 规则均有据可查，严格遵循 **“官方文档优先、权威上游交叉验证、精准实测兜底”** 的原则。

### 1. 核心数据来源体系

| 来源分类 | 主要出处与依据 | 作用与贡献 |
| :--- | :--- | :--- |
| **官方技术文档与端点** | • OpenAI Voice IP: `https://openai.com/chatgpt-voice.json`<br>• OpenAI 网络白名单建议: [Help Article 9247338](https://help.openai.com/en/articles/9247338)<br>• Anthropic API IP Ranges: `https://docs.anthropic.com/en/api/ip-addresses` | 提供厂商第一手官方认可的入站与出站固定 CIDR（含 IPv4/IPv6）以及专属 Sentry/Datadog 项目。 |
| **权威开源规则上游** | • `v2fly/domain-list-community` (MetaCubeX geosite 上游，包含 `openai`, `anthropic`, `google-deepmind`)<br>• `ACL4SSR`、`dler-io`、`blackmatrix7` (精炼过滤版) | 汇聚全球开发者长期维护的可靠域名库，用于交叉校验新老域名与专有 CDN。 |
| **本地抓包与逆向分析** | • Google Antigravity 本地 `language_server` 与客户端网络抓包 | 精准提取 Antigravity 编辑器在 Agent 运行与代码辅助时所建立的私有 PA 调度连接。 |
| **网络真实性测探** | • WHOIS 溯源反查<br>• HTTP 重定向与证书链检测 | 剔除已失效域名（如 `ai.com`）与历史误收录机房 ASN（如 Vultr `AS20473`）。 |

---

### 2. 各 Provider 规则归属明细

#### 🤖 OpenAI 规则来源

| 条目 / 规则 | 归属分类 | 详细来源与技术依据 |
| :--- | :--- | :--- |
| `openai.com`, `chatgpt.com`, `oaistatic.com`, `oaiusercontent.com` | 核心产品资产 | OpenAI 官方 Web / App 核心服务主域名与前端静态文件托管域（上游 v2fly 标配）。 |
| `chat.com` | 核心产品资产 | OpenAI 于 2024 年底斥巨资收购并直接 301 重定向至 ChatGPT 首页的顶级官方域名。 |
| `sora.com` | 核心产品资产 | OpenAI 旗下文生视频模型 Sora 的官方独立 Web 产品主域名。 |
| `oaistatsig.com` | 特征开关与灰度 | OpenAI 官方搭建的专属 Statsig 代理网关，**取代有误伤风险的通用 `statsig.com`**。 |
| `crixet.com`, `chatgpt.site`, `openai.org` | 重定向与关联资产 | OpenAI 官方备案持有的相关产品辅助域名（经 v2fly / MetaCubeX 确认收录）。 |
| `chatgpt.livekit.cloud`, `host.livekit.cloud`, `turn.livekit.cloud` | 实时语音通话 | ChatGPT 高级语音模式 (Advanced Voice Mode) 的 LiveKit WebRTC 租户与 TURN/SFU 中继端点（上游 v2fly/openai 收录）。 |
| `DOMAIN-KEYWORD,chatgpt-async-webps-prod` | ChatGPT Web 异步推送 | ChatGPT Web 异步 WebSocket 的 Azure WebPubSub 专有租户前缀（上游 v2fly/openai 以 regexp 收录）；前缀为厂商专有、不可能误伤，故用 KEYWORD 匹配其动态子域。 |
| `cdn.openaimerge.com`, `openaiassets.blob.core.windows.net`, `openaicom-*.azurefd.net` | 专用 CDN 与存储 | 包含 OpenAI 专属租户标识的 Microsoft Azure Front Door 及 Azure Blob 存储节点。 |
| `chat.openai.com.cdn.cloudflare.net`, `openai.com.cdn.cloudflare.net` | Cloudflare CDN 回源 | OpenAI 在 Cloudflare 上部署的专属 CNAME 回源节点（v2fly 与 MetaCubeX 标配）。 |
| `openai.qualtrics.com` | 用户调查与反馈 | OpenAI 在 Qualtrics 平台开设的专有问卷收集子域名。 |
| `o33249.ingest.sentry.io`, `o33249.ingest.us.sentry.io`, `o207216.ingest.sentry.io` | 精准崩溃上报 | OpenAI 组织在 Sentry 官方备案的专属项目接入点（**官方文档 Article 9247338 明确指定**；US 区域端点经 v2fly/openai 交叉补充）。 |
| `browser-intake-datadoghq.com`, `rum.browser-intake-datadoghq.com` | 性能与监控 | Datadog 针对 OpenAI 前端 RUM 监控的接收节点（**官方文档 Article 9247338 明确指定**）。 |
| `openai-api.arkoselabs.com`, `client-api.arkoselabs.com` | 人机验证 (Captcha) | OpenAI 登录注册与防刷安全验证所使用的专属子域名（拒绝使用泛 `arkoselabs.com`）。 |
| 23 个 `/32` IP (`4.151.200.38/32` 等) | 官方 Voice 出口 IP | **官方公布**：直接提取自官方权威地址 `https://openai.com/chatgpt-voice.json`。 |

#### 🧠 Anthropic (Claude) 规则来源

| 条目 / 规则 | 归属分类 | 详细来源与技术依据 |
| :--- | :--- | :--- |
| `anthropic.com`, `claude.ai` | 核心产品资产 | Anthropic 官方公司主页、API 基础接口端点及 Claude Web 交互主域名。 |
| `claude.com`, `clau.de`, `claude.app`, `claude.new`, `claude.site` | 官方域名与短链 | Anthropic 官方品牌顶级域名以及官方发布的短链接跳转域（上游 v2fly/anthropic 交叉验证）。 |
| `anthropic.team`, `ant.dev`, `antspace.dev`, `chatbotclaude.com`, `claudeacademy.com`, `claudestudio.com`, `claudepages.dev` | 官方品牌与生态资产 | Anthropic / Claude 官方持有或运营的品牌、团队与生态域名（上游 v2fly/anthropic 收录）。Provider 侧可见，纳入以确保只暴露代理 IP。 |
| `claude.dev` | 开发者中心 | Anthropic 面向 API 开发者与模型生态建设的官方门户域名。 |
| `claudeusercontent.com` | 渲染与用户内容 | **关键依赖**：Claude 用于展示代码预览、HTML/SVG 交互沙箱 (Artifacts) 及多模态素材的核心资产域。 |
| `claudemcpclient.com`, `claudemcpcontent.com` | 协议专有端点 | Claude Model Context Protocol (MCP) 模型上下文协议体系专用的客户端与上下文交换域名。 |
| `servd-anthropic-website.b-cdn.net`, `anthropic.com.cdn.cloudflare.net`, `anthropic.imgix.net` | 静态素材 CDN | 官方站点与前端静态资源加速端点（BunnyCDN、Cloudflare CNAME 回源、Imgix）；其中 Cloudflare 专属 CNAME 与 OpenAI 的 `*.cdn.cloudflare.net` 同类，Provider 侧可见，必须走代理。 |
| `anthropic.auth0.com` | OAuth 登录认证 | Anthropic 在 Auth0 上的专属登录租户（非泛 `auth0.com`）。登录时 Provider 侧可见客户端 IP，符合「可见即代理」原则（与 OpenAI 的 `openai-api.arkoselabs.com` 专属子域同类）。 |
| `http-intake.logs.us5.datadoghq.com` | Claude Code 遥测 (运营指标) | Claude Code CLI 直连 Anthropic API 时上报的运营指标端点（**官方文档 [Network configuration](https://code.claude.com/docs/en/network-config) 明确列出**；上游 `v2fly/anthropic` 标注为 `@telemetry`）。Provider 侧可见，必须走代理，确保只看到代理 IP。 |
| `browser-intake-us5-datadoghq.com` | Claude Code 遥测 (运营错误报告) | CLI 直连 Anthropic API 且服务端放量开启时上报的错误报告端点（**官方文档 Network configuration 明确列出**，可用 `DISABLE_ERROR_REPORTING` / `DISABLE_TELEMETRY` 关闭）。同属 Provider 侧可见通道，必须走代理。 |
| `o1158394.ingest.us.sentry.io` | Claude Code 遥测 (崩溃/错误上报) | Claude Code 实际连接的 Sentry 上报端点（上游 `v2fly/anthropic` 标注为 `@telemetry`）。收录依据是「Claude Code 会连接它、Provider 侧可见」这一事实，因此必须走代理以确保 Provider 只看到代理 IP；不以其是否为厂商专有域名作为判断标准。 |
| `IP-CIDR,160.79.104.0/21`, `IP-CIDR,153.61.208.0/20`, `IP-CIDR,153.61.224.0/22` | 官方 IPv4 网段 | **官方公布**：来源于 [Anthropic Docs: IP Addresses](https://platform.claude.com/docs/en/api/ip-addresses)。`160.79.104.0/21` 为出站段（同时覆盖入站 `/23`），`153.61.208.0/20` 为出站段、`153.61.224.0/22` 为入站段。 |
| `IP-CIDR6,2607:6bc0::/48,no-resolve` | 官方 IPv6 网段 | **官方公布**：来源同上。官方明确为 `/48`；部分第三方规则站写作 `/32` 属 AS 聚合的过宽写法，本集以官方精确网段为准。 |
| `IP-ASN,399358,no-resolve` | 官方 ASN 兜底 | Anthropic PBC 自有自治系统（多家权威数据库一致确认，含上述 IPv4/IPv6 网段）。作为域名/网段漏配时的最后一道路由兜底，确保 Provider 资产流量必走代理。 |

> **关于第三方规则站建议的泛化兜底**（未采纳）：`DOMAIN-SUFFIX,sentry.io`、`DOMAIN-KEYWORD,datadog/sentry/sift`、`geosite:category-ntp`、KYC（`withpersona.com` / `frompersona.com` / `maps.googleapis.com`）、客服 widget（`intercom.io` / `intercomcdn.com` / `cdn.usefathom.com`）等均未收录。原因：它们要么是通用第三方平台（Provider 无法从中获取用户信息，纳入会误伤全局流量、违反「隔离无关流量」），要么缺乏 Anthropic 专属标识的精准佐证，与本规则集「精准匹配 + Provider 侧可见」的核心原则冲突。遥测仍以已验证的**精确租户端点**（两个 Datadog + 一个 Sentry）覆盖，不改用泛关键词。 |

#### 🚀 Antigravity (Google / Gemini) 规则来源

| 条目 / 规则 | 归属分类 | 详细来源与技术依据 |
| :--- | :--- | :--- |
| `businessaicode.googleapis.com`, `businessaicode.us.rep.googleapis.com`, `businessaicode.eu.rep.googleapis.com`, `businessaicode.mtls.googleapis.com` | 企业调度 | [Google 官方网络清单](https://antigravity.google/docs/business/networking/)列出的全球、美国、欧洲和 mTLS 调度端点。 |
| `antigravity-hub-auto-updater-974169037036.us-central1.run.app`, `antigravity-cli-auto-updater-974169037036.us-central1.run.app` | 更新检查 | [Google 官方网络清单](https://antigravity.google/docs/business/networking/)分别列出了 App 和 CLI 的更新主机。下载文件位于共享的 `storage.googleapis.com`，域名规则无法只匹配其下的产品路径，因此该共享主机未纳入。 |
| `daily-cloudcode-pa.googleapis.com`, `cloudcode-pa.googleapis.com` | IDE 核心调度后端 | Antigravity 官方编辑器本地后台语言服务 (`language_server`) 启动参数中强制指定的云端 PA 通信后端。 |
| `antigravity-pa.googleapis.com`, `antigravity.googleapis.com`, `antigravity.google.com`, `antigravity.google` | 产品专属服务与域名 | Google 内部为 Antigravity AI 原生编辑器独立配置的服务总线、API 映射端点及 `.google` 顶级域。 |
| `antigravity-unleash.goog` | 功能灰度与分流 | Antigravity 编辑器内置功能灰度发布（基于 Unleash 系统）专用的 Google `.goog` 顶级域名。 |
| `cloudaicompanion.googleapis.com`, `geller-pa.googleapis.com`, `robinfrontend-pa.googleapis.com` | AI Companion 辅助 | Google Cloud Code / Gemini Code Assist 代码理解与补全的核心后台服务（上游 v2fly 交叉确认）。 |
| `aicode.googleapis.com`, `aida.googleapis.com` | 开发者 AI 后端 | Google 为 Cloud Code 及 Android Studio 提供的 AIDA (AI Developer Assistance) 与代码生成专有通道。 |
| `generativelanguage.googleapis.com`, `generativeai.google` | Gemini 推理 API | Google Gemini 与 PaLM 系列大语言模型官方对外 Generative Language API 的核心通信接口。 |
| `alkalicore-pa.clients6.google.com`, `geminiweb-pa.clients*.google.com`, `webchannel-alkalimakersuite-pa.clients6.google.com` | Web 通道与长连接 | Gemini 网页工作台与 MakerSuite 建立双向长连接 (WebChannel / gRPC over HTTP) 的必要端点。 |
| `aistudio.google.com`, `makersuite.google.com`, `ai.google.dev`, `ai.studio` | 官方开发者平台 | Google AI Studio（原 MakerSuite）官方控制台与 Google AI 开发者门户入口。 |
| `jules.google` | 异步 AI 编程 Agent | Google 官方推出的下一代异步软件工程 AI Agent (Jules) 平台主域名。 |
| `notebooklm.google`, `notebook.google`, `notebooklm*.googleapis.com`, `labstailwind.pa.googleapis.com` | NotebookLM 完整链路 | Google DeepMind 驱动的 AI 交互式笔记本 NotebookLM 官方 Web 域名与 Project Tailwind 专属 API。 |
| `gemini.google`, `gemini.google.com`, `gemini.gstatic.com` | 产品与静态资源 | Gemini 官方品牌域名、对话主页及专属静态资源加速域名（严格隔离于通用 `gstatic.com`）。 |
| `deepmind.google`, `deepmind.com` | 机构核心主页 | Google DeepMind 官方研究主页及模型发布门户。 |
| `oauth2.googleapis.com` | 身份认证与凭据 | Antigravity Agent 模式下进行 Google 账号 Token 刷新与鉴权交换的必要端点。 |

---

## 💡 Antigravity 常见报错与排查建议

当 Antigravity 在 Agent 执行模式下报错：
```text
agent executor error: FAILED_PRECONDITION (code 400): User location is not supported for the API use.
```

**原因分析与对策**：
1. **IP 属性问题（机房 IDC vs 住宅 ISP）**：Google 的 Agent 路径不仅检查国家代码，还会检测出口 IP 的 ASN / 机房特征。常见的主机商托管 IP（如 AWS / GCP / DigitalOcean 等大厂机房广播 IP）极易被拦截。**对策**：为 Antigravity 策略组切换原生住宅宽带或低风控小众 ISP 节点。
2. **确认网络分流命中**：打开 Clash 客户端的「连接 (Connections)」或「日志 (Logs)」面板，触发 Antigravity 提问，观察是否有 `daily-cloudcode-pa.googleapis.com` 或 `generativelanguage.googleapis.com` 连接，确认其是否准确流经你指定的 Antigravity 策略组。

---

## 🛠️ 本地构建与维护

仓库内所有规则文件均通过 Python 脚本自动构建，确保排序标准、去重无误：

```bash
# 修改 scripts/build.py 内的 RULES_DATA 后运行：
python3 scripts/build.py
```

构建脚本将自动：
- 对每类规则去重、按类型排布优先级 (`DOMAIN` → `DOMAIN-SUFFIX` → `DOMAIN-KEYWORD` → `IP-CIDR` → `IP-ASN`)
- 自动重新统计各类型条目数量及最后更新时间
- 同步生成根目录与 `rules/` 目录的单体规则与全量聚合规则

---

## 📄 License

本项目基于 [MIT License](LICENSE) 开源。欢迎 Star、Fork 或提交 PR 共同完善端点。