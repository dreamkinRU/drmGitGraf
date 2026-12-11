import unittest
from pathlib import Path
from drmgitgraf.contract_registry import validate_registry

class RegistryTests(unittest.TestCase):
    def test_coverage(self):
        root = Path(__file__).resolve().parents[1]
        suite = unittest.defaultTestLoader.discover(str(root / 'tests'))
        self.assertTrue(validate_registry(root, suite))
