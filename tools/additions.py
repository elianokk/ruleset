"""Additional reviewed platform selectors. These select existing source facts only."""
EXTRA = {
 'AI Intl': [
 ('Z.ai', (), ('z.ai',), 'all'),
  ('Apple Intelligence', ('apple-intelligence',), (), 'intl'),
 ('Coze Intl', (), ('coze.com',), 'expat'),
 ('Trae Intl', (), ('trae.ai',), 'expat'),
 ('MarsCode Intl', (), ('marscode.com',), 'expat'),
 ('Dola', ('dola',), (), 'expat'),
 ('Kimi Intl', (), ('kimi.ai','moonshot.ai'), 'intl'),
 ('Qwen Intl', (), ('qwen.ai','qwenlm.ai'), 'intl'),
 ('MiniMax Intl', (), ('minimax.io',), 'intl'),
 ('Manus', ('manus',), (), 'intl'),
 ('YouMind', ('youmind',), (), 'intl'),
 ('JetBrains AI', ('jetbrains-ai',), (), 'intl'),
 ('LivePerson', ('liveperson',), (), 'intl'),
 ('CodeRabbit', (), ('coderabbit.ai','coderabbit.gallery.vsassets.io'), 'intl'),
 ('DeepWiki', (), ('deepwiki.com','deepwiki.org'), 'intl'),
 ('Jasper', (), ('jasper.ai','clipdrop.co'), 'intl'),
 ('Dify Intl', (), ('dify.ai',), 'intl'),
 ('Ollama', (), ('ollama.com',), 'intl'),
 ('OpenCode', (), ('opencode.ai',), 'intl'),
 ('Qoder', (), ('qoder.com',), 'intl'),
 ('Cloudflare AI Gateway', (), ('gateway.ai.cloudflare.com',), 'intl'),
 ],
  'E-commerce': [
   ('AliExpress', (), ('aliexpress.com','aliexpress-media.com'), 'all'),
   ('Lazada', (), ('lazada.com',), 'all'),
  ],
 'Games Intl': [
 ('HoYoverse', ('hoyoverse',), (), 'intl'),
 ('GRYPHLINE', ('hypergryph',), (), 'expat'),
 ('Kuro Games Intl', ('kurogames',), (), 'expat'),
 ('Tencent Games Intl', (), ('tencentgames.com','levelinfinite.com','nikke-en.com'), 'expat'),
 ('NetEase Games Intl', (), ('easebar.com',), 'expat'),
 ('TapTap Intl', (), ('taptap.io',), 'expat'),
 ('Activision', ('activision',), (), 'intl'),
 ('King Games', (), ('king.com','candycrush.com'), 'intl'),
 ],
 'News Intl': [
 ('Asahi Shimbun', ('asahi',), (), 'intl'),
 ('Mainichi Shimbun', ('mainichi',), (), 'intl'),
 ('Sankei', ('sankei',), (), 'intl'),
 ('Yomiuri Shimbun', ('yomiuri',), (), 'intl'),
 ('HuffPost', ('huffpost',), (), 'intl'),
 ('Liberty Times', ('ltn',), (), 'intl'),
 ('United Daily News', ('udn',), (), 'intl'),
 ('Initium Media', ('theinitium',), (), 'intl'),
 ('VOA', ('voanews',), (), 'intl'),
 ('RFE RL', ('rferl',), (), 'intl'),
 ('Zaobao', ('zaobao',), (), 'intl'),
 ('Hong Kong Free Press', (), ('hongkongfp.com',), 'intl'),
 ('Radio Free Asia', (), ('rfa.org',), 'intl'),
 ],
 'Media Intl': [
 ('Twitch', ('twitch',), (), 'intl'),
 ('iQIYI Intl', (), ('iq.com',), 'expat'),
 ('WeTV', (), ('wetv.vip','wetvinfo.com','wetv.qq.com'), 'expat'),
 ('Youku Intl', ('youku',), (), 'expat'),
 ('JOOX', (), ('joox.com',), 'intl'),
 ('AMC', ('amc',), (), 'intl'),
 ('CatchPlay', ('catchplay',), (), 'intl'),
 ('DAZN', ('dazn',), (), 'intl'),
 ('Hami Video', ('hamivideo',), (), 'intl'),
 ('Pluto TV', ('plutotv',), (), 'intl'),
 ('Radiko', ('radiko',), (), 'intl'),
 ('Roku', ('roku',), (), 'intl'),
 ('Sling', ('sling',), (), 'intl'),
 ],
 'Social Intl': [
 ('Lark Intl', (), ('larksuite.com','larksuitecdn.com','larksuiteimg.com','larkvc.com'), 'all'),
 ('Rednote Intl', ('xiaohongshu',), (), 'expat'),
 ('Weibo Intl', ('sina',), (), 'expat'),
 ('Clubhouse', ('clubhouse',), (), 'intl'),
 ('Keybase', ('keybase',), (), 'intl'),
 ('Slack', ('slack',), (), 'intl'),
 ('TeamSpeak', ('teamspeak',), (), 'intl'),
 ('Misskey', ('misskey',), (), 'intl'),
 ('Mixi', ('mixi',), (), 'intl'),
 ],
 'Payments Intl': [
 ('Alipay Macau', (), ('alipaymo.com',), 'expat'),
 ('RedotPay', ('redotpay',), (), 'intl'),
 ],
 'Crypto': [
 ('TON Network', (), ('ton.org','toncenter.com'), 'intl'),
 ('Ethereum', ('ethereum',), (), 'intl'),
 ('Bitcoin', (), ('bitcoin.org','bitcoincore.org'), 'intl'),
 ('Safepal', ('safepal',), (), 'intl'),
 ('Base Network', (), ('base.org',), 'intl'),
 ],
 'Banks': [
 ('ICBC Intl', ('icbc',), (), 'expat'),
 ('CITIC Bank International', (), ('cncbinternational.com',), 'expat'),
 ('CCB Seoul', (), ('ccbseoul.com',), 'expat'),
 ('CMB Wing Lung', (), ('cmbwinglungbank.com',), 'expat'),
 ]
}
# Game platforms and service-specific communities from the direct game category, excluding
# the generic category itself and unresolved repackage/mirror services.
GAME_TAGS = {
 'bluearchive':'Blue Archive','bohemia':'Bohemia Interactive','cygames':'Cygames',
 'embark':'Embark','escapefromtarkov':'Escape from Tarkov','gamesplanet':'Gamesplanet',
 'garena':'Garena','lowiro':'Lowiro','nexon':'Nexon','nikke':'NIKKE',
 'osu':'osu','pandanet':'Pandanet','pinkcore':'Pinkcore','projectmoon':'Project Moon',
 'projectsekai':'Project Sekai','pubg':'PUBG','purikonejp':'Princess Connect Japan',
 'snk':'SNK','steaminventoryhelper':'Steam Inventory Helper','vrchat':'VRChat',
 'wbgames':'WB Games','ynoproject':'YNOproject','yostar':'Yostar Intl',
}
NATIVE_NAMES = {
 'bilibili':'Bilibili','bytedance':'ByteDance','tencent':'Tencent',
 'tencent-games':'Tencent Games','tencent-tme':'Tencent Music',
 'netease':'NetEase','iqiyi':'iQIYI','alibaba':'Alibaba',
 'jd':'JD','baidu':'Baidu','sina':'Sina','douyin':'Douyin',
 'kuaishou':'Kuaishou','xiaohongshu':'Xiaohongshu','zhihu':'Zhihu','douban':'Douban',
 'pinduoduo':'Pinduoduo','meituan':'Meituan','eleme':'Eleme','youku':'Youku',
 'alipay':'Alipay','didi':'DiDi','ctrip':'Ctrip','huawei':'Huawei',
 'xiaomi':'Xiaomi','oppo':'OPPO','vivo':'Vivo',
 'boc':'Bank of China','icbc':'ICBC','ccb':'China Construction Bank',
 'cmb':'China Merchants Bank','citic':'CITIC Bank','deepseek':'DeepSeek',
 'doubao':'Doubao','sf-express':'SF Express','chinapost':'China Post',
 'mihoyo-cn':'miHoYo','qcloud':'Tencent Cloud','huaweicloud':'Huawei Cloud',
 'aliyun':'Aliyun','alibabacloud':'Alibaba Cloud','lark':'Feishu',
 'feishu':'Feishu','trae':'Trae','taptap':'TapTap','kurogames':'Kuro Games',
 'hypergryph':'Hypergryph','volcengine':'Volcengine','hunantv':'Mango TV',
 'qingtingfm':'QingtingFM','unionpay':'UnionPay','wps':'WPS',
}

# Parent subscriptions collect the independently routable product bundles.
# These memberships preserve regional routing in China-Native/Foreign Direct.
DOMESTIC_BRAND_MEMBERS = {
 'Baidu': ('iQIYI',),
 'Weibo': ('Weibo CDN',),
 'DiDi': ('DiDi Global',),
 'Tencent': ('WeChat',),
}

# Merge source technical-component labels into their platform fine rule.
MERGE_NATIVE = {
 'bilibili-cdn':'bilibili','bilibili-game':'bilibili','huawei-dev':'huawei',
 'tencent-dev':'tencent','lark-global':'lark','xiaomi-ai':'xiaomi','xiaomi-iot':'xiaomi',
}
# Explicit domestic AI fine rules supported by the locked category-ai-cn snapshot and
# checked product/brand evidence. Selection is intersected with that source category.
DOMESTIC_AI = {
 'Zhipu':['bigmodel.cn','chatglm.cn','zhipuai.cn'],
 'SenseNova':['sensenova.cn'],
 'SenseCore':['sensecore.cn'],
 'SenseFoundry':['sensefoundry.cn'],
 'SenseAvatar':['senseavatar.com'],
 'SenseTime':['sensetime.com'],
 'LibLib AI':['liblib.art','liblib.cloud','liblib.tv'],
 'RWKV':['rwkv.cn','rwkv.com'],
 'TapNow AI':['tapnow.top'],
 'Qwen':['qianwen.aliyun.com','qianwen.com','qianwenai.com','tongyi.aliyun.com','tongyi.com'],
 'Ant Afu':['antafu.com','antaq.com'],
 'Happy Horse':['aorizon.cn','happyhorse.cn','happyshrimp.cn','sleeplesshorizon.cn'],
 'Baidu Wenxin':['wenxin.baidu.com'],
 'Baidu DuMate':['dumate.cn'],
 'Baidu Miaoda':['miaoda.cn'],
 'MCP World':['mcpworld.com'],
 'Tiangong AI':['tiangong.cn'],
 'Kimi':['kimi.com','moonshot.cn'],
 'iFlytek Spark':['xinghuo.xfyun.cn'],
 'MiniMax':['hailuoai.com','minimaxi.com','xingyeai.com'],
 'Chatterfly':['chatterfly.cn','chatterfly.tencent.com','chatterflycdn.com'],
 'WorkBuddy':['codebuddy.cn','workbuddy.cn','workbuddy.host'],
 'Tencent Hunyuan':['hunyuan.tencent.com'],
 'Tencent Yuanbao':['yuanbao.tencent.com'],
 'Tencent Yuanqi':['yuanqi.tencent.com'],
 'Baichuan':['baichuan-ai.com','nia-teams.com'],
 'Quark CueMe':['cueme.cn','cueme-api.quark.cn'],
 '360 Nami AI':['n.cn','namiso.com','ai.zhaomi.cn'],
 'Miaoyan AI':['miaoyanai.com'],
 'Baidu Faxingbao':['faxingbao.com'],
 'Kling AI':['kechuangai.com','kling-ai.com','klingai.com'],
 'MetaLaw':['meta.law'],
 'Metaso':['metaso.cn'],
 'Xiezuocat':['xiezuocat.com'],
 'DUI AI':['aispeech.com','dui.ai','duiopen.com'],
 'ClawHub Mirror':['clawhub-mirror.com'],
 'Tencent SkillHub':['skillhub.cn'],
 'SafeSkill':['safeskill.cn'],
 'Zhihe AI':['zhiexa.com'],
 'LinkA2A':['linka2a.net'],
 'Yazui AI':['yzsgo.com'],
 'Shunjing AI':['shunjing.xin'],
 'Kakaxing AI':['kakaxing.com'],
 'Favonis':['favonis.cloud','favonis.com','favonis.space'],
 'ShiZai AI':['ai-indeed.com'],
}

# Keep mainland Zchat separate from the international Z.ai service.
GLOBAL_AI_ROOTS = ['z.ai']

# Upstream geolocation files occasionally place overseas services in a
# mainland company file. Keep those services available through their own
# purpose subscription, but never let them widen China-Native or China.
DOMESTIC_OVERSEAS_ROOTS = {
 'alibaba': ('aliexpress.com', 'aliexpress-media.com', 'lazada.com'),
 'bytedance': ('tiktok.com', 'tiktokv.com', 'byteoversea.com'),
 'baidu': ('iq.com',),
 'didi': ('didiglobal.com',),
}

# These are shared cloud namespaces. A bare parent is not a Tencent, Baidu,
# Alibaba or AI service; specifically reviewed child hosts remain eligible.
SHARED_CLOUD_ROOTS = {
 'aliyuncs.com', 'baidubce.com', 'bcebos.com',
 'qcloud.com', 'myqcloud.com', 'my-qcloud.com', 'tencentcloudapi.com',
 # JD Cloud publishes several infrastructure namespaces beside jdcloud.com.
 # They are service-provider domains, but their child hostnames can carry
 # customer tenants and must not be treated as JD retail traffic.
 'isvjcloud.com', 'jcloud-cache.com', 'jcloud-cache.net', 'jcloud-cdn.com',
 'jcloud-live.com', 'jcloud-oss.com', 'jcloud.com', 'jcloudcache.com',
 'jcloudcache.net', 'jcloudcs.com', 'jclouddn.com', 'jclouddns.com',
 'jclouddns.net', 'jcloudec.com', 'jcloudedge.com', 'jcloudedge.net',
 'jcloudgslb.com', 'jcloudgslb.net', 'jcloudimg.com', 'jcloudimg.net',
 'jcloudlb.com', 'jcloudlb.net', 'jcloudlive.com', 'jcloudlv.com',
 'jcloudoss.com', 'jcloudresolve.com', 'jcloudresolve.net', 'jcloudss.com',
 'jcloudstatic.com', 'jcloudstatic.net', 'jcloudvideo.com', 'jcloudvideo.net',
 'jdcache.com', 'jdcdn.com', 'jdcloud-api.com', 'jdcloud-api.net',
 'jdcloud-edu.com', 'jdcloud-elite.com', 'jdcloud-elive.com',
 'jdcloud-livebuy.com', 'jdcloud-mail.com', 'jdcloud-openapi.com',
 'jdcloud-oss.com', 'jdcloud.com', 'jdcloudcache.com', 'jdcloudcache.net',
 'jdcloudcdn.com', 'jdcloudcdn.net', 'jdcloudcs.com', 'jdclouddns.com',
 'jdclouddns.net', 'jdcloudedge.com', 'jdcloudedge.net', 'jdcloudlb.com',
 'jdcloudlb.net', 'jdcloudlive.com', 'jdcloudlive.net', 'jdcloudresolve.com',
 'jdcloudresolve.net', 'jdcloudsite.com', 'jdcloudstatic.com',
 'jdcloudstatic.net', 'jdcloudstatus.com', 'jdcloudstatus.net',
 'jdcloudvideo.com', 'jdcloudvideo.net', 'jdcloudwaf.com',
 'jdgslb.com', 'jdgslb.net',
}

# Existing records selected for dedicated mainland businesses of foreign brands.
# Brand nationality alone and mainland CDN reachability are never sufficient.
FOREIGN_CN = {
 'AWS CN': {'tags':['aws-cn'], 'all':True, 'evidence':'https://www.amazonaws.cn/en/about-aws/china/'},
 'HSBC CN': {'tags':['hsbc-cn'], 'all':True, 'evidence':'https://www.hsbc.com.cn/'},
 'Unity CN': {'tags':['unitychina'], 'all':True, 'evidence':'https://unity.cn/'},
 'Cloudflare CN': {'tags':['cloudflare-cn'], 'all':True, 'evidence':'https://developers.cloudflare.com/china-network/'},
 'Microsoft CN': {'tags':['microsoft','azure'], 'cn_suffix_only':True, 'evidence':'https://learn.microsoft.com/en-us/microsoft-365/admin/services-in-china/services-in-china'},
 'Apple CN': {'tags':['apple','icloud'], 'cn_suffix_only':True, 'evidence':'https://www.apple.com.cn/'},
 'Steam CN': {'roots':['steamchina.com','csgo.com.cn','dota2.com.cn','csgo.wmsj.cn','dota2.wmsj.cn','wmsjsteam.com'], 'evidence':'https://store.steamchina.com/'},
 'Riot CN': {'tags':['riot'], 'cn_suffix_only':True, 'evidence':'https://lol.qq.com/'},
 'PayPal CN': {'tags':['paypal'], 'cn_suffix_only':True, 'evidence':'https://www.paypal.cn/'},
 'Visa CN': {'tags':['visa'], 'cn_suffix_only':True, 'evidence':'https://www.visa.com.cn/'},
 'Mastercard CN': {'tags':['mastercard'], 'cn_suffix_only':True, 'evidence':'https://www.mastercard.com.cn/'},
 'Samsung CN': {'tags':['samsung'], 'cn_suffix_only':True, 'evidence':'https://www.samsung.com.cn/'},
 'Disney CN': {'roots':['shanghaidisneyresort.com'], 'evidence':'https://www.shanghaidisneyresort.com/'},
 'McDonalds CN': {'tags':['mcdonalds'], 'cn_suffix_only':True, 'evidence':'https://www.mcdonalds.com.cn/'},
 'Starbucks CN': {'tags':['starbucks'], 'cn_suffix_only':True, 'evidence':'https://www.starbucks.com.cn/'},
 'IKEA CN': {'tags':['ikea'], 'cn_suffix_only':True, 'evidence':'https://www.ikea.cn/'},
 'Tesla CN': {'tags':['tesla'], 'cn_suffix_only':True, 'evidence':'https://www.tesla.cn/'},
 'Nike CN': {'tags':['nike'], 'cn_suffix_only':True, 'evidence':'https://www.nike.com.cn/'},
 'Adidas CN': {'tags':['adidas'], 'cn_suffix_only':True, 'evidence':'https://www.adidas.com.cn/'},
 'Dell CN': {'tags':['dell'], 'cn_suffix_only':True, 'evidence':'https://www.dell.com/zh-cn'},
 'HP CN': {'tags':['hp'], 'cn_suffix_only':True, 'evidence':'https://www.hpstore.cn/'},
 'Intel CN': {'tags':['intel'], 'cn_suffix_only':True, 'evidence':'https://www.intel.cn/'},
 'Canon CN': {'tags':['canon'], 'cn_suffix_only':True, 'evidence':'https://www.canon.com.cn/'},
 'Citibank CN': {'roots':['citibank.com.cn'], 'evidence':'https://www.citibank.com.cn/'},
}
DOMESTIC_INLINE_PLATFORMS = {
 'Alipay':['alipay.com','alipayobjects.com','alipay.cn'],
 'Taobao':['taobao.com','taobaocdn.com','tb.cn'],
 'Tmall':['tmall.com','tmall.cn'],
 # WeChat is the combined WeChat/Weixin product bundle. Keep shared Tencent
 # infrastructure and purpose-specific blockers outside this selector.
 'WeChat':['wechat.com','wechatpay.cn','weixin.com','servicewechat.com'],
 'QQ':['qq.com','qpic.cn','qlogo.cn'],
 'Weibo':['weibo.com','weibo.cn','weibocdn.com'],
 'China Government':['gov.cn'],
 'China Education':['edu.cn'],
}

# Reviewed mainland entry points. Overseas child rules stay independently
# published and must precede these parents; overlap-policy.json lists each pair.
NATIVE_PARENT_ENTRIES = {
 'qq.com': {'source':'tencent', 'evidence':'https://im.qq.com/'},
 'weibo.com': {'source':'sina', 'evidence':'https://ir.weibo.com/'},
}


# Stable two-letter territory suffixes for region-specific business editions.
REGIONAL_NAME_ALIASES = {
 'Princess Connect Japan':'Princess Connect JP',
 'Alipay Macau':'Alipay MO', 'BNU Macau':'BNU MO', 'CCB Seoul':'CCB KR',
 'CNA Taiwan':'CNA TW', 'LINE Bank Taiwan':'LINE Bank TW',
 'MUFG Japan':'MUFG JP', 'Mizuho Japan':'Mizuho JP', 'Rakuten Bank Japan':'Rakuten Bank JP',
 'SMBC Japan':'SMBC JP', 'Sony Bank Japan':'Sony Bank JP',
 'KB Bank Korea':'KB Bank KR', 'Shinhan Bank Korea':'Shinhan Bank KR', 'Toss Bank':'Toss Bank KR',
 'RBC Canada':'RBC CA', 'TD Canada':'TD CA', 'TD Bank US':'TD Bank US',
 'Scotiabank':'Scotiabank CA', 'BMO':'BMO CA', 'CIBC':'CIBC CA', 'EQ Bank':'EQ Bank CA',
 'ABC Australia':'ABC AU', 'Commonwealth Bank':'Commonwealth Bank AU', 'ANZ':'ANZ AU',
 'Westpac':'Westpac AU', 'NAB':'NAB AU', 'Macquarie':'Macquarie AU',
 'HSBC UK':'HSBC GB', 'Barclays':'Barclays GB', 'Lloyds':'Lloyds GB', 'NatWest':'NatWest GB',
 'Monzo':'Monzo GB', 'Starling Bank':'Starling Bank GB', 'UBS':'UBS CH',
 'Deutsche Bank':'Deutsche Bank DE', 'BNP Paribas':'BNP Paribas FR', 'ING':'ING NL',
 'Societe Generale':'Societe Generale FR', 'ABN AMRO':'ABN AMRO NL',
 'N26':'N26 DE', 'Bunq':'Bunq NL',
 'HSBC HK':'HSBC HK', 'BOCHK':'BOCHK HK', 'Standard Chartered HK':'Standard Chartered HK',
 'Hang Seng':'Hang Seng HK', 'Bank of East Asia':'Bank of East Asia HK', 'DBS HK':'DBS HK',
 'Citi HK':'Citi HK', 'ZA Bank':'ZA Bank HK', 'Mox Bank':'Mox Bank HK', 'WeLab Bank':'WeLab Bank HK',
 'Livi Bank':'Livi Bank HK', 'Airstar Bank':'Airstar Bank HK', 'Ant Bank HK':'Ant Bank HK',
 'Fusion Bank':'Fusion Bank HK', 'DBS SG':'DBS SG', 'OCBC':'OCBC SG', 'UOB':'UOB SG', 'Trust Bank SG':'Trust Bank SG',
 'GXS Bank':'GXS Bank SG', 'Maybank':'Maybank MY', 'CIMB':'CIMB MY',
 'Bangkok Bank':'Bangkok Bank TH', 'Kasikornbank':'Kasikornbank TH',
 'Bank of Taiwan':'Bank of Taiwan TW', 'Cathay United Bank':'Cathay United Bank TW',
 'CTBC':'CTBC TW', 'E Sun Bank':'E Sun Bank TW', 'Taishin Bank':'Taishin Bank TW',
 'JPMorgan Chase':'JPMorgan Chase US', 'Bank of America':'Bank of America US',
 'Wells Fargo':'Wells Fargo US', 'Capital One':'Capital One US', 'US Bank':'U.S. Bank US',
 'PNC':'PNC US', 'Truist':'Truist US', 'Goldman Sachs Marcus':'Goldman Sachs US',
 'Ally Bank':'Ally Bank US', 'SoFi':'SoFi US', 'Citibank US':'Citibank US'
}


def regional_name(name):
    return REGIONAL_NAME_ALIASES.get(name, name)
