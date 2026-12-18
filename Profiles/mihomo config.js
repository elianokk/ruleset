// Mihomo Profile
// Author: elianokk
// Repo: https://github.com/elianokk/ruleset
// Updated: 2026/12/18
// 如客户端能接管 DNS 设置，请关闭接管 DNS 设置

// 添加自定义域名规则
// 以下只是备忘，不会生效。实际添加位置：搜索 routing() 内的 const rules = [
// 将紧接着的 'IP-CIDR6,::/0,REJECT,no-resolve', ...domains, ...addresses, 拆成下面的写法：
//   'IP-CIDR6,::/0,REJECT,no-resolve',
//   'DOMAIN-SUFFIX,qq.com,DIRECT',         // qq.com 及子域直连
//   'DOMAIN-SUFFIX,example.com,香港节点',     // example.com 及子域走「香港节点」组
//   'DOMAIN-SUFFIX,example.com,REJECT',       // 上一条所选节点不支持 UDP 时，拒绝该次 UDP
//   ...domains, ...addresses,
// 按需添加直连规则或成对的代理规则；换成实际域名，保留引号和行尾逗号
// rules（连接分流规则）按顺序匹配，自定义规则放在 ...domains（现有域名规则）之前才有优先权
// DIRECT（直连）无需第二条；代理后的 REJECT（拒绝）防止 UDP 落入其他规则，TCP 仍走上一条指定的组
// 「香港节点」必须存在；已展开订阅没有香港线路时该组不会生成，远程订阅中的地区组也可能为空
// 可换成「日本节点」「国际AI」「Google」「兜底策略」等已有组名；实际线路由该组当前选择决定
//
// DNS 不用跟着每条规则改：direct-nameserver（直连出口解析用的 DNS）已设为 LOCAL_DNS（223.5.5.5 DoH）
// nameserver（默认 DNS）是 OVERSEAS（默认 8.8.8.8 DoH），查询经「兜底策略」，不会自动跟随「香港节点」
// nameserver-policy（按域名选 DNS）优先：15 项例外走 system（系统 DNS），China 走 LOCAL_DNS
// 其余直连域名用 direct-nameserver；其余代理域名用 nameserver，经「兜底策略」查询
// DOMAIN-SUFFIX 匹配根域和所有子域；DOMAIN 只匹配完整域名；DOMAIN-KEYWORD 匹配域名中的关键词

// 常用设置
const OVERSEAS = '8.8.8.8';     // 境外 DoH，经兜底。可换 1.1.1.1
const LOCAL_DNS = 'https://223.5.5.5/dns-query'; // 国内 DoH；默认用于启动解析、节点解析和直连解析
const SYSTEM_EXCEPTIONS = true;  // 仅 15 项走系统 DNS，可能明文
const LOG = 'info';              // 显示命中规则和出口，分享日志前请隐去域名与 IP
const STACK = 'gvisor';          // Windows 使用 gvisor；Apple 客户端按平台运行
const SNIFF = true;              // 嗅探并用识别出的域名覆盖目标
const MIXED_PORT = 7890;
const UPDATE = 86400;            // 订阅和规则共用更新周期，单位为秒

// 图标和规则共用仓库地址。只有 Ads 使用独立来源
const ROOT = 'https://raw.githubusercontent.com/elianokk/ruleset/main/';
const ADS_URL = 'https://raw.githubusercontent.com/Cats-Team/AdRules/main/adrules-mihomo.mrs';
const icon = name => ROOT + 'icons/' + encodeURIComponent(name) + '.png';
const ruleFormat = id => id === 'pcdn' ? 'yaml' : 'mrs';
const ruleURL = id => id === 'Ads' ? ADS_URL : ROOT + 'Mihomo/' + encodeURIComponent(id) + '.' + ruleFormat(id);

// 策略组与分流顺序
// SERVICES 决定策略组面板顺序。每行依次为组名、图标、域名名单、可选的 IP 名单
const SERVICES = [
  ["国际AI",     "ChatGPT",        "AI Intl",        "AI Intl-IP"],
  ["APNs",        "Push",           "APNs",           "APNs-IP"],
  ["Apple",      "Apple",          "Apple",          "Apple-IP"],
  ["Google",     "Google",         "Google",         "Google-IP"],
  ["国际媒体",   "YouTube",        "Media Intl"],
  ["海外社交",   "Facebook",       "Social Intl",    "Social Intl-IP"],
  ["国际支付",   "PayPal",         "Payments Intl",  "Payments Intl-IP"],
  ["海外游戏",   "Game",           "Games Intl"],
  ["加密货币",   "Bitcoin",        "Crypto"],
  ["国际银行",   "Google Wallet",  "Banks"],
  ["Ads",        "Ad Blocker",     "Ads"],
  ["Privacy",    "Privacy",        "Privacy"],
  ["pcdn",       "Total Adblock",  "pcdn"]
];

// 地区按 REGIONS 的定义顺序显示；不按策略组单独排序

// PRIORITY 单独决定规则匹配顺序，拦截优先
const PRIORITY = [
  'pcdn', 'Privacy', 'Ads', 'China', '国际AI', 'APNs', '国际银行',
  '加密货币', '国际支付', '海外游戏', '海外社交', '国际媒体', 'Apple', 'Google'
];
const OTHER = '兜底策略', STOP = 'REJECT', DIRECT = 'DIRECT';
const binary = name => ['Ads', 'Privacy', 'pcdn'].includes(name);

// DNS
// 前七项匹配根域和一层子域，id6.me 仅匹配自身。它们只改变 DNS 出口，不改变连接分流
const EXCEPTIONS = [];
for (const domain of [
  '10099.com.cn', 'cmpassport.com', 'jegotrip.com.cn', 'icitymobile.mobi',
  'pingan.com.cn', 'cmbchina.com', 'icbc.com.cn'
]) EXCEPTIONS.push(domain, '*.' + domain);
EXCEPTIONS.push('id6.me');

// 联网检测、QQ 登录和校时只排除 Fake-IP
const REAL_IP = [
  '+.msftconnecttest.com', '+.msftncsi.com', 'localhost.ptlogin2.qq.com',
  '+.pool.ntp.org', 'time.apple.com', 'time.windows.com'
];

function dnsPolicy(useSystem) {
  const policy = {};
  for (const host of EXCEPTIONS) policy[host] = [useSystem ? 'system' : LOCAL_DNS];
  policy['rule-set:China'] = [LOCAL_DNS];
  return policy;
}

// 配置入口
// 只取节点，不继承原订阅的 DNS、监听器或自动选线
function main(config) {
  const source = config || {};
  let nodes = [];
  try { nodes = localNodes(source); }
  catch (error) { if (typeof console !== 'undefined') console.log(error.message); }
  if (!nodes.length) {
    const sources = Object.values(source['proxy-providers'] || {});
    const sub = sources[0];
    if (sources.length === 1 && sub && sub.type === 'http' && /^https:\/\//i.test(sub.url)) {
      return subscribe(makeProfile(nodes, true), sub);
    }
    const count = Array.isArray(source) ? source.length : Array.isArray(source.proxies) ? source.proxies.length : 0;
    if (typeof console !== 'undefined') {
      console.log(`覆写未读取到节点：proxies=${count}, proxy-providers=${sources.length}`);
    }
  }
  return makeProfile(nodes);
}

function makeProfile(nodes, remote = false) {
  const { rules, providers } = routing();
  return {
    // 关闭内核 IPv6 和下方的 AAAA 解析。Windows 网卡仍可能独立走 IPv6
    mode: 'rule', ipv6: false, 'log-level': LOG,
    'mixed-port': MIXED_PORT, 'allow-lan': false, 'bind-address': '127.0.0.1',
    'find-process-mode': 'off', 'tcp-concurrent': true,
    profile: { 'store-selected': true, 'store-fake-ip': true },
    tun: {
      enable: true, stack: STACK, 'auto-route': true, 'auto-detect-interface': true,
      'strict-route': true, 'disable-icmp-forwarding': true,
      'dns-hijack': ['any:53', 'tcp://any:53']  // 仅接管进入隧道的普通 DNS
    },
    sniffer: {
      enable: SNIFF, 'parse-pure-ip': true, 'override-destination': SNIFF,
      sniff: {
        HTTP: { ports: [80, 8080] }, TLS: { ports: [443, 8443] }, QUIC: { ports: [443] }
      }
    },
    dns: {
      enable: true, ipv6: false, 'enhanced-mode': 'fake-ip', 'fake-ip-range': '198.18.0.1/16',
      'use-hosts': false, 'use-system-hosts': false, 'prefer-h3': false, 'respect-rules': false,
      'default-nameserver': [LOCAL_DNS], 'proxy-server-nameserver': [LOCAL_DNS],
      nameserver: [`https://${OVERSEAS}/dns-query#${OTHER}`],
      // 直连连接需要把域名解析成真实 IP 时，默认使用国内 DoH
      'direct-nameserver': [LOCAL_DNS],
      // 直连解析继续读取 nameserver-policy：15 项例外走 system，China 走 LOCAL_DNS，未命中时回落到本项
      'direct-nameserver-follow-policy': true,
      'nameserver-policy': dnsPolicy(SYSTEM_EXCEPTIONS),
      'fake-ip-filter': [...EXCEPTIONS, ...REAL_IP]
    },
    proxies: nodes, 'proxy-groups': makeGroups(nodes, remote), rules, 'rule-providers': providers
  };
}

// 分流规则
function routing() {
  const providers = {}, domains = [], addresses = [];
  const download = { type: 'http', interval: UPDATE, proxy: OTHER };
  for (const group of PRIORITY) {
    const china = group === 'China';
    const ids = china ? ['China', 'China-IP'] : SERVICES.find(row => row[0] === group).slice(2);
    for (const id of ids) {
      const ip = id.endsWith('-IP');
      const behavior = ip ? 'ipcidr' : id === 'pcdn' ? 'classical' : 'domain';
      providers[id] = { ...download, behavior, format: ruleFormat(id), url: ruleURL(id) };
      // 先匹配域名，再匹配已知的目标 IP
      const list = ip ? addresses : domains;
      const rule = target => `RULE-SET,${id},${target}${ip ? ',no-resolve' : ''}`;
      list.push(rule(china ? DIRECT : group));
      // 策略组对应的两条规则使用同一份名单
      // 所选节点不支持 UDP 时，内核跳过第一条，第二条只拒绝本次 UDP 连接
      // 如果应用改用 TCP 重试，同一域名仍按第一条规则走原策略组
      if (!china && !binary(group)) list.push(rule(STOP));
    }
  }
  const rules = [
    // 仅能拒绝已进入内核、且目标仍为 IPv6 地址的连接
    'IP-CIDR6,::/0,REJECT,no-resolve', ...domains, ...addresses,
    // 未命中上方规则的 TCP 和 UDP 连接都走「兜底策略」
    `NETWORK,TCP,${OTHER}`, `NETWORK,UDP,${OTHER}`,
    // 兜底节点不支持 UDP 时，内核会跳过上一条规则
    // 此时 MATCH 拒绝本次 UDP 连接，避免回退到直连
    'MATCH,REJECT'
  ];
  return { providers, rules };
}

// 手选组
// 国际AI、APNs 等是策略组：各自选择地区手选组；地区手选组选择线路，同一地区组由引用它的策略组共用
function makeGroups(nodes, remote, message) {
  const group = (name, key, options) => ({
    name, type: 'select', 'empty-fallback': STOP, icon: icon(key), ...options
  });
  // 每条可用线路都进兜底。仅把识别出地区的线路再放入相应地区组
  const buckets = new Map(REGIONS.map(([name]) => [name, []]));
  let first;
  for (const node of nodes) {
    const name = regionFor(node.name);
    if (!name) continue;
    if (!first) first = name;
    buckets.get(name).push(node.name);
  }
  const regions = [];
  for (const row of REGIONS) {
    const [name, key] = row;
    if (remote) regions.push(group(name, key, { use: ['订阅'], filter: areaFilter(row) }));
    else if (buckets.get(name).length) regions.push(group(name, key, { proxies: buckets.get(name) }));
  }
  const names = regions.map(g => g.name);
  // 如果整份订阅都无法识别地区，策略组仍可经兜底选线。空订阅由兜底拒绝
  const choices = names.length ? names : [OTHER];
  const apps = [], blocks = [];
  for (const [name, key] of SERVICES) {
    if (binary(name)) {
      blocks.push(group(name, key, { proxies: [STOP, DIRECT] }));
      continue;
    }
    const proxies = choices.slice();
    if (name === 'Apple' || name === 'APNs') proxies.push(DIRECT);
    apps.push(group(name, key, { proxies, 'default-selected': first || choices[0] }));
  }

  // 已展开的订阅先列地区，再列所有线路。远程订阅先列线路，避免首个地区为空卡住规则下载
  const fallback = remote
    ? { proxies: names, use: ['订阅'], filter: '^线路 · ' }
    : { proxies: nodes.length ? [...names, ...nodes.map(n => n.name)] : [STOP],
        'default-selected': nodes.length ? nodes[0].name : STOP };
  return [...apps, group(OTHER, 'Locator', fallback), ...regions, ...blocks,
    group('GLOBAL', 'Rules', { hidden: true, proxies: [STOP] })];
}

// 仅有远程节点集合时，让客户端拉取节点
function combinePattern(existing, required) {
  const patterns = [existing, required].filter(value => typeof value === 'string' && value);
  const insensitive = patterns.some(value => value.startsWith('(?i)'));
  const body = patterns.map(value => value.replace(/^\(\?i\)/, '')).map(value => `(?:${value})`).join('|');
  return (insensitive ? '(?i)' : '') + body;
}

function subscribe(profile, source) {
  const url = source.url;
  const host = url.split('/')[2].split('@').pop().split(':')[0].toLowerCase().replace(/\.$/, '');
  const listed = EXCEPTIONS.includes(host) || EXCEPTIONS.includes('*.' + host.slice(host.indexOf('.') + 1));
  if (!listed && /^[a-z0-9.-]+$/.test(host) && !/^[0-9.]+$/.test(host)) {
    profile.dns['nameserver-policy'][host] = [LOCAL_DNS];
  }
  profile['proxy-providers'] = {
    订阅: {
      ...source,
      type: 'http', url, interval: source.interval || UPDATE, proxy: DIRECT, 'health-check': { enable: false },
      override: { ...(source.override || {}), 'additional-prefix': '线路 · ', 'ip-version': 'ipv4', 'skip-cert-verify': false },
      'exclude-filter': combinePattern(source['exclude-filter'], NOTICE),
      'exclude-type': combinePattern(source['exclude-type'], 'direct|reject|reject-drop|rejectdrop|compatible|pass|passrule|rematch|dns|tailscale|zerotier|easytier')
    }
  };
  delete profile['proxy-providers'].订阅['dialer-proxy'];
  return profile;
}

// 节点筛选
// 跳过套餐提示、链式节点、纯 IPv6 和关闭证书校验的节点
const NOTICE = '剩余流量|流量剩余|到期时间|下次重置|流量重置|套餐到期|官方网站|订阅更新|官网地址|^(?:expire[ds]?|traffic|剩余|到期|官网|套餐)\\s*[：: ]';
function localNodes(config) {
  const raw = Array.isArray(config) ? config : config.proxies;
  const entries = Array.isArray(raw) ? raw.slice() : [];
  const providers = config['proxy-providers'] || {};
  for (const key of Object.keys(providers)) {
    const p = providers[key];
    if (!p || p.type !== 'inline' || !Array.isArray(p.payload)) continue;
    if (p.override || p['dialer-proxy'] || p.filter || p['exclude-filter'] || p['exclude-type']) continue;
    for (const node of p.payload) entries.push(node);
  }

  const used = new Set(), nodes = [];
  const notice = new RegExp(NOTICE, 'i');
  const types = ('ss ssr socks5 http vmess vless snell trojan hysteria hysteria2 tuic mieru ' +
    'anytls ssh sudoku masque trusttunnel shadowquic gost-relay wireguard openvpn').split(' ');
  for (const p of entries) {
    if (!p || typeof p.name !== 'string' || !p.name.trim() || notice.test(p.name)) continue;
    if (!types.includes(p.type) || (!p.port && !p.ports)) continue;
    if (p['dialer-proxy'] || p['x-clash-internal'] || p['interface-name'] || p['routing-mark']) continue;
    if (typeof p.server !== 'string' || !p.server.trim() || p.server.includes(':') || p['ip-version'] === 'ipv6') continue;
    if (p.type === 'wireguard' && (p.ipv6 || p.peers || p['remote-dns-resolve'])) continue;
    if (/^(true|yes|1|on)$/i.test(String(p['skip-cert-verify']))) continue;

    // 统一前缀，防止节点与策略组重名
    const baseName = '线路 · ' + p.name.trim().replace(/^线路 · /, '').replace(/[\u0000-\u001f\u007f]/g, ' ');
    let name = baseName, duplicate = 2;
    while (used.has(name)) name = `${baseName} (${duplicate++})`;
    used.add(name);
    nodes.push(Object.assign(Object.create(null), p, {
      name, 'ip-version': 'ipv4', 'skip-cert-verify': false
    }));
  }
  return nodes;
}
// 地区识别
// 旗帜优先。多面旗帜和无旗中转名仅在兜底中列出，避免把入口当成出口
const REGIONS = [
  ["香港节点", "HK", "HK", "香港|港岛|港島|深港|广港|Hong[ _-]?Kong", "HKG"],
  ["澳门节点", "MAC", "MO", "澳门|澳門|Macau|Macao", "MFM"],
  ["台湾节点", "CHN", "TW", "台湾|臺灣|台灣|台北|臺北|新北|高雄|Taiwan|Taipei", "TPE|KHH"],
  ["日本节点", "JP", "JP", "日本|东京|東京|大阪|埼玉|川日|沪日|Japan|Tokyo|Osaka", "JPN|NRT|HND|KIX|TYO"],
  ["韩国节点", "KOR", "KR", "韩国|韓國|南韩|首尔|首爾|Korea|Seoul", "KOR|ICN|SEL"],
  ["新加坡节点", "SG", "SG", "新加坡|狮城|獅城|深新|Singapore", "SGP|SIN"],
  ["美国节点", "USA",
    "US",
    "美国|美國|洛杉矶|洛杉磯|西雅图|圣何塞|纽约|紐約|达拉斯|芝加哥|硅谷|旧金山|美西|美东|United[ _-]?States|" +
    "Los Angeles|Seattle|San Jose|New York|San Francisco",
    "USA|LAX|SJC|SEA|NYC|JFK|SFO|IAD|DFW|ORD"],
  ["亚洲节点", "Asia",
    "CN IN AE TR TH ID MY PH VN PK IL KZ KH NP SA IR IQ SY LB JO OM YE " +
    "QA BH KW BD LK MV MM LA BN TL MN UZ TM KG TJ AF BT CY GE AM AZ PS",
    "中国大陆|中国内地|印度|阿联酋|迪拜|土耳其|泰国|泰國|印度尼西亚|印尼|马来|馬來|菲律宾|菲律賓|越南|巴基斯坦|以色列|哈萨克|" +
    "柬埔寨|尼泊尔|沙特|孟加拉|斯里兰卡|曼谷|雅加达|吉隆坡|马尼拉|孟买|河内|缅甸|蒙古|亚洲|亞洲|India|Dubai|Turkey|" +
    "Thailand|Indonesia|Malaysia|Philippines|Vietnam|Bangkok|Mumbai|Jakarta|" +
    "Manila|Israel|Asia",
    "IND|UAE|THA|MYS|VNM|IDN|PHL|BKK|KUL|MNL|DXB|BOM"],
  ["欧洲节点", "Europe",
    "GB FR DE NL RU IT CH SE ES PT PL IE AT FI DK IS NO UA BE LU MC AD " +
    "LI SM VA MT GR BG RO HU CZ SK SI HR BA ME RS MK AL EE LV LT BY MD " +
    "XK GG IM JE GI FO",
    "英国|英國|伦敦|德国|德國|法兰克福|法国|法國|巴黎|荷兰|荷蘭|阿姆斯特丹|俄罗斯|俄羅斯|莫斯科|意大利|義大利|瑞士|瑞典|" +
    "西班牙|葡萄牙|波兰|波蘭|爱尔兰|爱沙尼亚|奥地利|芬兰|丹麦|冰岛|挪威|乌克兰|比利时|卢森堡|捷克|匈牙利|罗马尼亚|欧洲|" +
    "歐洲|United Kingdom|Britain|England|London|Germany|Frankfurt|France|" +
    "Paris|Netherlands|Amsterdam|Russia|Moscow|Italy|Switzerland|Sweden|" +
    "Spain|Poland|Finland|Norway|Iceland|Europe",
    "UK|GBR|DEU|FRA|NLD|RUS|LHR|LON|AMS|CDG|MUC|HEL|WAW|ZRH|SVO"],
  ["美洲节点", "Americas",
    "CA BR AR MX CL CO PE VE EC BO PY UY GY SR GF BZ GT HN SV NI CR PA " +
    "CU HT DO JM TT BB BS AG DM GD KN LC VC AW BM PR GL KY CW VI VG TC " +
    "MQ GP BQ SX BL MF AI MS PM",
    "加拿大|多伦多|温哥华|溫哥華|蒙特利尔|巴西|圣保罗|阿根廷|墨西哥|智利|哥伦比亚|秘鲁|委内瑞拉|巴拿马|哥斯达黎加|美洲|Canada|" +
    "Toronto|Vancouver|Montreal|Brazil|Argentina|Mexico|Chile|Colombia|" +
    "Peru|Americas",
    "CAN|BRA|MEX|ARG|YYZ|YVR|YUL|GRU"],
  ["大洋洲节点", "Oceania",
    "AU NZ PG SB VU FJ PW FM MH KI WS NR TV TO NU CK GU NC PF AS MP TK " +
    "WF NF",
    "澳大利亚|澳大利亞|澳洲|新西兰|紐西蘭|新西蘭|悉尼|雪梨|墨尔本|墨爾本|奥克兰|奧克蘭|斐济|关岛|大洋洲|Australia|" +
    "Sydney|Melbourne|New Zealand|Auckland|Oceania|Guam",
    "AUS|NZL|SYD|MEL|AKL"],
  ["非洲节点", "Africa",
    "ZA EG NG MA DZ TN LY SD ET KE TZ UG AO MZ MG CM CI GH SN ML BF NE " +
    "TD MR GN BJ TG GA GQ CF CG CD RW BI ER DJ SO ZM ZW MW BW NA SZ LS " +
    "GM SL LR GW CV ST SC KM MU SS EH YT RE SH",
    "南非|埃及|尼日利亚|摩洛哥|肯尼亚|开罗|约翰内斯堡|毛里求斯|非洲|Africa|Egypt|Kenya|Nigeria|Morocco|" +
    "Cairo|Johannesburg",
    "ZAF|EGY|NGA|KEN|JNB|CPT|CAI"]
];

function flag(iso) {
  return iso.split('').map(c => String.fromCharCode(0xd83c, 0xdde6 + c.charCodeAt(0) - 65)).join('');
}

// 五大洲只接受独立出现的常用短名，例如 DE01。SS、AI、AS、CN2 等不作地区依据
const SHORT_NAMES = {
  Asia: 'TH|MY|PH|VN|AE|TR', Europe: 'DE|GB|UK|FR|NL|RU|CH|ES|PL|FI|SE',
  Americas: 'CA|BR|MX|AR', Oceania: 'AU|NZ', Africa: 'ZA|EG|NG|KE'
};

function areaPattern(row) {
  const [, key, codes, places, airport] = row;
  const flags = codes.split(' ').map(flag).join('|');
  const short = SHORT_NAMES[key];
  const token = short ? airport : codes + '|' + airport;
  const location = '.*(?:' + places + '|(?:^|[^a-z0-9])(?:' + token + ')(?![a-z]))';
  const label = short ? '|(?:线路 · )?(?:' + short + ')(?:[-_ ]?[0-9]+)?$' : '';
  return '^(?:[^🇦-🇿]*(?:' + flags + ')[^🇦-🇿]*$|(?!.*(?:[🇦-🇿]|→|->|⇒|↔|⇄))(?:' + location + label + '))';
}

// 节点集合的 filter 由 Mihomo 正则引擎处理，不支持 JavaScript 的前瞻断言
function areaFilter(row) {
  const [, key, codes, places, airport] = row;
  const flags = codes.split(' ').map(flag).join('|');
  const short = SHORT_NAMES[key];
  const tokens = (short ? airport : codes + ' ' + airport).trim().split(/\s+/).join('|');
  const alternatives = [flags, places, `(^|[^a-z0-9])(${tokens})([^a-z0-9]|$)`];
  if (short) alternatives.push(`^(线路 · )?(${short})([-_ ]?[0-9]+)?$`);
  return '(?i)(' + alternatives.join('|') + ')';
}

const patterns = REGIONS.map(row => new RegExp(areaPattern(row), 'iu'));
function regionFor(name) {
  const index = patterns.findIndex(re => re.test(name));
  return index < 0 ? undefined : REGIONS[index][0];
}
