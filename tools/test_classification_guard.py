from pathlib import Path
import unittest
from classification_guard import find_unexplained_shrink, parse_canonical_lines, pending_brand_entries
from resolver import Source
from tempfile import TemporaryDirectory


class ClassificationGuardTests(unittest.TestCase):
    def test_brand_review_skips_managed_hosts_even_with_tags_or_comments(self):
        entries = ['Example.cn @cn', 'full:example.cn # secondary source',
                   'api.example.cn', 'keyword:example.cn']
        with TemporaryDirectory() as folder:
            (Path(folder) / 'service').write_text('\n'.join(entries), encoding='utf8')
            records = Source(folder).rules.values()
        self.assertEqual(pending_brand_entries(records, {'example.cn'}), entries[2:])
        self.assertEqual(pending_brand_entries(records, set()), sorted(entries))

    def test_preserves_match_type_when_comparing(self):
        self.assertEqual(
            parse_canonical_lines(['example.com', '+.example.org', '# comment']),
            {('exact', 'example.com'), ('suffix', 'example.org')},
        )

    def test_blocks_removed_named_facts_and_empty_file(self):
        previous = {
            'Service.canonical.txt': {('suffix', 'service.example'), ('exact', 'api.service.example')},
            'Gone.canonical.txt': {('suffix', 'gone.example')},
        }
        current = {
            'Service.canonical.txt': {('suffix', 'other.example')},
        }
        report = find_unexplained_shrink(previous, current)
        self.assertEqual([row['file'] for row in report], ['Gone.canonical.txt', 'Service.canonical.txt'])
        self.assertEqual(report[0]['status'], 'blocked-unreviewed-shrink')

    def test_parent_suffix_replacement_is_not_a_shrink(self):
        previous = {'Service.canonical.txt': {('exact', 'api.service.example'), ('suffix', 'cdn.service.example')}}
        current = {'Service.canonical.txt': {('suffix', 'service.example')}}
        self.assertEqual(find_unexplained_shrink(previous, current), [])

    def test_additions_are_allowed(self):
        previous = {'Service.canonical.txt': {('suffix', 'service.example')}}
        current = {'Service.canonical.txt': {('suffix', 'service.example'), ('exact', 'api.service.example')}}
        self.assertEqual(find_unexplained_shrink(previous, current), [])


if __name__ == '__main__':
    unittest.main()
