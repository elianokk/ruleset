from __future__ import annotations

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
                self.assertEqual(text.count('<a name="top"></a>'), 1)
                self.assertEqual(text.count('<a name="bottom"></a>'), 1)
                for removed in ('[特别鸣谢]', '[更新与缓存]', '[授权]'):
                    self.assertNotIn(removed, text)
                if client == 'Mihomo':
                    self.assertIn('../icons/Mihomo.png', text)

    def test_catalog_has_one_column_per_client_and_no_date(self):
        self.build['rules'].append({'name': 'J.P. Morgan & Co', 'total': 1, 'categories': []})
        with tempfile.TemporaryDirectory() as tmp, patch.object(docs, 'ROOT', Path(tmp)):
            docs.catalog(self.build)
            text = (Path(tmp) / 'CATALOG.md').read_text('utf-8')
        self.assertIn('# 完整规则索引', text)
        self.assertIn('右键复制链接即可', text)
        self.assertNotIn('当前共', text)
        self.assertNotIn('更新时间', text)
        header, separator, *rows = [line for line in text.splitlines() if line.startswith('|')]
        self.assertEqual(header, '| 规则 | 规则条数 | ' + ' | '.join(map(docs.label, docs.CLIENTS)) + ' |')
        self.assertEqual(separator.count(':---:'), len(docs.CLIENTS) + 2)
        for row in rows:
            cells = re.split(r'(?<!\\)\|', row)[1:-1]
            self.assertEqual(len(cells), len(docs.CLIENTS) + 2)
            for client, cell in zip(docs.CLIENTS, cells[2:]):
                self.assertIn(f'/{client}/', cell)
        row = next(line for line in rows if line.startswith('| China |'))
        self.assertIn('[DOM](', row)
        self.assertIn('[IP](', row)
        self.assertNotIn('[DOMAIN](', text)
        self.assertNotIn('[IP-CIDR](', text)
        self.assertIn('J.P.%20Morgan%20%26%20Co.mrs', text)


class HomepageDocumentationTests(unittest.TestCase):
    def test_homepage_badges_sections_and_category_summaries_match_review(self):
        build = {
            'repository': 'owner/ruleset',
            'rule_file_counts': {'rule_files': 8, 'rule_sets': 8},
            'rules': [
                {'name': name, 'total': 0, 'categories': [],
                 'client_artifacts': {client: [name + ext] + ([name+'-IP.mrs'] if name=='AI Intl' and client in {'Mihomo','Stash'} else []) for client,ext in docs.CLIENTS.items()}}
                for name, _, _ in docs.MAIN
            ],
        }
        with tempfile.TemporaryDirectory() as tmp, patch.object(docs, 'ROOT', Path(tmp)):
            docs.homepage(build)
            text = (Path(tmp) / 'README.md').read_text(encoding='utf-8')
        self.assertIn('label=%E8%A7%84%E5%88%99%E9%9B%86%E5%90%88', text)
        self.assertNotIn('label=%E8%A7%84%E5%88%99%E6%96%87%E4%BB%B6', text)
        for removed in ('请勿在中国大陆内宣传','这不是一份','跨客户端规则文件','适配客户端','双层规则数据','高清图标，直接上传到','作者、仓库链接和更新日期','## 🔄 自动更新','下面的表格提供八类国际汇总订阅','当前均只有域名'):
            self.assertNotIn(removed,text)
        self.assertIn('Mihomo（Clash Meta）、Stash、Surge、Loon、Quantumult X、Egern、Shadowrocket、sing-box', text)
        self.assertIn('右键复制地址。',text)
        self.assertIn('提供按品牌、按用途与按地区选择的分流订阅',text)
        self.assertIn('<a href="#brands">🏷️ 品牌订阅</a>', text)
        self.assertIn('<a name="brands"></a>\n\n## 🏷️ 品牌订阅', text)
        self.assertIn('国际汇总按业务用途分类。中国区细则可放在产品和品牌之前。',text)
        self.assertNotIn('Mihomo / Stash 的 DOM 与 IP 订阅分行显示',text)
        for anchor in ('business', 'blocking', 'direct', 'network'):
            self.assertEqual(text.count(f'<a name="{anchor}"></a>'), 1)
            self.assertIn(f'href="#{anchor}"', text)
        self.assertIn('业务用途汇总（26）', text)
        self.assertIn('docs/IP-COVERAGE.md', text)
        self.assertIn('🧱 IP 归属',text)
        self.assertIn('🔬 多源发现，交叉复核',text)
        self.assertIn('<table width="100%">',text)
        self.assertNotIn('class="subscription-grid"',text)
        self.assertNotIn('<small><a href="https://raw.githubusercontent.com/owner/ruleset/main/AI',text)
        self.assertIn('>Pay</th>',text)
        self.assertNotIn('>AI<br>Intl</th>',text)
        self.assertNotIn('>Pay<br>Intl</th>',text)
        self.assertIn('🧭 按区域分流',text)
        self.assertLess(text.index('## 🌐 八类汇总'),text.index('## 🌍 Geo 数据'))
        self.assertLess(text.index('## 🎨 图标'),text.index('## 🧰 维护与构建'))
        self.assertLess(text.index('🔎 发现'),text.index('🧭 按区域分流'))
        self.assertLess(text.index('🧭 按区域分流'),text.index('## 🤝 特别鸣谢'))
        thanks=text.split('## 🤝 特别鸣谢',1)[1]
        self.assertNotIn('<table',thanks)
        self.assertNotIn('当前用途',thanks)
        self.assertNotIn('标签或内容',thanks)
        self.assertIn('[V2Fly',thanks)
        self.assertIn('/AI%20Intl-IP.mrs">IP</a>',text)
        self.assertIn('/AI%20Intl.mrs">DOM</a><br><a href=',text)
        self.assertIn('<small><a href="https://raw.githubusercontent.com/owner/ruleset/main/icons/icons.json">',text)
        self.assertNotIn('/Banks-IP.mrs',text)
        summaries = re.findall(r'<details>\s*(.*?)\s*</details>',text,re.DOTALL)
        self.assertEqual(len(summaries),8)
        for fragment in summaries:
            summary = fragment.split('</summary>',1)[0]
            self.assertRegex(summary,r'^<summary><picture><img src="docs/assets/categories/')
            self.assertNotIn('<a ',summary)
            self.assertNotIn('个平台或服务细则',fragment)


if __name__ == '__main__':
    unittest.main()
