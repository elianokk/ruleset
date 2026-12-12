from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from docs import subscription, table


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
        value = subscription(self.build, 'Mihomo', 'China', compact=True)
        self.assertIn('[DOMAIN](', value)
        self.assertIn('[IP-CIDR](', value)
        self.assertIn('China-IP.mrs', value)

    def test_mrs_table_pipe_stays_inside_subscription_cell(self):
        rendered = table(self.build, ['China'], client='Mihomo')
        row = next(line for line in rendered.splitlines() if line.startswith('| China |'))
        cells = re.split(r'(?<!\\)\|', row)
        self.assertEqual(len(cells), 5)  # Three columns plus two outer empty cells.
        self.assertIn(r'\|', cells[-2])

    def test_domain_only_mrs_has_explicit_domain_label(self):
        value = subscription(self.build, 'Mihomo', 'OpenAI', compact=True)
        self.assertTrue(value.startswith('[DOMAIN]('))
        self.assertNotIn('mrs]', value)


if __name__ == '__main__':
    unittest.main()
