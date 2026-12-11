import random
import unittest
from unittest.mock import patch
from drmgitgraf.dependency_graph import Change, plan_rollup
from drmgitgraf.test_intelligence import reference_waves

class IntelligenceTests(unittest.TestCase):
    def test_generated_differential(self):
        rng = random.Random(1729)
        for _ in range(100):
            changes = tuple(Change(str(i), (rng.choice(('a','A','a/b','b','c')),),
                tuple(str(j) for j in range(i) if rng.random() < .2))
                for i in range(rng.randrange(1, 15)))
            expected = reference_waves(changes)
            self.assertEqual(plan_rollup(changes).waves, expected)
            self.assertEqual(plan_rollup(tuple(reversed(changes))).waves, expected)
            positions = {key: n for n,w in enumerate(expected) for key in w}
            for c in changes:
                self.assertTrue(all(positions[d] < positions[c.key] for d in c.requires))

    def test_mutant_conflict(self):
        changes = (Change('a', ('x',)), Change('b', ('X/y',)))
        expected = reference_waves(changes)
        self.assertEqual(plan_rollup(changes).waves, expected)
        with patch('drmgitgraf.dependency_graph._PathIndex.overlapping', return_value=[]):
            with self.assertRaises(AssertionError):
                self.assertEqual(plan_rollup(changes).waves, expected)


    def test_mutant_case_sensitive_index(self):
        changes = (Change('a', ('X',)), Change('b', ('x/y',)))
        expected = reference_waves(changes)
        self.assertEqual(plan_rollup(changes).waves, expected)
        from drmgitgraf.dependency_graph import _PathIndex
        original = _PathIndex.overlapping
        def mutant(index, path):
            return [item for item in original(index, path)
                    if item[1].split('/')[0] == path.split('/')[0]]
        with patch.object(_PathIndex, 'overlapping', mutant):
            with self.assertRaises(AssertionError):
                self.assertEqual(plan_rollup(changes).waves, expected)
