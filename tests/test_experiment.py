import unittest
from drmgitgraf.experiment import SimulatedChange, compare_modes


class ExperimentTests(unittest.TestCase):
    def test_no_defects_rollup_one_run(self):
        changes = tuple(SimulatedChange(str(i)) for i in range(4))
        seq, bat = compare_modes(changes, ci_seconds=176)
        self.assertEqual((seq.full_ci_runs, bat.full_ci_runs), (4, 1))
        self.assertEqual((seq.preflights, bat.preflights), (4, 4))
        self.assertEqual(seq.repairs, 0)
        self.assertEqual(bat.modeled_seconds, 184)

    def test_early_defects_same_fixes_and_preflight(self):
        changes = (SimulatedChange('a', defect='early', prediction='early'),
                   SimulatedChange('b', defect='early', prediction='none'))
        seq, bat = compare_modes(changes, ci_seconds=176, misprediction_seconds=5)
        self.assertEqual((seq.repairs, bat.repairs), (2, 2))
        self.assertEqual((seq.full_ci_runs, bat.full_ci_runs), (2, 1))
        self.assertEqual(bat.prediction_misses, 1)

    def test_late_defect_rollup_requires_retry(self):
        changes = (SimulatedChange('a', defect='late'), SimulatedChange('b'))
        seq, bat = compare_modes(changes, ci_seconds=176)
        self.assertEqual((seq.full_ci_runs, bat.full_ci_runs), (3, 2))

    def test_empty_and_invalid_scenarios(self):
        seq, bat = compare_modes((), 176)
        self.assertEqual((seq.full_ci_runs, bat.full_ci_runs), (0, 0))
        with self.assertRaises(ValueError):
            compare_modes((SimulatedChange('a'), SimulatedChange('a')), 176)
        with self.assertRaises(ValueError):
            compare_modes((SimulatedChange('a'),), 0)
        with self.assertRaises(ValueError):
            SimulatedChange('b', defect='bad')


if __name__ == '__main__':
    unittest.main()

class ExperimentAdditionalTests(unittest.TestCase):
    def test_pessimistic_late_failure_rounds(self):
        x = tuple(SimulatedChange(str(i), 'late') for i in range(4))
        seq, bat = compare_modes(x, 176, late_detection_rounds=4)
        self.assertEqual(seq.full_ci_runs, 8)
        self.assertEqual(bat.full_ci_runs, 5)
        self.assertEqual(bat.repairs, 4)
        self.assertEqual(bat.prediction_misses, 4)

    def test_nonzero_prediction_cost_can_make_rollup_slower(self):
        x = tuple(SimulatedChange(str(i), 'none', 'late') for i in range(4))
        seq, bat = compare_modes(x, 10, misprediction_seconds=1000)
        self.assertGreater(bat.modeled_seconds, seq.modeled_seconds)

    def test_negative_costs_and_rounds_rejected(self):
        for kw in ({'ci_seconds': -1}, {'ci_seconds': 1, 'misprediction_seconds': -1},
                   {'ci_seconds': 1, 'late_detection_rounds': 0},
                   {'ci_seconds': 1, 'late_detection_rounds': True}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compare_modes((SimulatedChange('a'),), **kw)
