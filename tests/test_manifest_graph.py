import json
from pathlib import Path
import unittest
from drmgitgraf.manifest_graph import build_graph, blob_sha, relative_directory

SHA = 'a' * 40


def entry(content):
    return {'blob_sha': blob_sha(content), 'content': content}


def fixture(*, with_upstream=True):
    files = {
        'Cargo.toml': entry('[workspace]\nmembers = ["crates/base", "crates/consumer"]\n'),
        'crates/base/Cargo.toml': entry('[package]\nname="base"\nversion="0.0.0"\n'),
        'crates/consumer/Cargo.toml': entry('''[package]
name="consumer"
version="0.0.0"
[dependencies]
renamed = { package="base", path="../base", optional=true }
[target.'cfg(windows)'.dev-dependencies]
windows_base = { package="base", path="../base" }
[build-dependencies]
build_base = { package="base", path="../base" }
'''),
        'tools/llama-native/Cargo.toml': entry('''[workspace]
[package]
name="native"
version="0.0.0"
[dependencies]
consumer={path="../../crates/consumer"}
'''),
        'apps/desktop/src-tauri/Cargo.toml': entry('[workspace]\n[package]\nname="desktop"\nversion="0.0.0"\n'),
        'tools/sandbox-compat/Cargo.toml': entry('''[workspace]
[package]
name="sandbox"
version="0.0.0"
[target.'cfg(windows)'.dependencies]
upstream={path="upstream"}
'''),
    }
    if with_upstream:
        files['tools/sandbox-compat/upstream/Cargo.toml'] = entry('''[package]
name="upstream"
version="0.0.0"
''')
        # Nested upstream is a separate Cargo workspace not listed as a root; it
        # MUST be resolved explicitly instead of being silently considered safe.
    return {'source_sha': SHA, 'manifests': files}


class ManifestTests(unittest.TestCase):
    def test_strict_git_content_hash(self):
        obj = fixture()
        obj['manifests']['Cargo.toml']['content'] += '# tampered\n'
        with self.assertRaisesRegex(ValueError, 'blob SHA mismatch'):
            build_graph(obj)

    def test_target_optional_build_and_cross_workspace_edges(self):
        graph = build_graph(fixture())
        edges = [e for e in graph.edges if e.source == 'crates/consumer']
        self.assertEqual(len(edges), 3)
        self.assertEqual({e.kind for e in edges}, {'dependencies', 'dev-dependencies', 'build-dependencies'})
        self.assertEqual({e.selector for e in edges}, {'all', 'cfg(windows)'})
        self.assertTrue(any(e.optional for e in edges))
        self.assertTrue(any(e.source == 'tools/llama-native' and e.target == 'crates/consumer' for e in graph.edges))

    def test_missing_upstream_forces_all_packages(self):
        graph = build_graph(fixture(with_upstream=False))
        self.assertTrue(any('upstream' in issue for issue in graph.unresolved))
        selection = graph.affected(('crates/base/src/lib.rs',))
        self.assertTrue(selection.conservative)
        self.assertEqual(len(selection.directories), 5)

    def test_unassigned_dependency_forces_conservative_scope(self):
        graph = build_graph(fixture())
        self.assertTrue(any('upstream' in issue for issue in graph.unresolved))
        self.assertTrue(graph.affected(('crates/base/src/lib.rs',)).conservative)

    def test_reverse_closure_without_missing_ups(self):
        obj = fixture(with_upstream=False)
        obj['manifests']['tools/sandbox-compat/Cargo.toml'] = entry('[workspace]\n[package]\nname="sandbox"\nversion="0.0.0"\n')
        graph = build_graph(obj)
        self.assertFalse(graph.unresolved, graph.unresolved)
        selection = graph.affected(('crates/base/src/lib.rs',))
        self.assertFalse(selection.conservative)
        self.assertEqual(set(selection.directories), {'crates/base', 'crates/consumer', 'tools/llama-native'})

    def test_unmapped_files_expand_to_all(self):
        obj = fixture(with_upstream=False)
        obj['manifests']['tools/sandbox-compat/Cargo.toml'] = entry('[workspace]\n[package]\nname="sandbox"\nversion="0.0.0"\n')
        graph = build_graph(obj)
        self.assertTrue(graph.affected(('unknown/feature.rs',)).conservative)
        self.assertTrue(graph.affected(('crates/base/Cargo.toml',)).conservative)

    def test_outside_repository_path_rejected(self):
        with self.assertRaises(ValueError):
            relative_directory('tools/llama-native', '../../../outside')

    def test_incomplete_root_fails_conservatively(self):
        obj = fixture()
        del obj['manifests']['Cargo.toml']
        graph = build_graph(obj)
        self.assertTrue(graph.unresolved)

    def test_pinned_real_cargo_snapshot(self):
        location = Path(__file__).resolve().parents[1] / 'data' / 'observed-cargo-manifests.json'
        if not location.exists():
            self.skipTest('real snapshot not yet materialized in isolated local test tree')
        observed = json.loads(location.read_text(encoding='utf-8'))
        graph = build_graph(observed)
        self.assertEqual(observed['source_sha'], '242bb0c319d53dee7f1dd4ca12cdecb2a9a902a0')
        self.assertEqual(len(graph.nodes), 11)
        self.assertTrue(any(e.source == 'tools/llama-native' and e.target == 'crates/drm-llm' for e in graph.edges))
        self.assertTrue(any(e.source == 'apps/desktop/src-tauri' and e.target == 'crates/drm-composition' for e in graph.edges))
        self.assertTrue(any('upstream' in problem for problem in graph.unresolved))
        self.assertTrue(graph.affected(('crates/drm-contracts/src/lib.rs',)).conservative)

if __name__ == '__main__':
    unittest.main()
