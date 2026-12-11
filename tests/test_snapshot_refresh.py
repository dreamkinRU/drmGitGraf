import unittest
from drmgitgraf.snapshot_refresh import refresh_graph
from drmgitgraf.manifest_graph import blob_sha

class RefreshTests(unittest.TestCase):
    def test_refresh_and_stale(self):
        content = '[workspace]\nmembers=[]\n'
        snapshot = {'source_sha':'a'*40, 'workspace_roots':[''],
                    'manifests':{'Cargo.toml':{'content':content,'blob_sha':blob_sha(content)}}}
        self.assertEqual(refresh_graph(snapshot,'a'*40).source_sha,'a'*40)
        with self.assertRaises(ValueError):
            refresh_graph(snapshot,'b'*40)
