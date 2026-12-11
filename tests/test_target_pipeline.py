import unittest
from drmgitgraf.dependency_graph import Change
from drmgitgraf.manifest_graph import blob_sha
from drmgitgraf.patch_plan import Edit
from drmgitgraf.target_pipeline import plan_final_target
from drmgitgraf.preflight import WORKFLOWS
from drmgitgraf.sandbox_upstream import SOURCE_COMMIT, SOURCE_REPOSITORY


class TargetPipelineTests(unittest.TestCase):
    def snapshot(self):
        toml = '[workspace]\nmembers=["crates/base"]\n'
        pkg = '[package]\nname="base"\nversion="0.0.0"\n'
        return {'repo':SOURCE_REPOSITORY, 'source_sha':SOURCE_COMMIT,
                'workspace_roots':[''], 'manifests':{
                    'Cargo.toml':{'content':toml,'blob_sha':blob_sha(toml)},
                    'crates/base/Cargo.toml':{'content':pkg,'blob_sha':blob_sha(pkg)},
                }}

    def candidate(self, head=SOURCE_COMMIT, source=None, extra=()):
        first = blob_sha('old')
        return plan_final_target(
            (Change('first', ('crates/base/src/lib.rs',)),),
            (Edit('first', 'crates/base/src/lib.rs', first, 'new'),),
            {'crates/base/src/lib.rs':first}, SOURCE_COMMIT, head,
            ('crates/base/src/lib.rs',),
            source if source is not None else self.snapshot(),
            frozenset({'cargo'}), extra)

    def test_missing_metadata_forces_full_ci(self):
        r=self.candidate()
        self.assertFalse(r.publishable)
        self.assertFalse(r.ready_for_host_review)
        self.assertEqual(r.required_ci, WORKFLOWS)
        self.assertTrue(any('missing real Cargo metadata' in b for b in r.blockers))

    def test_stale_head_blocks(self):
        r=self.candidate(head='0'*40)
        self.assertTrue(any('HEAD mismatch' in b for b in r.blockers))
        self.assertEqual(r.required_ci, WORKFLOWS)

    def test_stale_unknown_graph_blocks(self):
        snapshot=self.snapshot()
        snapshot['manifests']['crates/base/Cargo.toml']['content'] += '# tampered'
        with self.assertRaises(ValueError):
            self.candidate(source=snapshot)

    def test_verifiable_metadata_allows_review_but_never_write_authority(self):
        metadata={'kind':'ACTUAL_CARGO_METADATA_NO_DEPS_FROM_GITHUB_CI_LOG',
                  'source_sha':SOURCE_COMMIT,'workspace':'','format_version':1,
                  'resolve_present':False,
                  'packages':[{'name':'base','directory':'crates/base','dependencies':[]}]}
        r=self.candidate(extra=(metadata,))
        self.assertFalse(r.ready_for_host_review, r.blockers)
        self.assertIn('full Cargo feature resolution not observed', r.blockers)
        self.assertFalse(r.publishable)
        self.assertEqual(r.required_ci, WORKFLOWS)
        self.assertFalse(r.metadata[0].full_resolution_verified)
        self.assertEqual(r.metadata[0].partial_verified, True)

    def test_metadata_inconsistent_reverts_full_ci(self):
        metadata={'kind':'ACTUAL_CARGO_METADATA_NO_DEPS_FROM_GITHUB_CI_LOG',
                  'source_sha':SOURCE_COMMIT,'workspace':'','format_version':1,
                  'resolve_present':False,'packages':[]}
        r=self.candidate(extra=(metadata,))
        self.assertEqual(r.required_ci, WORKFLOWS)
        self.assertTrue(any('metadata mismatch' in b for b in r.blockers))


if __name__ == '__main__':
    unittest.main()
