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

    def test_prepared_manifest(self):
        import tomllib
        from pathlib import Path
        from test_upstream_and_metadata import observed_upstream
        from drmgitgraf.snapshot_refresh import model_prepared_manifest
        script = (Path(__file__).resolve().parents[1] / 'data/observed-native-fixture.txt').read_text(encoding='utf-8')
        model = tomllib.loads(model_prepared_manifest(observed_upstream(), script))
        self.assertEqual(model['features']['drm-native-fixture'], [])
        self.assertEqual(model['dependencies']['drm-llm']['path'], '../../../crates/drm-llm')

    def test_tampered_script(self):
        from test_upstream_and_metadata import observed_upstream
        from drmgitgraf.snapshot_refresh import model_prepared_manifest
        with self.assertRaises(ValueError):
            model_prepared_manifest(observed_upstream(), 'tampered')

    def test_modeled_edge_is_not_resolver_evidence(self):
        import json
        from pathlib import Path
        from test_upstream_and_metadata import observed_upstream
        from drmgitgraf.snapshot_refresh import refresh_with_prepared_sandbox
        data = Path(__file__).resolve().parents[1] / 'data'
        snapshot = json.loads((data / 'observed-cargo-manifests.json').read_text())
        script = (data / 'observed-native-fixture.txt').read_text(encoding='utf-8')
        graph, modeled = refresh_with_prepared_sandbox(snapshot, snapshot['source_sha'], observed_upstream(), script)
        self.assertEqual(len(modeled), 1)
        self.assertEqual(modeled[0].target, 'crates/drm-llm')
        self.assertIn(modeled[0], graph.edges)
        self.assertTrue(graph.unresolved)
        self.assertTrue(graph.affected(('crates/drm-llm/src/lib.rs',)).conservative)
