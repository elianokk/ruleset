# DNS 与品牌中国区分流

[返回首页](../README.md) · [来源与授权](../NOTICE.md)

从 `dl.google.com` 下载文件时，即使让国内 DNS 查询地址，下载也可能走代理。`Google DNS CN` 用来指定哪些域名交给国内解析器。下载走哪条线路，取决于客户端匹配到的分流规则和相应策略。

| 想控制什么 | 使用的规则 | 实际作用 |
| :---: | :---: | :---: |
| 谁来解析域名 | DNS Accelerate CN、Apple DNS CN、Google DNS CN | 在客户端的 DNS 设置中，将匹配的域名交给指定解析器。仅导入文件不会自动选服务器。 |
| 怎样连接解析器 | DNS CN、DNS Intl、DoH、DoT | 识别已知解析服务的域名或 IP，按客户端设置分配线路。DoH、DoT 分别通过 HTTPS、TLS 传输查询，导入端点清单不会自动开启加密。 |
| 网站走哪条线路 | Apple CN、Google CN、Microsoft CN 等 | 把中国区细则放在对应品牌前，单独指定访问线路。 |

要让上述下载直连，请将 `Google CN` 放在 `Google` 前，策略选 `DIRECT`。如需代理，给 `Google CN` 指定节点。其他 Google 服务仍按各自的规则分流。

DNS Intl 包含 DoH 和 DoT 的端点，也收录普通解析地址。[Yandex DNS](https://dns.yandex.com/) 的三个主机名同时支持 HTTPS 和 TLS。要区分协议，请在客户端指定协议和端口。

## 下载与使用

| 解析清单 | 条数 | 文件 |
| :---: | :---: | :---: |
| DNS Accelerate CN | 107,504 | [TXT](DNS%20Accelerate%20CN.txt) · [JSON](DNS%20Accelerate%20CN.json) · [MRS](DNS%20Accelerate%20CN.mrs) · [SRS](DNS%20Accelerate%20CN.srs) |
| Apple DNS CN | 161 | [TXT](Apple%20DNS%20CN.txt) · [JSON](Apple%20DNS%20CN.json) · [MRS](Apple%20DNS%20CN.mrs) · [SRS](Apple%20DNS%20CN.srs) |
| Google DNS CN | 70 | [TXT](Google%20DNS%20CN.txt) · [JSON](Google%20DNS%20CN.json) · [MRS](Google%20DNS%20CN.mrs) · [SRS](Google%20DNS%20CN.srs) |
| DNS Hijacking | 165 | [CONF](DNS%20Hijacking.conf) |

- 用 DNS Accelerate CN 指定需要国内解析的域名。Apple 和 Google 两份清单可以分开启用。如果某项服务变慢或无法访问，先停用对应的解析策略。
- TXT 使用 `+.` 域名后缀。MRS 为域名集合，JSON 和 SRS 为 sing-box 规则集。请在解析设置中引用，并选择 DNS 服务器。将整份清单指向 DIRECT 会改变业务线路。
- `DNS Hijacking.conf` 仅供 dnsmasq 处理已知异常应答。不要把里面的地址当作全局拒绝 IP。`Hijacking` 是另外的域名拦截订阅。
- `HTTPDNS` 拦截应用内置的解析服务。拦截后，应用未必会改用系统 DNS，也可能无法正常工作。请优先放行业务必需的解析域名。
- `HTTPDNS` 精确匹配 `dns.iqiyi.com` 和 `dns.weixin.qq.com.cn`，不包含它们的子域。`Business Allow` 也收录了这两个域名。按顺序匹配时，若先命中 `Business Allow`，就会按业务策略放行。要拦截这两个主机，可在放行规则前单独添加两条精确拒绝规则。

## Mihomo 设置对应关系

| 设置 | 作用 |
| :---: | :---: |
| `nameserver-policy` | 按域名选择 DNS 服务器 |
| `proxy-server-nameserver` | 解析代理节点的域名 |
| `direct-nameserver` | 指定直连出口使用的解析器 |
| `direct-nameserver-follow-policy` | 决定直连解析器是否遵循域名策略，默认关闭 |
| `respect-rules` | 决定 DNS 连接是否遵循分流规则。开启时需配置 `proxy-server-nameserver` |

[Mihomo DNS 配置](https://wiki.metacubex.one/config/dns/) · [dnsmasq-china-list 适用范围](https://github.com/felixonmars/dnsmasq-china-list)
