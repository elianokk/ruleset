from pathlib import Path
import unittest
from classification_guard import find_unexplained_shrink, parse_canonical_lines


class ClassificationGuardTests(unittest.TestCase):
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
