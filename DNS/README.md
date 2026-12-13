# DNS 与品牌中国区分流

[返回首页](../README.md) · [完整规则索引](../CATALOG.md) · [来源与授权](../NOTICE.md)

DNS 把域名查成 IP 地址。选择哪台服务器来查、怎样连接这台服务器、查到地址后怎样访问网站，分别由三处配置决定。

| 想控制什么 | 使用的规则 | 实际作用 |
| :---: | :---: | :---: |
| 网站交给谁解析 | DNS Accelerate CN、Apple DNS CN、Google DNS CN | 在客户端的 DNS 设置中，将匹配的域名交给指定解析器。仅导入文件不会自动选服务器。 |
| 怎样连接解析器 | DNS CN、DNS Intl、DoH、DoT | 识别已知解析服务的域名或 IP，按客户端设置分配线路。DoH、DoT 分别通过 HTTPS、TLS 传输查询，导入端点清单不会自动开启加密。 |
| 网站走哪条线路 | Apple CN、Google CN、Microsoft CN 等 | 在普通分流中放在对应品牌之前，优先选择中国区业务线路。 |

DNS Intl 与 DoH 当前提供相同的域名和 IP。DoT 也会使用其中部分域名和相同的公共解析地址。按线路匹配时任选所需端点清单。要区分协议，请在客户端配置解析协议和端口。

例如下载 `dl.google.com` 上的文件，`Google DNS CN` 可以让国内解析器查询地址。`Google CN` 放在 `Google` 前面并选直连时，下载走直连。给 `Google CN` 换一个节点，下载线路也随之改变。其余 Google 服务继续按各自匹配的规则走。

## 下载与使用

| 解析清单 | 条数 | 文件 |
| :---: | :---: | :---: |
| DNS Accelerate CN | 107,729 | [TXT](DNS%20Accelerate%20CN.txt) · [JSON](DNS%20Accelerate%20CN.json) · [MRS](DNS%20Accelerate%20CN.mrs) · [SRS](DNS%20Accelerate%20CN.srs) |
| Apple DNS CN | 161 | [TXT](Apple%20DNS%20CN.txt) · [JSON](Apple%20DNS%20CN.json) · [MRS](Apple%20DNS%20CN.mrs) · [SRS](Apple%20DNS%20CN.srs) |
| Google DNS CN | 70 | [TXT](Google%20DNS%20CN.txt) · [JSON](Google%20DNS%20CN.json) · [MRS](Google%20DNS%20CN.mrs) · [SRS](Google%20DNS%20CN.srs) |
| DNS Hijacking | 165 | [CONF](DNS%20Hijacking.conf) |

- 通用清单适合按域名指定国内解析。Apple 和 Google 两份可以单独启用，部分网络下可能更慢或无法访问，可单独撤掉对应的解析策略。
- TXT 使用 `+.` 域名后缀。MRS 为域名集合，JSON 和 SRS 为 sing-box 规则集。请在解析设置中引用，并选择 DNS 服务器。将整份清单指向 DIRECT 会改变业务线路。
- `DNS Hijacking.conf` 仅供 dnsmasq 处理已知异常应答。不要把里面的地址当作全局拒绝 IP。`Hijacking` 是另外的域名拦截订阅。
- `HTTPDNS` 是应用自带解析服务的拦截订阅。它可能影响依赖该服务的应用，且无法保证应用改用系统 DNS。业务必需的解析域名优先放行。

## Mihomo 设置对应关系

`nameserver-policy` 决定哪些域名由哪个服务器解析。`proxy-server-nameserver` 专门解析代理节点的域名。`direct-nameserver` 用于直连出口。如果已配置它，需检查 `direct-nameserver-follow-policy` 是否开启，默认不跟随域名策略。`respect-rules` 决定 DNS 连接是否遵循分流规则，启用时需配置 `proxy-server-nameserver`。

[Mihomo DNS 配置](https://wiki.metacubex.one/config/dns/) · [dnsmasq-china-list 适用范围](https://github.com/felixonmars/dnsmasq-china-list)
