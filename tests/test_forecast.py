import unittest
from drmgitgraf.forecast import forecast, observed_timing
from drmgitgraf.flow import Evidence
from drmgitgraf.dependency_graph import Change

class ForecastTests(unittest.TestCase):
    def test_stale_head_never_authorizes_publication(self):
        plans = forecast(Evidence('a'*40,'b'*40,('success',)),
                         (Change('a',('x',)), Change('b',('y',),('a',))),5)
        self.assertEqual(tuple(p.depth for p in plans),tuple(range(1,6)))
        self.assertEqual(plans[-1].waves,(('a',),('b',)))
        self.assertTrue(all(not p.publication_allowed and p.route=='refresh_head_and_sources' for p in plans))

    def test_failure_and_conflict_conditions(self):
        plans = forecast(Evidence('a'*40,'a'*40,('failure',)),
                         (Change('a',('x',)),Change('b',('X/y',))),2)
        self.assertIn('reconcile shared paths and uncertainties',plans[-1].conditions)
        self.assertEqual(plans[-1].route,'read_failure_logs_and_repair_confirmed_issue')

    def test_timing_separates_queue_runner_and_tests(self):
        args=('2026-01-01T00:00:00Z','2026-01-01T00:00:05Z','2026-01-01T00:00:15Z')
        t=observed_timing(*args,3.5)
        self.assertEqual((t.queue_seconds,t.runner_seconds,t.test_seconds),(5,10,3.5))
        for bad in (-1,11,float('nan'),True):
            with self.assertRaises(ValueError):
                observed_timing(*args,bad)
