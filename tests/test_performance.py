import unittest
from drmgitgraf.performance import compare,summarize

class PerformanceTests(unittest.TestCase):
    def test_repeated_samples_and_outlier(self):
        r=compare([3,3,100],[4,4,4])
        self.assertEqual(r["median_delta_seconds"],1)
        self.assertTrue(r["overlapping_ranges"])
        for bad in ([1,2],[1,2,float("nan")],[1,2,True]):
            with self.assertRaises(ValueError):
                summarize(bad)
