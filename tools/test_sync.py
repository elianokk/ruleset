import tempfile
import unittest
from pathlib import Path
from sync import resolve_metacube_file


class MetaCubeResolverTests(unittest.TestCase):
    def test_recursive_includes_expand_category_members(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'category-ai.list').write_text('include:service-a\n+.example.com\n', encoding='utf-8')
            (root / 'service-a.list').write_text('full:api.example.net\ninclude:service-b\n', encoding='utf-8')
            (root / 'service-b.list').write_text('keyword:token\n', encoding='utf-8')
            values, unsupported = resolve_metacube_file('category-ai', root)
            self.assertEqual(values, {('full', 'api.example.net'), ('keyword', 'token'), ('domain', 'example.com')})
            self.assertEqual(unsupported, [])

    def test_cycles_and_missing_includes_are_reported(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / 'a.list').write_text('include:b\n', encoding='utf-8')
            (root / 'b.list').write_text('include:a\ninclude:missing\n', encoding='utf-8')
            values, unsupported = resolve_metacube_file('a', root)
            self.assertEqual(values, set())
            self.assertEqual({row['reason'] for row in unsupported}, {'cyclic include', 'included file missing'})

    def test_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as td:
            values, unsupported = resolve_metacube_file('../outside', Path(td))
            self.assertEqual(values, set())
            self.assertEqual(unsupported[0]['reason'], 'unsafe include name')


if __name__ == '__main__':
    unittest.main()
