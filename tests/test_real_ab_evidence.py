import json
from pathlib import Path
import unittest

class RealABEvidenceTests(unittest.TestCase):
    def test_pinned_actions_results_are_separate_from_simulation(self):
        path = Path(__file__).resolve().parents[1] / 'data' / 'ci-ab-results.json'
        if not path.exists():
            self.skipTest('GitHub real CI evidence fixture not materialized locally')
        data = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(data['kind'], 'REAL_GITHUB_ACTIONS_OBSERVED')
        self.assertEqual(data['identical_final_tree'], 'aea7074c5ab265e9d005145693c9e533239f8b18')
        seq = data['sequential']
        rolled = data['rollup']
        self.assertEqual(len(seq), 4)
        self.assertEqual(len(rolled), 1)
        self.assertTrue(all(x['conclusion'] == 'success' for x in seq + rolled))
        self.assertEqual([x['elapsed_seconds'] for x in seq], [14, 18, 18, 17])
        self.assertEqual(rolled[0]['elapsed_seconds'], 17)
        self.assertEqual(sum(x['elapsed_seconds'] for x in seq) - rolled[0]['elapsed_seconds'], 50)
        self.assertEqual([x['tests'] for x in seq], [56, 57, 58, 59])
        self.assertEqual(rolled[0]['tests'], 59)

if __name__ == '__main__':
    unittest.main()
