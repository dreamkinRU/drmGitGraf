import unittest
from drmgitgraf.dependency_inventory import collect_snapshot, inspect_declarations
from drmgitgraf.manifest_graph import blob_sha

class InventoryTests(unittest.TestCase):
    def test_features_and_missing_inputs(self):
        content = '[workspace]\n[package]\nname="base"\nversion="0.0.0"\n[features]\ndefault=["fast"]\nfast=[]\n[target."cfg(windows)".dependencies]\nserde="1"\n'
        sha = blob_sha(content)
        tree = {'truncated':False,'tree':[{'path':'Cargo.toml','type':'blob','mode':'100644','sha':sha}]}
        snapshot = collect_snapshot('a'*40, ('',), tree, lambda _:content)
        result = inspect_declarations(snapshot)
        self.assertIn(('Cargo.toml','default',('fast',)), result.features)
        self.assertIn(('Cargo.toml','cfg(windows)','dependencies','serde'), result.platform_dependencies)
        self.assertTrue(result.blockers)
        with self.assertRaises(ValueError):
            collect_snapshot('a'*40, ('',), dict(tree,truncated=True), lambda _:content)
        with self.assertRaises(ValueError):
            collect_snapshot('a'*40, ('',), tree, lambda _:content+'#tamper')
