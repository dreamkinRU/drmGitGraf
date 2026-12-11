import unittest
from drmgitgraf.flow import Action, Evidence, Signal, cycle_requests, next_step


class FlowTests(unittest.TestCase):
    def evidence(self, checks=("success",), head="abc"):
        return Evidence("abc", head, checks)

    def test_routes(self):
        cases = [
            (self.evidence(), Action.ADVANCE),
            (self.evidence(("failure", "success")), Action.REPAIR),
            (self.evidence(("in_progress", "success")), Action.REVIEW),
            (self.evidence((), "abc"), Action.DIAGNOSE),
            (self.evidence(("success",), "def"), Action.RECONCILE),
            (self.evidence(("success",), None), Action.DIAGNOSE),
        ]
        for evidence, action in cases:
            with self.subTest(evidence=evidence):
                self.assertEqual(next_step(evidence).action, action)

    def test_failure_over_pending(self):
        self.assertEqual(next_step(self.evidence(("pending", "failure"))).signal, Signal.FAILED)

    def test_two_cycles_are_sequential_requests_not_claimed_results(self):
        self.assertEqual(len(cycle_requests(2)), 2)
        with self.assertRaises(ValueError):
            cycle_requests(3)
        with self.assertRaises(ValueError):
            cycle_requests(True)


if __name__ == "__main__":
    unittest.main()
