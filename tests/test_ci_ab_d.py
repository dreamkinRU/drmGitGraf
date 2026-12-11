import unittest
from drmgitgraf.experiment import SimulatedChange, compare_modes

class CIAB_D(unittest.TestCase):
    def test_clean_rollup_accounting(self):
        sequential, rollup = compare_modes((SimulatedChange('a'), SimulatedChange('b')), 10)
        self.assertEqual((sequential.full_ci_runs, rollup.full_ci_runs), (2, 1))
