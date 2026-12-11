import unittest
from drmgitgraf.dependency_graph import paths_overlap

class CIAB_B(unittest.TestCase):
    def test_ancestor_path_requires_reconciliation(self):
        self.assertTrue(paths_overlap('src', 'src/main.rs'))
