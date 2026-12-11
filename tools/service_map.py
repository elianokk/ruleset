"""Explicit service selectors. Select existing upstream records only; no guessed domains added."""
from pathlib import Path
import json,re
# original name | file basename | upstream file tags | existing-domain roots | mode
DATA=r'''
OpenAI|OpenAI|openai||intl
Anthropic|Anthropic|anthropic||intl
Google AI|Gemini|google-deepmind||intl
xAI|xAI|xai||intl
Perplexity|Perplexity|perplexity||intl
Mistral AI|Mistral AI||mistral.ai|intl
Cohere|Cohere||cohere.ai cohere.com|intl
Meta AI|Meta AI|meta-ai||intl
Poe|Poe|poe||intl
Character.ai|Character AI||character.ai|intl
Inflection|Inflection Pi||pi.ai inflection.ai|intl
Microsoft Copilot|Microsoft Copilot||copilot-stg.com copilot.cloud.microsoft copilot.com copilot.microsoft.com|intl
Cursor|Cursor|cursor||intl
GitHub Copilot|GitHub Copilot|github-copilot||intl
Windsurf|Windsurf|windsurf||intl
Devin|Devin||devin.ai|intl
Replit|Replit||replit.com replit.dev|intl
Lovable|Lovable||lovable.dev|intl
Bolt.new|Bolt||bolt.new|intl
Vercel v0|Vercel v0||v0.dev v0.app|intl
Augment Code|Augment Code||augmentcode.com|intl
Tabnine|Tabnine||tabnine.com|intl
Sourcegraph Cody|Sourcegraph Cody||cody.dev|intl
Midjourney|Midjourney||midjourney.com|intl
Black Forest Labs|Black Forest Labs||bfl.ai bfl.ml|intl
Stability AI|Stability AI||stability.ai|intl
Ideogram|Ideogram||ideogram.ai|intl
Leonardo.ai|Leonardo AI||leonardo.ai|intl
Civitai|Civitai||civitai.com|intl
Runway|Runway||runwayml.com|intl
Luma Labs|Luma Labs||lumalabs.ai|intl
Pika|Pika||pika.art|intl
ElevenLabs|ElevenLabs|elevenlabs||intl
Suno|Suno||suno.com suno.ai|intl
Udio|Udio||udio.com|intl
Hugging Face|Hugging Face|huggingface||intl
OpenRouter|OpenRouter||openrouter.ai|intl
Groq|Groq|groq||intl
Together AI|Together AI||together.ai together.xyz|intl
Fireworks AI|Fireworks AI||fireworks.ai|intl
Replicate|Replicate||replicate.com|intl
Scale AI|Scale AI||scale.com|intl
Weights & Biases|Weights and Biases||wandb.ai wandb.com|intl
LangChain / LangSmith|LangChain LangSmith||langchain.com smith.langchain.com|intl
Pinecone|Pinecone||pinecone.io|intl
Cerebras|Cerebras|cerebras||intl
SambaNova|SambaNova||sambanova.ai|intl
Steam|Steam|steam||intl
Epic Games|Epic Games|epicgames||intl
GOG|GOG|gog||intl
PlayStation|PlayStation|playstation||intl
Xbox / Xbox Live|Xbox|xbox||intl
Nintendo|Nintendo|nintendo||intl
Humble Bundle|Humble Bundle|humblebundle||intl
Itch.io|Itch IO|itchio||intl
Roblox|Roblox|roblox||intl
Valve|Steam|steam||intl
EA|EA|ea||intl
Ubisoft|Ubisoft|ubisoft||intl
Blizzard|Blizzard|blizzard||intl
Activision|Activision||activision.com activision.net callofduty.com|intl
Riot Games|Riot Games|riot||intl
Rockstar Games|Rockstar Games|rockstar||intl
Take-Two / 2K|Take-Two 2K|take-two||intl
Square Enix|Square Enix||square-enix.com square-enix-games.com square-enix.net|intl
Capcom|Capcom||capcom.com capcom.co.jp|intl
Bandai Namco|Bandai Namco||bandainamcoent.com bandainamco-ol.jp bandainamco.co.jp|intl
Sega|Sega||sega.com sega.jp|intl
Konami|Konami|konami||intl
Bethesda|Bethesda|bethesda||intl
CD Projekt|CD Projekt|cdprojekt||intl
Wargaming|Wargaming|wargaming||intl
Gaijin|Gaijin|gaijin||intl
Supercell|Supercell|supercell||intl
GeForce NOW|GeForce NOW||geforcenow.com play.geforcenow.com|intl
Xbox Cloud Gaming|Xbox Cloud Gaming||xboxlive.com|intl
Amazon Luna|Amazon Luna||luna.amazon.com|intl
Boosteroid|Boosteroid||boosteroid.com|intl
FACEIT|FACEIT|faceit||intl
BattlEye|BattlEye||battleye.com|intl
Easy Anti-Cheat|Easy Anti-Cheat||easyanticheat.net easy.ac|intl
Nexus Mods|Nexus Mods|nexusmods||intl
CurseForge|CurseForge|curseforge||intl
Modrinth|Modrinth|modrinth||intl
SteamDB|SteamDB||steamdb.info|intl
OP.GG|OP GG|op||intl
IGN|IGN||ign.com|intl
GameSpot|GameSpot||gamespot.com|intl
Kotaku|Kotaku||kotaku.com|intl
Polygon|Polygon Games||polygon.com|intl
Eurogamer|Eurogamer||eurogamer.net|intl
PC Gamer|PC Gamer||pcgamer.com|intl
Reuters|Reuters|reuters||intl
Associated Press / AP News|AP News|ap||intl
AFP|AFP|afp||intl
Kyodo News|Kyodo News|kyodonews||intl
CNA|CNA Taiwan||cna.com.tw|intl
BBC|BBC||bbc.co.uk bbc.com bbci.co.uk bbcmedia.co.uk|intl
CNN|CNN|cnn||intl
The New York Times|New York Times|nytimes||intl
The Washington Post|Washington Post||washingtonpost.com|intl
The Guardian|The Guardian|theguardian||intl
The Times / Sunday Times|The Times|thetimes||intl
The Telegraph|The Telegraph||telegraph.co.uk|intl
ABC News|ABC News US||abcnews.go.com abcnews.com|intl
NBC News|NBC News||nbcnews.com msnbc.com|intl
CBS News|CBS News||cbsnews.com|intl
Fox News|Fox News||foxnews.com foxbusiness.com|intl
USA Today|USA Today||usatoday.com|intl
NPR|NPR||npr.org|intl
PBS NewsHour|PBS NewsHour||pbs.org/newshour|intl
Sky News|Sky News||news.sky.com skynews.com.au|intl
CBC News|CBC News||cbc.ca/news|intl
ABC Australia|ABC Australia News||abc.net.au/news|intl
Politico|Politico||politico.com politico.eu|intl
Axios|Axios||axios.com|intl
The Atlantic|The Atlantic||theatlantic.com|intl
The New Yorker|The New Yorker||newyorker.com|intl
Time|Time||time.com|intl
Bloomberg|Bloomberg|bloomberg||intl
The Wall Street Journal|Wall Street Journal|wsj||intl
Financial Times|Financial Times|ft||intl
The Economist|The Economist|economist||intl
CNBC|CNBC|cnbc||intl
Forbes|Forbes|forbes||intl
Business Insider|Business Insider|insider||intl
MarketWatch|MarketWatch||marketwatch.com|intl
Barron's|Barrons|barrons||intl
Nikkei Asia|Nikkei Asia||asia.nikkei.com|intl
Deutsche Welle|Deutsche Welle|dw||intl
France 24|France 24||france24.com|intl
Euronews|Euronews||euronews.com|intl
RFI|RFI||rfi.fr|intl
Le Monde|Le Monde||lemonde.fr|intl
Der Spiegel|Der Spiegel||spiegel.de|intl
NHK World|NHK World||nhk.or.jp|intl
The Japan Times|Japan Times||japantimes.co.jp|intl
The Straits Times|Straits Times||straitstimes.com|intl
Al Jazeera|Al Jazeera|aljazeera||intl
South China Morning Post|SCMP|scmp||intl
Google News|Google News||news.google.com news.google|intl
Apple News|Apple News||apple.news news.apple.com news-assets.apple.com|intl
Flipboard|Flipboard||flipboard.com flip.it|intl
Ground News|Ground News||ground.news|intl
Netflix|Netflix|netflix||intl
Disney+|Disney Plus|disney||intl
YouTube|YouTube|youtube||intl
Amazon Prime Video|Prime Video|primevideo||intl
Max|Max HBO|hbo||intl
Apple TV+|Apple TV Plus|apple-tvplus||intl
Hulu|Hulu|hulu||intl
Paramount+|Paramount Plus||paramountplus.com|intl
Peacock|Peacock||peacocktv.com|intl
Discovery+|Discovery Plus|discoveryplus||intl
Crunchyroll|Crunchyroll|crunchyroll||intl
MUBI|MUBI|mubi||intl
Vimeo|Vimeo|vimeo||intl
Dailymotion|Dailymotion|dailymotion||intl
巴哈姆特动画疯|Bahamut Anime||ani.gamer.com.tw|intl
KKTV|KKTV|kktv||intl
friDay 影音|friDay Video||video.friday.tw|intl
LiTV|LiTV|litv||intl
myTV SUPER|myTV SUPER|mytvsuper||intl
Viu / ViuTV|Viu ViuTV|viu||intl
AbemaTV|Abema|abema||intl
Niconico|Niconico|niconico||intl
TVer|TVer|tver||intl
U-NEXT|U-NEXT|unext||intl
DMM|DMM||dmm.com dmm.co.jp|intl
Bilibili 港澳台/国际版|Bilibili Intl|bilibili||expat
Spotify|Spotify|spotify||intl
Apple Music|Apple Music|apple-music||intl
YouTube Music|YouTube Music||music.youtube.com|intl
Tidal|Tidal|tidal||intl
Qobuz|Qobuz||qobuz.com|intl
Deezer|Deezer|deezer||intl
SoundCloud|SoundCloud|soundcloud||intl
Pandora|Pandora||pandora.com|intl
Amazon Music|Amazon Music||music.amazon.com amazonmusic.com|intl
Bandcamp|Bandcamp|bandcamp||intl
KKBOX|KKBOX|kkbox||intl
LINE Music|LINE Music||music.line.me|intl
Pocket Casts|Pocket Casts|pocketcasts||intl
Overcast|Overcast||overcast.fm|intl
Castro|Castro||castro.fm|intl
Audible|Audible||audible.com audible.co.uk|intl
Castbox|Castbox||castbox.fm|intl
TuneIn|TuneIn||tunein.com|intl
Kick|Kick|kick||intl
Telegram|Telegram|telegram||intl
WhatsApp|WhatsApp|whatsapp||intl
Signal|Signal|signal||intl
LINE|LINE|line||intl
KakaoTalk|KakaoTalk||kakaotalk.com talk.kakao.com|intl
Viber|Viber|viber||intl
Facebook Messenger|Facebook Messenger||messenger.com|intl
Matrix / Element|Matrix Element||matrix.org element.io|intl
Snapchat|Snapchat|snap||intl
Threema|Threema||threema.ch|intl
Session|Session Messenger||getsession.org|intl
X|X Twitter|twitter||intl
Facebook|Facebook|facebook||intl
Instagram|Instagram|instagram||intl
Threads|Threads|threads||intl
Bluesky|Bluesky|bluesky||intl
Mastodon|Mastodon||joinmastodon.org mastodon.online mastodon.social pawoo.net|intl
TikTok|TikTok|tiktok||intl
Pinterest|Pinterest|pinterest||intl
Tumblr|Tumblr|tumblr||intl
VK|VK|vk||intl
Reddit|Reddit|reddit||intl
Discord|Discord|discord||intl
Quora|Quora|quora||intl
Medium|Medium|medium||intl
Substack|Substack||substack.com substackcdn.com|intl
Patreon|Patreon|patreon||intl
Stack Overflow / Stack Exchange|Stack Exchange|stackexchange||intl
Hacker News|Hacker News||news.ycombinator.com|intl
Product Hunt|Product Hunt||producthunt.com|intl
4chan|4chan|4chan||intl
LinkedIn|LinkedIn|linkedin||intl
PayPal|PayPal|paypal||intl
Venmo|Venmo||venmo.com|intl
Apple Pay|Apple Pay||apple-pay-gateway.apple.com|intl
Google Pay / Google Wallet|Google Pay Wallet||pay.google.com payments.google.com wallet.google|intl
Samsung Pay|Samsung Pay||samsungpay.com|intl
Amazon Pay|Amazon Pay||pay.amazon.com amazonpay.com|intl
Shop Pay|Shop Pay||shop.app|intl
AlipayHK / Alipay+|Alipay Intl||alipayhk.com alipayplus.com alipay.com.hk|intl
Wise|Wise|wise||intl
Payoneer|Payoneer||payoneer.com|intl
Remitly|Remitly||remitly.com|intl
Western Union|Western Union||westernunion.com|intl
MoneyGram|MoneyGram||moneygram.com|intl
WorldRemit|WorldRemit||worldremit.com|intl
Xoom|Xoom||xoom.com|intl
OFX|OFX||ofx.com|intl
Airwallex|Airwallex||airwallex.com|intl
Currenxie|Currenxie||currenxie.com|intl
Visa|Visa|visa||intl
Mastercard|Mastercard|mastercard||intl
American Express|American Express Payments||americanexpress.com|intl
JCB|JCB Payments||global.jcb|intl
Discover|Discover Payments||discoverglobalnetwork.com|intl
Diners Club|Diners Club||dinersclub.com|intl
Stripe|Stripe|stripe||intl
Adyen|Adyen||adyen.com|intl
Square|Square|squareup||intl
Checkout.com|Checkout.com||checkout.com|intl
Braintree|Braintree||braintreepayments.com braintreegateway.com|intl
Worldpay|Worldpay||worldpay.com|intl
Klarna|Klarna||klarna.com|intl
Affirm|Affirm||affirm.com|intl
Afterpay|Afterpay||afterpay.com|intl
Skrill|Skrill||skrill.com|intl
Neteller|Neteller||neteller.com|intl
Paddle|Paddle||paddle.com|intl
Lemon Squeezy|Lemon Squeezy||lemonsqueezy.com|intl
FastSpring|FastSpring||fastspring.com|intl
Verifone|Verifone||verifone.com 2checkout.com|intl
Binance|Binance|binance||intl
Coinbase|Coinbase|coinbase||intl
OKX|OKX|okx||intl
Kraken|Kraken||kraken.com|intl
Bybit|Bybit|bybit||intl
Bitget|Bitget||bitget.com|intl
Gate.io|Gate IO|gateio||intl
KuCoin|KuCoin||kucoin.com|intl
HTX|HTX|huobi||intl
Upbit|Upbit||upbit.com|intl
Bitfinex|Bitfinex||bitfinex.com|intl
Bitstamp|Bitstamp||bitstamp.net|intl
Gemini|Gemini Exchange||gemini.com|intl
Crypto.com|Crypto.com||crypto.com|intl
MEXC|MEXC||mexc.co mexc.com mexcsensors.com|intl
Deribit|Deribit||deribit.com|intl
HashKey Exchange|HashKey Exchange||hashkey.com hashkey.com.hk|intl
Uniswap|Uniswap||uniswap.org|intl
PancakeSwap|PancakeSwap||pancakeswap.finance|intl
1inch|1inch||1inch.io 1inch.exchange|intl
Curve|Curve Finance||curve.fi|intl
Aave|Aave||aave.com|intl
Lido|Lido||lido.fi|intl
Sky|Sky MakerDAO||sky.money makerdao.com|intl
Compound|Compound||compound.finance|intl
Hyperliquid|Hyperliquid||hyperliquid.xyz|intl
 dYdX|dYdX||dydx.exchange|intl
GMX|GMX||gmx.io|intl
Jupiter|Jupiter Crypto||jup.ag|intl
Raydium|Raydium||raydium.io|intl
Polymarket|Polymarket||polymarket.com|intl
MetaMask|MetaMask||metamask.io|intl
Phantom|Phantom||phantom.app|intl
Rabby|Rabby||rabby.io|intl
Trust Wallet|Trust Wallet|trustwallet||intl
imToken|imToken|imtoken||intl
OneKey|OneKey|onekey||intl
Ledger|Ledger||ledger.com|intl
Trezor|Trezor||trezor.io|intl
Keystone|Keystone||keyst.one|intl
Safe|Safe Wallet||safe.global|intl
Keplr|Keplr||keplr.app|intl
Rainbow|Rainbow||rainbow.me|intl
WalletConnect|WalletConnect||walletconnect.com walletconnect.org web3modal.org|intl
CoinGecko|CoinGecko||coingecko.com|intl
CoinMarketCap|CoinMarketCap||coinmarketcap.com|intl
DeFiLlama|DeFiLlama||defillama.com llama.fi|intl
Dune Analytics|Dune Analytics||dune.com dune.xyz|intl
Arkham|Arkham||arkhamintelligence.com|intl
Nansen|Nansen||nansen.ai|intl
DexScreener|DexScreener||dexscreener.com|intl
Etherscan|Etherscan|etherscan||intl
BscScan|BscScan||bscscan.com|intl
Solscan|Solscan||solscan.io|intl
Arbiscan|Arbiscan||arbiscan.io|intl
Basescan|Basescan||basescan.org|intl
Mempool.space|Mempool Space||mempool.space|intl
Infura|Infura||infura.io|intl
Alchemy|Alchemy||alchemy.com alchemyapi.io|intl
QuickNode|QuickNode||quicknode.com|intl
Ankr|Ankr||ankr.com|intl
Helius|Helius||helius.dev helius.xyz|intl
Chainlink|Chainlink||chain.link|intl
ENS|ENS||ens.domains|intl
公共 IPFS 网关|Public IPFS Gateways|category-ipfs||intl
汇丰香港|HSBC HK||hsbc.com.hk|intl
中银香港|BOCHK||bochk.com|expat
渣打香港|Standard Chartered HK||sc.com/hk|intl
恒生银行|Hang Seng||hangseng.com|intl
东亚银行|Bank of East Asia||hkbea.com|intl
星展香港|DBS HK||dbs.com.hk|intl
花旗香港|Citi HK||citibank.com.hk|intl
众安银行|ZA Bank||za.group bank.za.group|intl
Mox Bank|Mox Bank||mox.com|intl
汇立银行|WeLab Bank||welab.bank|intl
理慧银行|Livi Bank||livibank.com|intl
天星银行|Airstar Bank||airstarbank.com|intl
蚂蚁银行香港|Ant Bank HK||antbank.hk|intl
富融银行|Fusion Bank||fusionbank.com|intl
大西洋银行|BNU Macau||bnu.com.mo|intl
星展银行|DBS SG||dbs.com.sg posb.com.sg|intl
华侨银行|OCBC||ocbc.com|intl
大华银行|UOB||uob.com.sg|intl
Trust Bank SG|Trust Bank SG||trustbank.sg|intl
GXS Bank|GXS Bank||gxs.com.sg|intl
Maybank|Maybank||maybank.com maybank2u.com.my|intl
CIMB|CIMB||cimb.com cimb.com.my|intl
Bangkok Bank|Bangkok Bank||bangkokbank.com|intl
Kasikornbank|Kasikornbank||kasikornbank.com|intl
JPMorgan Chase|JPMorgan Chase||chase.com jpmorganchase.com|intl
Bank of America|Bank of America||bankofamerica.com|intl
Citibank US|Citibank US||citi.com|intl
Wells Fargo|Wells Fargo||wellsfargo.com|intl
Capital One|Capital One||capitalone.com|intl
U.S. Bank|US Bank||usbank.com|intl
PNC|PNC||pnc.com|intl
TD Bank US|TD Bank US||td.com/us|intl
Truist|Truist||truist.com|intl
Amex National Bank|Amex National Bank||americanexpress.com|intl
Goldman Sachs|Goldman Sachs Marcus||marcus.com|intl
Ally Bank|Ally Bank||ally.com|intl
SoFi|SoFi||sofi.com|intl
Chime|Chime|||intl
Mercury|Mercury|||intl
HSBC UK|HSBC UK||hsbc.co.uk hsbc.uk|intl
Barclays|Barclays||barclays.co.uk|intl
Lloyds|Lloyds||lloydsbank.com|intl
NatWest|NatWest||natwest.com|intl
Santander|Santander||santander.co.uk|intl
Standard Chartered|Standard Chartered Intl||sc.com|intl
UBS|UBS||ubs.com|intl
Deutsche Bank|Deutsche Bank||db.com|intl
BNP Paribas|BNP Paribas||group.bnpparibas|intl
ING|ING||ing.com|intl
Société Générale|Societe Generale||societegenerale.com|intl
ABN AMRO|ABN AMRO||abnamro.com|intl
Revolut|Revolut||revolut.com|intl
Monzo|Monzo||monzo.com|intl
Starling Bank|Starling Bank||starlingbank.com|intl
N26|N26|n26||intl
Bunq|Bunq||bunq.com|intl
iFast Global Bank|iFAST Global Bank||ifastgb.com|intl
三菱日联|MUFG Japan||bk.mufg.jp|intl
三井住友|SMBC Japan||smbc.co.jp|intl
瑞穗|Mizuho Japan||mizuhobank.co.jp|intl
乐天银行|Rakuten Bank Japan||rakuten-bank.co.jp|intl
Sony Bank|Sony Bank Japan||sonybank.jp|intl
KB 国民银行|KB Bank Korea||kbstar.com|intl
新韩银行|Shinhan Bank Korea||shinhan.com|intl
Toss Bank|Toss Bank||tossbank.com|intl
台湾银行|Bank of Taiwan||bot.com.tw|intl
国泰世华|Cathay United Bank||cathaybk.com.tw|intl
中国信托|CTBC||ctbcbank.com|intl
玉山银行|E Sun Bank||esunbank.com.tw|intl
台新银行|Taishin Bank||taishinbank.com.tw|intl
LINE Bank TW|LINE Bank Taiwan||linebank.com.tw|intl
RBC|RBC Canada||rbc.com rbcroyalbank.com|intl
TD Canada|TD Canada||td.com/ca|intl
Scotiabank|Scotiabank||scotiabank.com|intl
BMO|BMO||bmo.com|intl
CIBC|CIBC||cibc.com|intl
EQ Bank|EQ Bank||eqbank.ca|intl
Commonwealth Bank|Commonwealth Bank||commbank.com.au|intl
ANZ|ANZ||anz.com.au|intl
Westpac|Westpac||westpac.com.au|intl
NAB|NAB||nab.com.au|intl
Macquarie|Macquarie||macquarie.com.au|intl
'''
MAP={}
for line in DATA.strip().splitlines():
    fields=[f.strip() for f in line.split('|')]
    if len(fields)!=5:raise ValueError(line)
    orig,name,tags,domains,mode=fields
    MAP[orig]={'name':name,'tags':tags.split(),'domains':domains.split(),'mode':mode or 'intl'}
EXCLUDE={'Chime':'附件更正：金融科技平台，不按银行实体发布','Mercury':'附件更正：金融科技平台，不按银行实体发布','公共 IPFS 网关':'通用 IPFS 网关不等于加密资产专用服务；保留候选而非自动归入 Crypto','Xbox Cloud Gaming':'使用 Xbox 细则；现有共享 Xbox Live 域名不能证明云游戏专用','Amex National Bank':'共享 American Express 主域，无法与支付网关按域名可靠拆分','Shop Pay':'shop.app 同时为通用购物服务，不能整域当支付专用','NHK World':'nhk.or.jp 同时包含新闻与非新闻节目，需专用新闻端点证据','Standard Chartered':'sc.com 同时承载大陆与海外路径，仅域名规则无法排除 /cn','Apple Music':'apple-music 混有国区共享服务端点；当前来源不足以证明每条为国际业务专用','Apple Pay':'支付网关可能跨地区共用，当前来源不能排除中国大陆业务','Google Pay / Google Wallet':'支付/钱包共享主机边界需核验，当前不以推测端点补齐','Samsung Pay':'跨地区共享端点，缺少海外独立业务证据','American Express':'品牌主域同时有银行与支付，缺少专用端点','LINE Music':'仅有上级 LINE 通用域，需音乐专用端点','YouTube Music':'共享 YouTube，归 YouTube 细则；不靠猜测增加仅音乐主机','PBS NewsHour':'新闻与非新闻共用 pbs.org，来源只含整域，路径无法转域名规则','CBC News':'/news 路径无法转域名规则','ABC Australia':'/news 路径无法转域名规则','TD Bank US':'/us 路径无法区分 TD 全球主域','TD Canada':'/ca 路径无法区分 TD 全球主域','渣打香港':'/hk 与 /cn 共用 sc.com，域名规则无法拆分'}
ALIASES={'Valve':'Steam','YouTube Music':'YouTube'}
# Brand display names for domestic upstream tags. Names not listed retain the upstream tag.
CN_NAMES={'bilibili':'Bilibili China','bilibili-game':'Bilibili Games China','bilibili-cdn':'Bilibili CDN China','bytedance':'ByteDance China','tencent':'Tencent China','tencent-games':'Tencent Games China','tencent-tme':'Tencent Music China','netease':'NetEase China','iqiyi':'iQIYI China','alibaba':'Alibaba China','jd':'JD China','baidu':'Baidu','weibo':'Weibo China','sina':'Sina China','douyin':'Douyin','kuaishou':'Kuaishou China','xiaohongshu':'Xiaohongshu China','zhihu':'Zhihu','douban':'Douban','taobao':'Taobao','tmall':'Tmall','pinduoduo':'Pinduoduo','meituan':'Meituan','eleme':'Eleme','youku':'Youku China','qq':'QQ','weixin':'Weixin China','wechat':'WeChat China','wechatpay':'Weixin Pay China','alipay':'Alipay China','didi':'DiDi China','ctrip':'Ctrip China','huawei':'Huawei China','xiaomi':'Xiaomi China','oppo':'OPPO China','vivo':'Vivo China','boc':'Bank of China Mainland','icbc':'ICBC Mainland','ccb':'CCB Mainland','cmb':'China Merchants Bank Mainland','citic':'CITIC Mainland','deepseek':'DeepSeek China','doubao':'Doubao China','steam':'Steam China','blizzard':'Blizzard China','riot':'Riot China','apple':'Apple China','microsoft':'Microsoft China','aws-cn':'AWS China','hsbc-cn':'HSBC China','unitychina':'Unity China','sf-express':'SF Express','chinapost':'China Post','mtr':'MTR Mainland','mihoyo':'miHoYo China','hoyoverse':'HoYoverse'}

def safe_name(n):
    n=re.sub(r'[<>:"/\\|?*]','-',n).strip().rstrip('.')
    return n
