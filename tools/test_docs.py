from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs
from docs import subscription, table
from unittest.mock import patch


class MRSSubscriptionTableTests(unittest.TestCase):
    def setUp(self):
        self.build = {
            'repository': 'owner/ruleset',
            'rules': [
                {
                    'name': 'China',
                    'total': 12,
                    'client_artifacts': {
                        'Mihomo': ['China.mrs', 'China-IP.mrs'],
                        'Stash': ['China.mrs', 'China-IP.mrs'],
                    },
                },
                {
                    'name': 'OpenAI',
                    'total': 4,
                    'client_artifacts': {'Mihomo': ['OpenAI.mrs']},
                },
            ],
        }

    def test_mixed_mrs_subscription_labels_domain_and_cidr(self):
        value = subscription(self.build, 'Mihomo', 'China', compact=True, client_page=True)
        self.assertIn('[DOMAIN](', value)
        self.assertIn('[IP-CIDR](', value)
        self.assertNotIn('RAW Link', value)
        self.assertIn('China-IP.mrs', value)

    def test_mixed_mrs_rejects_an_ip_file_from_another_subscription(self):
        self.build['rules'][0]['client_artifacts']['Mihomo'] = ['China.mrs', 'Other-IP.mrs']
        with self.assertRaisesRegex(ValueError, 'Mihomo/China'):
            subscription(self.build, 'Mihomo', 'China')

    def test_mrs_table_pipe_stays_inside_subscription_cell(self):
        rendered = table(self.build, ['China'], client='Mihomo', client_page=True)
        row = next(line for line in rendered.splitlines() if line.startswith('| China |'))
        cells = re.split(r'(?<!\\)\|', row)
        self.assertEqual(len(cells), 6)  # Four columns plus two outer empty cells.
        self.assertIn(r'\|', cells[-3])

    def test_domain_only_mrs_uses_domain_label(self):
        value = subscription(self.build, 'Mihomo', 'OpenAI', compact=True, client_page=True)
        self.assertTrue(value.startswith('[DOMAIN]('))
        self.assertNotIn('mrs]', value)

    def test_sing_box_keeps_both_format_labels(self):
        value = subscription(self.build, 'sing-box', 'OpenAI', compact=True, client_page=True)
        self.assertIn('[.srs](', value)
        self.assertIn('[.json](', value)
        self.assertNotIn('RAW Link', value)

    def test_advanced_blocking_keeps_full_yaml_link(self):
        self.build['blocking'] = {'pcdn': {'client_coverage': {'Mihomo': {'additional_rules': 3}}}}
        value = subscription(self.build, 'Mihomo', 'pcdn', compact=True, client_page=True)
        self.assertIn('[YAML](', value)
        self.assertIn('[MRS 域名](', value)
        self.assertNotIn('IP-CIDR', value)

    def test_all_client_pages_have_subscription_heading_and_navigation(self):
        self.build['rule_update_dates'] = {'China': '2026/12/13', 'OpenAI': '2026/12/12'}
        for client in docs.CLIENTS:
            with self.subTest(client=client), tempfile.TemporaryDirectory() as tmp, patch.object(docs, 'ROOT', Path(tmp)):
                docs.client_readme(self.build, client)
                text = (Path(tmp) / client / 'README.md').read_text('utf-8')
                self.assertIn('| 规则 | 规则条数 | 说明 | 订阅 | 更新时间 |', text)
                self.assertNotIn(f'| {docs.label(client)} | 更新时间 |', text)
                self.assertIn('[↓ 底部](#bottom)', text)
                self.assertIn('[↑ 顶部](#top)', text)
                self.assertIn(docs.ALLOW_GUIDE, text)
                self.assertEqual(text.count('<a name="top"></a>'), 1)
                self.assertEqual(text.count('<a name="bottom"></a>'), 1)
                for removed in ('[特别鸣谢]', '[更新与缓存]', '[授权]'):
                    self.assertNotIn(removed, text)
                if client == 'Mihomo':
                    self.assertIn('../icons/Mihomo.png', text)

    def test_home_links_use_short_labels_and_encoded_paths(self):
        mixed = docs.home_link(self.build, 'Stash', 'China')
        self.assertIn('[DOM](', mixed)
        self.assertIn('[IP](', mixed)
        self.assertNotIn('|', mixed)
        self.assertIn('China-IP.mrs', mixed)
        self.assertIn('J.P.%20Morgan%20%26%20Co.mrs', docs.home_link(self.build, 'Mihomo', 'J.P. Morgan & Co'))
        both = docs.home_link(self.build, 'sing-box', 'China')
        self.assertIn('[SRS](', both)
        self.assertIn('[JSON](', both)
        self.build['blocking'] = {'Ads': {'client_coverage': {'Mihomo': {'additional_rules': 2}}}}
        self.assertIn('Ads.yaml)<br>[DOM](', docs.home_link(self.build, 'Mihomo', 'Ads'))


class HomepageDocumentationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.enterContext(patch.object(docs, 'ROOT', root))
        self.page = root / 'README.md'
        self.names = ([n for n, _, _ in docs.MAIN] + docs.BRAND_NAMES
                      + [n for n, _, _ in docs.FUNCTIONAL_MAIN] + ['Business Allow', *docs.BLOCKS]
                      + [n for n, _ in docs.DIRECT] + list(docs.NETWORK))
        self.build = {
            'repository': 'owner/ruleset',
            'rules': [{'name': name, 'total': 12, 'categories': []} for name in sorted(set(self.names))],
            'blocking': {name: {'client_coverage': {'Mihomo': {}, 'Stash': {}}} for name in docs.BLOCKS},
            'dns_policy': {'Apple DNS CN': {'suffixes': 3, 'files': ['Apple DNS CN.txt']}},
        }

    def test_first_screen_and_icon_samples(self):
        docs.homepage(self.build, icon_count=1098)
        text = self.page.read_text('utf8')
        self.assertNotIn('<img', text.split('<h1', 1)[0])
        self.assertIn('分流规则 · Geo 数据 · 共享图标', text)
        self.assertIn('北京时间每天 03:30 检查更新', text)
        nav = next(line for line in text.splitlines() if 'href="#intl"' in line)
        anchors = ['intl', 'brands', 'business', 'blocking', 'direct', 'network', 'geo', 'icons']
        self.assertEqual(re.findall(r'href="#(\w+)"', nav), anchors)
        for anchor in anchors:
            self.assertEqual(text.count(f'<a name="{anchor}"></a>'), 1)
        self.assertIn(nav + '\n\n> [!NOTE]\n> 广告过滤（Ads）规则不完整，建议用其他过滤规则。', text)
        self.assertIn('点击图标查看对应客户端的全部规则。订阅链接均是原始链接，右键复制即可。', text)
        self.assertNotIn('> 订阅链接均是原始链接，右键复制即可。<br>', text)
        self.assertNotIn('<b>SRS / JSON</b> 二选一', text)
        self.assertNotIn('Quantumult X 的 Business Allow 文件已为各项业务分别指定直连或代理。', text)
        self.assertIn('<sub>1,098 枚图标', text)
        for icon in ('YouTube', 'ChatGPT'):
            self.assertIn(f'src="icons/{icon}.png"', text)
        for icon in ('YouTube%20Music', 'Notion'):
            self.assertNotIn(f'src="icons/{icon}.png"', text)
        self.assertIn('**Business Allow** 收录用户指定的业务必需域名', text)
        self.assertIn('即使不启用 **Business Allow**，**Ads** 也不会拦截名单覆盖的域名及其子域', text)
        self.assertIn('如需单独分流，可启用这份名单', text)
        self.assertNotIn('放在 **Ads** 前', text)
        self.assertIn('/owner/ruleset/main/DNS/Apple%20DNS%20CN.txt)', text)

    def test_blocking_table_shows_pcdn_after_privacy(self):
        docs.homepage(self.build, icon_count=1)
        section = self.page.read_text('utf8').split('<a name="blocking"></a>', 1)[1]
        main, details = section.split('<details>', 1)
        self.assertEqual(re.findall(r'^\| \*\*(.*?)\*\* \|', main, re.M),
                         ['Business Allow', 'Ads', 'Privacy', 'pcdn'])
        self.assertNotIn('pcdn', details.split('</details>', 1)[0])

    def test_each_subscription_row_keeps_all_clients_and_category_banners(self):
        docs.homepage(self.build, icon_count=1)
        text = self.page.read_text('utf8')
        rows = [line.split('|')[1:-1] for line in text.splitlines()
                if line.startswith('| **') and '/raw.githubusercontent.com/owner/ruleset/main/Mihomo/' in line]
        self.assertCountEqual([row[0].strip(' *') for row in rows], self.names)
        for row in rows:
            self.assertEqual(len(row), 2 + len(docs.CLIENTS))
            for client, cell in zip(docs.CLIENTS, row[2:]):
                self.assertIn(f'/owner/ruleset/main/{client}/', cell)
        self.assertEqual(text.count('<summary><picture><img src="docs/assets/categories/'), len(docs.MAIN))
        for client in docs.CLIENTS:
            self.assertIn(f'href="{client}/README.md"', text)

    def test_unlisted_business_category_fails_before_writing(self):
        extra = [('New service', 'New service', 'new')]
        with patch.object(docs, 'FUNCTIONAL_MAIN', docs.FUNCTIONAL_MAIN + extra):
            with self.assertRaisesRegex(ValueError, 'New service'):
                docs.homepage(self.build, icon_count=0)
        self.assertFalse(self.page.exists())

    def test_duplicate_business_category_fails_before_writing(self):
        duplicate = [('Developer', 'Developer', 'duplicate description')]
        with patch.object(docs, 'FUNCTIONAL_MAIN', docs.FUNCTIONAL_MAIN + duplicate):
            with self.assertRaisesRegex(ValueError, 'duplicate.*Developer'):
                docs.homepage(self.build, icon_count=0)
        self.assertFalse(self.page.exists())

    def test_icon_only_run_tracks_additions_and_removals_without_reformatting(self):
        folder = self.page.parent / 'icons'
        folder.mkdir()
        (folder / 'note.txt').touch()
        (folder / 'subdir.png').mkdir()
        (folder / 'A.PNG').touch()
        image = folder / 'B 2.svg'
        image.touch()
        template = '保留手动修改\r\n<sub>{} 枚图标　·　使用说明</sub>\r\n'
        self.page.write_bytes(template.format('1,000').encode())
        for expected in (2, 1):
            count = docs.icons(self.build['repository'], '2026-12-14')
            self.assertEqual(count, expected)
            self.assertEqual(len(json.loads((folder / 'icons.json').read_bytes())['icons']), count)
            docs.update_icon_count(count)
            self.assertEqual(self.page.read_bytes(), template.format(count).encode())
            if expected == 2:
                image.unlink()

    def test_malformed_icon_count_leaves_hand_edits_alone(self):
        original = '<sub>1,,234 枚图标</sub>'.encode()
        self.page.write_bytes(original)
        with self.assertRaisesRegex(ValueError, 'expected one icon count'):
            docs.update_icon_count(42)
        self.assertEqual(self.page.read_bytes(), original)

    def test_ambiguous_or_missing_count_leaves_readme_alone(self):
        for text in ('没有统计', '<sub>1 枚图标</sub>' * 2):
            self.page.write_bytes(text.encode())
            with self.assertRaisesRegex(ValueError, 'expected one icon count'):
                docs.update_icon_count(42)
            self.assertEqual(self.page.read_bytes(), text.encode())


class BlockingDocumentationTests(unittest.TestCase):
    def test_blocker_count_matches_each_clients_primary_subscription(self):
        build = {
            'repository': 'owner/ruleset',
            'rules': [{'name': 'pcdn', 'total': 2}],
            'blocking': {'pcdn': {'client_coverage': {
                'Mihomo': {'total': 3, 'additional_rules': 1},
                'Loon': {'total': 5},
                'Quantumult-X': {'total': 2, 'unrepresented': ['one regex']},
            }}},
        }
        for client, count in [('Mihomo', 3), ('Loon', 5), ('Quantumult-X', 2)]:
            with self.subTest(client=client):
                page = table(build, ['pcdn'], client=client, client_page=True)
                self.assertIn(f'| pcdn | {count} |', page)

    def test_compatibility_keeps_independent_subdomain_blocks(self):
        blocking = {name: {'client_coverage': {}} for name in docs.BLOCKS}
        with patch.object(docs, 'save') as save:
            docs.compatibility({'repository': 'owner/ruleset', 'blocking': blocking})
        text = save.call_args.args[1]
        self.assertIn(docs.ALLOW_GUIDE, text)
        self.assertIn('有证据表明主机用于正常业务', text)
        self.assertIn('仅凭地域或品牌名单不能撤销拦截', text)
        self.assertIn('命中该主机的拦截规则都整条移除', text)
        self.assertIn('精确域名、域名后缀、关键词、通配符和正则表达式', text)
        self.assertIn('移除会拦截它的整条 `DOMAIN-SUFFIX,example.com` 规则', text)
        self.assertIn('单独拦截 `ads.example.com` 的规则仍然生效', text)
        self.assertNotIn('PCDN 保留全部关键词', text)

    def test_business_list_is_preserved_without_feeding_ads(self):
        with patch.object(docs, 'save') as save:
            docs.supporting_docs({'repository': 'owner/ruleset'})
        pages = dict(call.args for call in save.call_args_list)
        for text in (docs.source_table(), pages['docs/PIPELINE.md']):
            self.assertIn('全部域名后缀均来自用户业务必需清单 `user_rules.yaml`', text)
            self.assertIn('完整保留这份名单，不将其中的后缀写入 Ads', text)
        self.assertIn(docs.BLOCKING_REVIEW, pages['docs/PIPELINE.md'])
        example = pages['Quantumult-X/订阅示例.conf']
        self.assertIn('不启用 Business Allow 时，Ads 也不会拦截', example)
        self.assertRegex(example, r'(?m)^# .*tag=Business Allow,')
        self.assertRegex(example, r'(?m)^https://.*tag=Ads, force-policy=reject,')

    def test_geosite_ads_alias_excludes_business_domains(self):
        with patch.object(docs, 'save') as save:
            docs.geo_readme()
        text = save.call_args.args[1]
        self.assertIn('`geosite:category-ads-all` | 与 `ADS` 一致，排除业务必需清单覆盖的域名及其子域', text)
        self.assertIn('即使不启用 `BUSINESS-ALLOW`，`ADS` 也不会拦截', text)
        self.assertIn('如需单独分流，可启用 `BUSINESS-ALLOW`', text)


if __name__ == '__main__':
    unittest.main()
