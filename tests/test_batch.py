import unittest
from drmgitgraf.dependency_graph import Change, clean_path, plan_rollup
from drmgitgraf.batch import target_state


class BatchTests(unittest.TestCase):
    def test_rollup_parallel_and_dependent(self):
        r = plan_rollup((
            Change('first', ('a.py',)),
            Change('independent', ('b.py',)),
            Change('third', ('c.py',), requires=('first',)),
        ))
        self.assertEqual(r.waves, (('first', 'independent'), ('third',)))
        self.assertFalse(r.requires_review)
        self.assertEqual(set(r.order), {'first', 'independent', 'third'})

    def test_conflicting_files_must_be_reviewed_even_when_dependent(self):
        r = plan_rollup((Change('a', ('same.py',)), Change('b', ('same.py',), ('a',))))
        self.assertEqual(r.shared_paths, (('a', 'b', 'same.py'),))
        self.assertTrue(r.requires_review)

    def test_unknown_dependency_and_cycles_fail(self):
        with self.assertRaises(ValueError):
            plan_rollup((Change('a', ('x',), ('missing',)),))
        with self.assertRaises(ValueError):
            plan_rollup((Change('a', ('x',), ('b',)), Change('b', ('y',), ('a',))))
        with self.assertRaises(ValueError):
            plan_rollup((Change('a', ('x',)), Change('a', ('y',))))

    def test_uncertainty_remains_blocked(self):
        t = target_state((Change('a', ('crates/drm-llm/src/lib.rs',), unknowns=('CI status unknown',)),), frozenset())
        self.assertFalse(t.publishable)
        self.assertIn('Native', t.preflight.required_ci)
        self.assertTrue(t.rollup.requires_review)
        self.assertIn('cargo missing: Rust checks not executed', t.blockers)

    def test_paths_rejected(self):
        for path in ('../bad', '/tmp/bad', 'a//b', 'a\\b', 'a/./b', ''):
            with self.subTest(path=path), self.assertRaises(ValueError):
                clean_path(path)

    def test_empty_plan_is_not_publication(self):
        self.assertFalse(target_state((), frozenset()).publishable)


if __name__ == '__main__':
    unittest.main()
