import unittest
from drmgitgraf.affected import Package, affected_packages


class AffectedTests(unittest.TestCase):
    def setUp(self):
        self.graph = (
            Package('base', 'crates/base'),
            Package('middle', 'crates/middle', ('base',)),
            Package('app', 'crates/app', ('middle',)),
            Package('other', 'crates/other'),
        )

    def test_reverse_closure(self):
        s = affected_packages(self.graph, ('crates/base/src/lib.rs',))
        self.assertEqual(s.packages, ('app', 'base', 'middle'))
        self.assertFalse(s.conservative)

    def test_other_isolated(self):
        self.assertEqual(affected_packages(self.graph, ('crates/other/src/main.rs',)).packages, ('other',))

    def test_unknown_and_lock_expand(self):
        for path in ('crates/new/src/lib.rs', 'Cargo.lock', '.github/ci/environment.json'):
            with self.subTest(path=path):
                s = affected_packages(self.graph, (path,))
                self.assertTrue(s.conservative)
                self.assertEqual(len(s.packages), 4)

    def test_unresolved_internal_edges_fail_conservatively(self):
        s = affected_packages((Package('a', 'crates/a', ('missing',)),), ('crates/a/src/lib.rs',))
        self.assertTrue(s.conservative)

    def test_docs_only_not_a_rust_change(self):
        s = affected_packages(self.graph, ('docs/README.md',))
        self.assertEqual(s.packages, ())


if __name__ == '__main__':
    unittest.main()
