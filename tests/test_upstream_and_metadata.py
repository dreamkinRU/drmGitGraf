import json
from pathlib import Path
import unittest
from dataclasses import replace

from drmgitgraf.manifest_graph import blob_sha, build_graph
from drmgitgraf.metadata_compare import compare_metadata
from drmgitgraf.sandbox_upstream import (
    ExternalEvidence, add_verified_upstream, verify_pinned_upstream,
    SOURCE_COMMIT, SOURCE_REPOSITORY, WORKFLOW_BLOB_SHA,
    PREPARATION_BLOB_SHA, NATIVE_FIXTURE_BLOB_SHA, UPSTREAM_REPOSITORY, UPSTREAM_COMMIT,
    UPSTREAM_PATH, UPSTREAM_BLOB_SHA,
)

DATA = Path(__file__).resolve().parents[1] / 'data'


def entry(content):
    return {'blob_sha': blob_sha(content), 'content': content}


def pinned_snapshot():
    # Synthetic local source with the exact real first-party commit identity.
    return {
        'repo': SOURCE_REPOSITORY, 'source_sha': SOURCE_COMMIT,
        'workspace_roots': ['', 'apps/desktop/src-tauri', 'tools/llama-native', 'tools/sandbox-compat'],
        'manifests': {
            'Cargo.toml': entry('[workspace]\nmembers=["crates/base"]\n'),
            'crates/base/Cargo.toml': entry('[package]\nname="base"\nversion="0.0.0"\n'),
            'apps/desktop/src-tauri/Cargo.toml': entry('[workspace]\n[package]\nname="desktop"\nversion="0.0.0"\n'),
            'tools/llama-native/Cargo.toml': entry('[workspace]\n[package]\nname="native"\nversion="0.0.0"\n'),
            'tools/sandbox-compat/Cargo.toml': entry('[workspace]\n[package]\nname="sandbox"\nversion="0.0.0"\n[target.\'cfg(windows)\'.dependencies]\nsandboxrs-windows={path="upstream"}\n'),
        },
    }


def observed_upstream():
    data = json.loads((DATA / 'observed-sandbox-upstream.json').read_text())
    return ExternalEvidence(**{key: data[key] for key in ExternalEvidence.__dataclass_fields__})


class UpstreamAndMetadataTests(unittest.TestCase):
    def test_pinned_upstream_content_and_provenance(self):
        manifest = observed_upstream()
        self.assertEqual(verify_pinned_upstream(manifest)[0], UPSTREAM_PATH)
        self.assertEqual(blob_sha(manifest.upstream_manifest), UPSTREAM_BLOB_SHA)
        self.assertEqual(manifest.upstream_repository, UPSTREAM_REPOSITORY)
        self.assertEqual(manifest.upstream_commit, UPSTREAM_COMMIT)
        self.assertEqual(manifest.workflow_blob_sha, WORKFLOW_BLOB_SHA)
        self.assertEqual(manifest.preparation_blob_sha, PREPARATION_BLOB_SHA)
        self.assertEqual(manifest.native_fixture_blob_sha, NATIVE_FIXTURE_BLOB_SHA)

    def test_pinned_external_closes_one_path_edge(self):
        before = build_graph(pinned_snapshot())
        self.assertTrue(any('upstream' in x for x in before.unresolved))
        attached = add_verified_upstream(pinned_snapshot(), observed_upstream())
        after = build_graph(attached)
        self.assertTrue(any('prepared Sandbox' in x for x in after.unresolved))
        self.assertTrue(after.affected(('crates/base/src/lib.rs',)).conservative)
        self.assertEqual(len(after.nodes), len(before.nodes) + 1)
        self.assertTrue(any(e.source == 'tools/sandbox-compat' and e.target == 'tools/sandbox-compat/upstream' for e in after.edges))
        self.assertTrue(any(n.name == 'sandboxrs-windows' for n in after.nodes))

    def test_external_not_implicitly_trusted(self):
        base = pinned_snapshot()
        base['manifests'][UPSTREAM_PATH] = entry(observed_upstream().upstream_manifest)
        graph = build_graph(base)
        self.assertTrue(any('upstream' in issue for issue in graph.unresolved))

    def test_upstream_pin_or_manifest_tamper_fails(self):
        genuine = observed_upstream()
        for fake in (replace(genuine, upstream_commit='0'*40),
                     replace(genuine, upstream_repository='another/repository'),
                     replace(genuine, upstream_blob_sha='0'*40),
                     replace(genuine, upstream_manifest=genuine.upstream_manifest+'\n'),
                     replace(genuine, workflow_blob_sha='0'*40),
                     replace(genuine, preparation_blob_sha='0'*40),
                     replace(genuine, native_fixture_blob_sha='0'*40)):
            with self.subTest(fake=fake), self.assertRaises(ValueError):
                add_verified_upstream(pinned_snapshot(), fake)

    def test_source_commit_mismatch_fails(self):
        base = pinned_snapshot()
        base['source_sha'] = 'f'*40
        with self.assertRaises(ValueError):
            add_verified_upstream(base, observed_upstream())

    def test_bogus_external_attestation_remains_unresolved(self):
        attached = add_verified_upstream(pinned_snapshot(), observed_upstream())
        attached['external_manifests'][UPSTREAM_PATH]['commit'] = '0'*40
        result = build_graph(attached)
        self.assertTrue(result.unresolved)
        self.assertTrue(result.affected(('crates/base/src/lib.rs',)).conservative)

    def test_real_manifest_snapshot_and_root_metadata(self):
        real_manifest = DATA / 'observed-cargo-manifests.json'
        if not real_manifest.exists():
            self.skipTest('source snapshot not locally materialized; exercised in GitHub CI')
        snapshot = json.loads(real_manifest.read_text())
        graph = build_graph(snapshot)
        metadata = json.loads((DATA/'observed-cargo-metadata-root.json').read_text())
        compared = compare_metadata(graph, metadata)
        self.assertEqual(compared.workspace, '')
        self.assertEqual(compared.observed_package_count, 8)
        self.assertEqual(compared.observed_path_edges, 9)
        self.assertTrue(compared.partial_verified, compared.discrepancies)
        self.assertFalse(compared.full_resolution_verified)
        self.assertTrue(graph.unresolved)  # root metadata does NOT certify Sandbox
        updated = add_verified_upstream(snapshot, observed_upstream())
        resolved = build_graph(updated)
        self.assertEqual(len(resolved.nodes), 12)
        self.assertTrue(any('prepared Sandbox' in x for x in resolved.unresolved))
        self.assertTrue(any(e.target == 'tools/sandbox-compat/upstream' for e in resolved.edges))

    def test_metadata_source_mismatch_fails(self):
        graph = build_graph(pinned_snapshot())
        summary = {'kind':'ACTUAL_CARGO_METADATA_NO_DEPS_FROM_GITHUB_CI_LOG',
                   'source_sha':'0'*40, 'workspace':'', 'format_version':1,
                   'resolve_present':False, 'packages':[]}
        with self.assertRaises(ValueError):
            compare_metadata(graph, summary)

    def test_metadata_package_mismatch_blocks(self):
        graph = build_graph(pinned_snapshot())
        summary = {'kind':'ACTUAL_CARGO_METADATA_NO_DEPS_FROM_GITHUB_CI_LOG',
                   'source_sha':SOURCE_COMMIT, 'workspace':'', 'format_version':1,
                   'resolve_present':False, 'packages':[]}
        result = compare_metadata(graph, summary)
        self.assertFalse(result.partial_verified)
        self.assertIn('package set/name mismatch', result.discrepancies)

    def test_metadata_is_not_full_resolver_evidence(self):
        graph = build_graph(pinned_snapshot())
        summary = {'kind':'ACTUAL_CARGO_METADATA_NO_DEPS_FROM_GITHUB_CI_LOG',
                   'source_sha':SOURCE_COMMIT, 'workspace':'', 'format_version':1,
                   'resolve_present':False, 'packages':[{'name':'base','directory':'crates/base','dependencies':[]}]}
        result = compare_metadata(graph, summary)
        self.assertTrue(result.partial_verified)
        self.assertFalse(result.full_resolution_verified)


if __name__ == '__main__':
    unittest.main()
