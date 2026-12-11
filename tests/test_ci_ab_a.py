import unittest
from drmgitgraf.dependency_graph import clean_path

class CIAB_A(unittest.TestCase):
    def test_normal_path_preserved(self):
        self.assertEqual(clean_path('crates/core/src/lib.rs'), 'crates/core/src/lib.rs')
