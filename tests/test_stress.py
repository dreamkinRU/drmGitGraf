"""Deterministic graph stress/property regressions: no timing thresholds in CI."""
import unittest
from drmgitgraf.dependency_graph import Change, plan_rollup, paths_overlap


def scenario(n):
    out = []
    for i in range(n):
        path = f'src/modules/p{i:04d}.py'
        if i and i % 17 == 0:
            path = f'src/modules/p{i - 1:04d}.py'  # intentional conflict
        reqs = (f'c{i - 1}',) if i and i % 7 == 0 else ()
        out.append(Change(f'c{i}', (path,), reqs))
    return tuple(out)


class StressTests(unittest.TestCase):
    def assert_valid_rollup(self, changes):
        plan = plan_rollup(changes)
        plan2 = plan_rollup(tuple(reversed(changes)))
        self.assertEqual(plan, plan2)
        self.assertEqual(set(plan.order), {c.key for c in changes})
        positions = {key: i for i, key in enumerate(plan.order)}
        by_key = {c.key: c for c in changes}
        for change in changes:
            for dep in change.requires:
                self.assertLess(positions[dep], positions[change.key])
        for wave in plan.waves:
            for i, key in enumerate(wave):
                for other in wave[i + 1:]:
                    for p in by_key[key].paths:
                        for q in by_key[other].paths:
                            self.assertFalse(paths_overlap(p, q))
        self.assertTrue(plan.requires_review)
        self.assertTrue(plan.shared_paths)

    def test_ten_changes(self):
        plan = plan_rollup(scenario(10))
        self.assertEqual(len(plan.order), 10)
        self.assertFalse(plan.shared_paths)

    def test_hundred_changes(self):
        self.assert_valid_rollup(scenario(100))

    def test_thousand_changes(self):
        self.assert_valid_rollup(scenario(1000))

    def test_large_cycle_detected(self):
        ring = tuple(Change(f'r{i}', (f'r{i}.py',), (f'r{(i + 1) % 100}',)) for i in range(100))
        with self.assertRaises(ValueError):
            plan_rollup(ring)


if __name__ == '__main__':
    unittest.main()
