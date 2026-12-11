import unittest
from drmgitgraf.ci_metrics import run_timing, estimate_log_spans


class MetricsTests(unittest.TestCase):
    def test_metadata_durations(self):
        x = run_timing('2026-12-11T00:00:00Z', '2026-12-11T00:00:02Z', '2026-12-11T00:01:02Z')
        self.assertEqual((x.queued_seconds, x.elapsed_seconds, x.total_seconds), (2, 60, 62))

    def test_log_span_is_only_estimate(self):
        log = '2026-12-11T00:00:00Z ##[group]Run cargo test\n2026-12-11T00:00:03Z ##[group]Run cargo fmt'
        self.assertEqual(estimate_log_spans(log)[0].estimated_seconds, 3)
        self.assertEqual(len(estimate_log_spans(log)), 1)

    def test_invalid_time(self):
        with self.assertRaises(ValueError):
            run_timing('2026-12-11T00:00:02Z', '2026-12-11T00:00:00Z', '2026-12-11T00:01:02Z')


if __name__ == '__main__':
    unittest.main()
