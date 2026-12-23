// Mihomo Profile
// Author: elianokk
// Repo: https://github.com/elianokk/ruleset
// Updated: 2026/12/23
// 如客户端能接管 DNS 设置，请关闭接管 DNS 设置

// 添加自定义域名规则
// 以下只是备忘，不会生效。实际添加位置：搜索 routing() 内的 const rules = [
// 将紧接着的 'IP-CIDR6,::/0,REJECT,no-resolve', ...domains, ...addresses, 拆成下面的写法：
//   'IP-CIDR6,::/0,REJECT,no-resolve',
//   'DOMAIN-SUFFIX,omniai.cc,DIRECT',         // omniai.cc 及子域直连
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
// nameserver-policy（按域名选 DNS）优先：15 项例外走 system（系统 DNS），LAN 和 China 走 LOCAL_DNS
// 其余直连域名用 direct-nameserver；其余代理域名用 nameserver，经「兜底策略」查询
// DOMAIN-SUFFIX 匹配根域和所有子域；DOMAIN 只匹配完整域名；DOMAIN-KEYWORD 匹配域名中的关键词

// 常用设置
const OVERSEAS = '8.8.8.8';     // 境外 DoH，经兜底。可换 1.1.1.1
const LOCAL_DNS = 'https://223.5.5.5/dns-query'; // 国内 DoH；默认用于启动解析、节点解析和直连解析
const SYSTEM_EXCEPTIONS = true;  // 仅 15 项走系统 DNS，可能明文
const LOG = 'info';              // 显示命中规则和出口，分享日志前请隐去域名与 IP
const STACK = 'mips';            // Windows 使用此栈，Apple 由客户端管理
const SNIFF = true;              // 嗅探并用识别出的域名覆盖目标
const MIXED_PORT = 7890;
const UPDATE = 86400;            // 订阅和规则共用更新周期，单位为秒

// 过滤订阅里的提示信息，不过滤正常节点名中的宽泛词
const NODE_NOISE_BODY = [
  '剩余流量', '流量剩余', '距离下次重置', '下次重置', '到期时间', '套餐到期',
  '流量重置', '已用', '过期', '余额', '官网', '官方网站', '客服', '网站', '网址',
  '订阅更新', '工单', '邮箱', '联系', '通知', '说明', '教程', '优惠', '福利', '邀请',
  'expire', 'traffic', 'reset', 'subscription'
].join('|');
const NODE_NOISE = '(?i)(?:' + NODE_NOISE_BODY + ')';
const NODE_NOISE_RE = new RegExp(NODE_NOISE_BODY, 'iu');
const mergeNoiseFilter = filter => {
  if (!filter) return NODE_NOISE;
  return String(filter) + '`' + NODE_NOISE;
};
const mergeExcludeType = value => [...new Set([
  ...(String(value || '').split('|').filter(Boolean)), ...EXCLUDE_TYPES
])].join('|');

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
  ["Apple",      "Apple",          "Apple",          "Apple-IP"],
  ["Google",     "Google",         "Google",         "Google-IP"],
  ["国际媒体",   "YouTube",        "Media Intl"],
  ["海外社交",   "Facebook",       "Social Intl",    "Social Intl-IP"],
  ["国际支付",   "PayPal",         "Payments Intl",  "Payments Intl-IP"],
  ["国际电商",   "Shopee",          "E-commerce"],
  ["海外游戏",   "Game",           "Games Intl"],
  ["加密货币",   "Bitcoin",        "Crypto"],
  ["国际银行",   "Google Wallet",  "Banks"],
  ["Ads",        "Ad Blocker",     "Ads"],
  ["Privacy",    "Privacy",        "Privacy"],
  ["pcdn",       "Total Adblock",  "pcdn"]
];

// 地区按 REGIONS 的定义顺序显示；不按策略组单独排序

// 分流规则顺序：拦截优先，其余业务组自动跟随 SERVICES 的顺序
const PRIORITY = [
  'pcdn', 'Privacy', 'Ads', 'China',
  ...SERVICES.map(([name]) => name).filter(name => !['Ads', 'Privacy', 'pcdn'].includes(name))
];
const OTHER = '兜底策略', STOP = 'REJECT', DIRECT = 'DIRECT';
const binary = name => ['Ads', 'Privacy', 'pcdn'].includes(name);
const NODE_TYPES = [
  'direct', 'reject', 'reject-drop', 'rejectdrop', 'compatible', 'pass', 'passrule',
  'rematch', 'dns', 'tailscale', 'zerotier', 'easytier'
];
const NODE_TYPE_SET = new Set(NODE_TYPES);
const EXCLUDE_TYPES = ['direct', 'reject', 'dns', 'rematch', 'tailscale', 'zerotier', 'easytier'];

// DNS
// 前七项匹配根域和一层子域，id6.me 仅匹配自身。它们只改变 DNS 出口，不改变连接分流
const EXCEPTIONS = [];
for (const domain of [
  '10099.com.cn', 'cmpassport.com', 'jegotrip.com.cn', 'icitymobile.mobi',
  'pingan.com.cn', 'cmbchina.com', 'icbc.com.cn'
]) EXCEPTIONS.push(domain, '*.' + domain);
EXCEPTIONS.push('id6.me');

// 以下域名只排除 Fake-IP，DNS 出口仍按原策略选择
const REAL_IP = [
  '+.msftconnecttest.com', '+.msftncsi.com', 'localhost.ptlogin2.qq.com',
  '+.pool.ntp.org', 'time.apple.com', 'time.windows.com',
  '+.lan', '+.local', '+.home.arpa', '+.market.xiaomi.com'
];

function dnsPolicy(useSystem) {
  const policy = {};
  for (const host of EXCEPTIONS) policy[host] = [useSystem ? 'system' : LOCAL_DNS];
  policy['rule-set:LAN'] = [LOCAL_DNS];
  policy['rule-set:China'] = [LOCAL_DNS];
  return policy;
}

function normalizeNodes(rawNodes) {
  const nodes = [], renameMap = new Map(), used = new Set();
  let filtered = 0;
  for (const raw of rawNodes) {
    if (!raw || typeof raw !== 'object') {
      filtered++;
      continue;
    }
    const original = String(raw.name || '').trim();
    if (!original || NODE_NOISE_RE.test(original) || NODE_TYPE_SET.has(String(raw.type || '').toLowerCase())) {
      filtered++;
      continue;
    }
    const base = original.replace(/[\u0000-\u001f\u007f]/g, ' ');
    let name = base, index = 2;
    while (used.has(name)) name = base + ' (' + index++ + ')';
    used.add(name);
    if (!renameMap.has(original)) renameMap.set(original, name);
    nodes.push({ ...raw, name, 'ip-version': 'ipv4' });
  }
  for (const node of nodes) {
    const dialer = node['dialer-proxy'];
    if (typeof dialer === 'string' && renameMap.has(dialer)) node['dialer-proxy'] = renameMap.get(dialer);
  }
  return { nodes, renameMap, filtered };
}

// 配置入口
// 保留订阅节点的全部连接参数和节点集合，覆写 DNS、策略组和分流规则
function main(config) {
  const source = Array.isArray(config) ? { proxies: config } : config;
  if (!source || typeof source !== 'object') throw new Error('覆写输入必须是订阅配置对象');
  const rawNodes = source.proxies || [];
  const providers = source['proxy-providers'] || {};
  if (!Array.isArray(rawNodes) || typeof providers !== 'object' || Array.isArray(providers)) {
    throw new Error('订阅格式不正确：proxies 应为数组，proxy-providers 应为对象');
  }
  const names = Object.keys(providers);
  const { nodes, renameMap, filtered } = normalizeNodes(rawNodes);
  if (!nodes.length && !names.length) {
    throw new Error('覆写输入没有可用节点：proxies=' + rawNodes.length + '，过滤提示节点=' + filtered + '，proxy-providers=' + names.length);
  }
  const profile = makeProfile(nodes, names);
  if (names.length) {
    profile['proxy-providers'] = Object.fromEntries(Object.entries(providers).map(([name, provider]) => [name, {
      ...provider,
      override: {
        ...(provider.override || {}),
        'ip-version': 'ipv4'
      },
      'exclude-filter': mergeNoiseFilter(provider['exclude-filter']),
      'exclude-type': mergeExcludeType(provider['exclude-type']),
      // 未指定集合下载出口时用直连启动，已有的下载出口照常保留
      proxy: provider.proxy || DIRECT,
      'health-check': { ...(provider['health-check'] || {}), enable: false }
    }]));
  }
  keepDependencies(source, profile, renameMap);
  if (typeof console !== 'undefined') console.log('[Mihomo Profile] 保留订阅节点=' + nodes.length + '，过滤提示节点=' + filtered + '，节点集合=' + names.length);
  return profile;
}

// 链式节点、集合下载如引用原订阅的手选组，保留必要的依赖组并隐藏
function keepDependencies(source, profile, renameMap = new Map()) {
  const originals = new Map((source['proxy-groups'] || []).map(group => [group.name, group]));
  const groups = profile['proxy-groups'];
  const groupNames = new Set(groups.map(group => group.name));
  const nodeNames = new Set((profile.proxies || []).map(node => node.name));
  const builtins = new Set([DIRECT, STOP, 'COMPATIBLE']);
  const resolve = name => renameMap.get(name) || name;
  function keep(name) {
    if (!name || groupNames.has(name) || !originals.has(name)) return;
    const sourceGroup = originals.get(name);
    const group = { ...sourceGroup, hidden: true };
    group.proxies = (sourceGroup.proxies || [])
      .map(resolve)
      .filter(ref => builtins.has(ref) || nodeNames.has(ref) || groupNames.has(ref) || originals.has(ref));
    groups.push(group);
    groupNames.add(name);
    for (const ref of group.proxies) keep(ref);
  }
  for (const node of source.proxies || []) keep(node['dialer-proxy']);
  for (const provider of Object.values(source['proxy-providers'] || {})) {
    keep(provider.proxy); keep(provider['dialer-proxy']);
    if (provider.override) keep(provider.override['dialer-proxy']);
    for (const node of provider.payload || []) keep(node['dialer-proxy']);
  }
}

function makeProfile(nodes, providerNames = []) {
  const { rules, providers } = routing();
  return {
    // 关闭内核 IPv6 和下方的 AAAA 解析。物理网卡仍可能独立走 IPv6，建议关闭网卡 IPv6 通道
    mode: 'rule', ipv6: false, 'log-level': LOG,
    'mixed-port': MIXED_PORT, 'allow-lan': false, 'bind-address': '127.0.0.1',
    'find-process-mode': 'always', // 尝试查找每条连接所属的进程
    'unified-delay': true,        // 统一不同协议的延迟测试方式
    'tcp-concurrent': true,
    'keep-alive-idle': 300, 'keep-alive-interval': 75, 'disable-keep-alive': false,
    profile: { 'store-selected': true, 'store-fake-ip': true },
    tun: {
      enable: true, stack: STACK, 'auto-route': true, 'auto-detect-interface': true,
      'strict-route': true, 'disable-icmp-forwarding': true,
      'dns-mode': 'hijack',
      'dns-hijack': ['any:53', 'tcp://any:53']  // 仅接管进入隧道的普通 DNS
    },
    sniffer: {
      enable: SNIFF, 'parse-pure-ip': true, 'override-destination': SNIFF,
      'skip-domain': ['Mijia Cloud'], // 跳过米家云服务的嗅探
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
    proxies: nodes, 'proxy-groups': makeGroups(nodes, providerNames), rules, 'rule-providers': providers
  };
}

// 分流规则
function routing() {
  const providers = {}, domains = [], addresses = [];
  const download = { type: 'http', interval: UPDATE, proxy: DIRECT };
  for (const [id, target] of [['LAN', DIRECT], ['LAN-IP', DIRECT]]) {
    const ip = id.endsWith('-IP');
    providers[id] = { ...download, behavior: ip ? 'ipcidr' : 'domain', format: 'mrs', url: ruleURL(id) };
    (ip ? addresses : domains).push('RULE-SET,' + id + ',' + target + (ip ? ',no-resolve' : ''));
  }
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
      // 兼容旧版 China 和首次下载失败。仅匹配 115 的上传主机
      if (id === 'China') {
        for (const host of ['uplb.115.com', 'up-file.115.com', 'fhnfile.oss-cn-shenzhen.aliyuncs.com']) {
          domains.push(`DOMAIN,${host},${DIRECT}`);
        }
      }
      // 策略组对应的两条规则使用同一份名单
      // 所选节点不支持 UDP 时，内核跳过第一条，第二条只拒绝本次 UDP 连接
      // 如果应用改用 TCP 重试，同一域名仍按第一条规则走原策略组
      if (!china && !binary(group)) list.push(rule(STOP));
    }
  }
  // Google 下载失败时，内置地区名单仍可用。前面的直连、具体服务和拦截规则优先
  // https://www.google.com/supported_domains 仅匹配核验过的根域及其子域
  providers['Google Regions'] = { type: 'inline', behavior: 'domain', payload: [
    '+.google.com', '+.google.ad', '+.google.ae', '+.google.com.af', '+.google.com.ag',
    '+.google.al', '+.google.am', '+.google.co.ao', '+.google.com.ar', '+.google.as',
    '+.google.at', '+.google.com.au', '+.google.az', '+.google.ba', '+.google.com.bd',
    '+.google.be', '+.google.bf', '+.google.bg', '+.google.com.bh', '+.google.bi',
    '+.google.bj', '+.google.com.bn', '+.google.com.bo', '+.google.com.br', '+.google.bs',
    '+.google.bt', '+.google.co.bw', '+.google.by', '+.google.com.bz', '+.google.ca',
    '+.google.cd', '+.google.cf', '+.google.cg', '+.google.ch', '+.google.ci',
    '+.google.co.ck', '+.google.cl', '+.google.cm', '+.google.cn', '+.google.com.co',
    '+.google.co.cr', '+.google.com.cu', '+.google.cv', '+.google.com.cy', '+.google.cz',
    '+.google.de', '+.google.dj', '+.google.dk', '+.google.dm', '+.google.com.do',
    '+.google.dz', '+.google.com.ec', '+.google.ee', '+.google.com.eg', '+.google.es',
    '+.google.com.et', '+.google.fi', '+.google.com.fj', '+.google.fm', '+.google.fr',
    '+.google.ga', '+.google.ge', '+.google.gg', '+.google.com.gh', '+.google.com.gi',
    '+.google.gl', '+.google.gm', '+.google.gr', '+.google.com.gt', '+.google.gy',
    '+.google.com.hk', '+.google.hn', '+.google.hr', '+.google.ht', '+.google.hu',
    '+.google.co.id', '+.google.ie', '+.google.co.il', '+.google.im', '+.google.co.in',
    '+.google.iq', '+.google.is', '+.google.it', '+.google.je', '+.google.com.jm',
    '+.google.jo', '+.google.co.jp', '+.google.co.ke', '+.google.com.kh', '+.google.ki',
    '+.google.kg', '+.google.co.kr', '+.google.com.kw', '+.google.kz', '+.google.la',
    '+.google.com.lb', '+.google.li', '+.google.lk', '+.google.co.ls', '+.google.lt',
    '+.google.lu', '+.google.lv', '+.google.com.ly', '+.google.co.ma', '+.google.md',
    '+.google.me', '+.google.mg', '+.google.mk', '+.google.ml', '+.google.com.mm',
    '+.google.mn', '+.google.com.mt', '+.google.mu', '+.google.mv', '+.google.mw',
    '+.google.com.mx', '+.google.com.my', '+.google.co.mz', '+.google.com.na', '+.google.com.ng',
    '+.google.com.ni', '+.google.ne', '+.google.nl', '+.google.no', '+.google.com.np',
    '+.google.nr', '+.google.nu', '+.google.co.nz', '+.google.com.om', '+.google.com.pa',
    '+.google.com.pe', '+.google.com.pg', '+.google.com.ph', '+.google.com.pk', '+.google.pl',
    '+.google.pn', '+.google.com.pr', '+.google.ps', '+.google.pt', '+.google.com.py',
    '+.google.com.qa', '+.google.ro', '+.google.ru', '+.google.rw', '+.google.com.sa',
    '+.google.com.sb', '+.google.sc', '+.google.se', '+.google.com.sg', '+.google.sh',
    '+.google.si', '+.google.sk', '+.google.com.sl', '+.google.sn', '+.google.so',
    '+.google.sm', '+.google.sr', '+.google.st', '+.google.com.sv', '+.google.td',
    '+.google.tg', '+.google.co.th', '+.google.com.tj', '+.google.tl', '+.google.tm',
    '+.google.tn', '+.google.to', '+.google.com.tr', '+.google.tt', '+.google.com.tw',
    '+.google.co.tz', '+.google.com.ua', '+.google.co.ug', '+.google.co.uk', '+.google.com.uy',
    '+.google.co.uz', '+.google.com.vc', '+.google.co.ve', '+.google.co.vi', '+.google.com.vn',
    '+.google.vu', '+.google.ws', '+.google.rs', '+.google.co.za', '+.google.co.zm',
    '+.google.co.zw', '+.google.cat'
  ] };
  domains.push('RULE-SET,Google Regions,Google', 'RULE-SET,Google Regions,' + STOP);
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
// 国际AI、Apple 等是策略组：各自选择地区手选组；地区手选组选择线路，同一地区组由引用它的策略组共用
function makeGroups(nodes, providerNames) {
  const remote = providerNames.length > 0;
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
    if (remote) regions.push(group(name, key, {
      proxies: buckets.get(name), use: providerNames, filter: '(?i)' + areaPattern(row),
      'exclude-filter': NODE_NOISE
    }));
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
    if (name === 'Apple') proxies.push(DIRECT);
    apps.push(group(name, key, { proxies, 'default-selected': first || choices[0] }));
  }

  // 所有具体线路均保留在兜底，无法识别地区的线路也可手选
  const fallback = { proxies: [STOP, ...names, ...nodes.map(node => node.name)], 'default-selected': STOP };
  if (remote) {
    fallback.use = providerNames;
    // 提示节点由 exclude-filter 排除
    fallback['exclude-filter'] = NODE_NOISE;
  }
  return [...apps, group(OTHER, 'Locator', fallback), ...regions, ...blocks,
    group('GLOBAL', 'Rules', { hidden: true, proxies: [STOP] })];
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
  const label = short ? '|(?:' + short + ')(?:[-_ ]?[0-9]+)?$' : '';
  return '^(?:[^🇦-🇿]*(?:' + flags + ')[^🇦-🇿]*$|(?!.*(?:[🇦-🇿]|→|->|⇒|↔|⇄))(?:' + location + label + '))';
}



const patterns = REGIONS.map(row => new RegExp(areaPattern(row), 'iu'));
function regionFor(name) {
  const index = patterns.findIndex(re => re.test(name));
  return index < 0 ? undefined : REGIONS[index][0];
}
