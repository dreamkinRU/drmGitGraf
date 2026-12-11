import unittest
from drmgitgraf.flow import CheckEvidence
from drmgitgraf.preflight import WORKFLOWS
from drmgitgraf.flow import Action, Evidence, Signal, cycle_requests, forecast_requests, next_step


class FlowTests(unittest.TestCase):
    def evidence(self, checks=('success',), head='abc'):
        return Evidence('abc', head, checks)

    def test_routes(self):
        cases = [
            (self.evidence(), Action.DIAGNOSE),
            (self.evidence(('failure', 'success')), Action.REPAIR),
            (self.evidence(('in_progress', 'success')), Action.REVIEW),
            (self.evidence((), 'abc'), Action.DIAGNOSE),
            (self.evidence(('success',), 'def'), Action.RECONCILE),
            (self.evidence(('success',), None), Action.DIAGNOSE),
        ]
        for evidence, action in cases:
            with self.subTest(evidence=evidence):
                self.assertEqual(next_step(evidence).action, action)

    def test_named_complete_ci(self):
        head = 'a' * 40
        checks = tuple(CheckEvidence(n, head, 'success') for n in WORKFLOWS)
        self.assertEqual(Evidence(head, head, checks).classify(), Signal.PASSED)
        for bad in (checks[:-1], checks[:-1] + checks[:1],
                    checks[:-1] + (CheckEvidence(WORKFLOWS[-1], 'b'*40, 'success'),),
                    ('success',)*7):
            self.assertEqual(Evidence(head, head, bad).classify(), Signal.UNKNOWN)

    def test_failure_over_pending(self):
        self.assertEqual(next_step(self.evidence(('pending', 'failure'))).signal, Signal.FAILED)

    def test_depths_are_requests_not_claimed_results(self):
        for count in range(1, 6):
            self.assertEqual(len(cycle_requests(count)), count)
            self.assertEqual(len(forecast_requests(count)), count)
        for bad in (-1, 0, 6, 7, 8, 9, 10, 11, True, False, 2.0, 2.5, '4', None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                cycle_requests(bad)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                forecast_requests(bad)


if __name__ == '__main__':
    unittest.main()
