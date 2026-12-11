import unittest
from drmgitgraf.flow import Action, Evidence, Signal, cycle_requests, forecast_requests, next_step


class FlowTests(unittest.TestCase):
    def evidence(self, checks=('success',), head='abc'):
        return Evidence('abc', head, checks)

    def test_routes(self):
        cases = [
            (self.evidence(), Action.ADVANCE),
            (self.evidence(('failure', 'success')), Action.REPAIR),
            (self.evidence(('in_progress', 'success')), Action.REVIEW),
            (self.evidence((), 'abc'), Action.DIAGNOSE),
            (self.evidence(('success',), 'def'), Action.RECONCILE),
            (self.evidence(('success',), None), Action.DIAGNOSE),
        ]
        for evidence, action in cases:
            with self.subTest(evidence=evidence):
                self.assertEqual(next_step(evidence).action, action)

    def test_failure_over_pending(self):
        self.assertEqual(next_step(self.evidence(('pending', 'failure'))).signal, Signal.FAILED)

    def test_depths_are_requests_not_claimed_results(self):
        for count in (1, 2, 3, 4):
            self.assertEqual(len(cycle_requests(count)), count)
            self.assertEqual(len(forecast_requests(count)), count)
        for bad in (0, 5, True, 2.0, '4'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                cycle_requests(bad)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                forecast_requests(bad)


if __name__ == '__main__':
    unittest.main()
