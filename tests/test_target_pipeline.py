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

    def candidate(self, head=SOURCE_COMMIT, source=None, extra=(), **kwargs):
        first = blob_sha('old')
        return plan_final_target(
            (Change('first', ('crates/base/src/lib.rs',)),),
            (Edit('first', 'crates/base/src/lib.rs', first, 'new'),),
            {'crates/base/src/lib.rs':first}, SOURCE_COMMIT, head,
            ('crates/base/src/lib.rs',),
            source if source is not None else self.snapshot(),
            frozenset({'cargo'}), extra, **kwargs)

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

    def test_unverified_full_metadata_is_not_observation(self):
        raw = {'version':1,'packages':[{'id':'p'}],
               'resolve':{'nodes':[{'id':'p','features':[],'deps':[]}]}}
        result = self.candidate(full_metadata=raw)
        self.assertIsNone(result.resolution)
        self.assertTrue(any('resolver provenance invalid' in b for b in result.blockers))
        self.assertFalse(result.publishable)

    def test_attested_resolver_does_not_waive_other_workspaces(self):
        from drmgitgraf.resolution_evidence import metadata_digest
        snap = self.snapshot()
        snap['tree_sha'] = 'b'*40
        raw = {'format_version':1,'packages':[{'id':'p'}],
               'resolve':{'nodes':[{'id':'p','features':[],'deps':[]}]}}
        evidence = {'kind':'ACTUAL_CARGO_METADATA_RESOLVED_FROM_GITHUB_CI',
                    'source_sha':SOURCE_COMMIT,'tree_sha':snap['tree_sha'],
                    'workspace':'','run_id':1,'job_id':2,
                    'cargo_version':'cargo 1.90','rustc_version':'rustc 1.90',
                    'runner_os':'Linux',
                    'command':['cargo','metadata','--locked','--format-version','1'],
                    'metadata':raw,'metadata_sha256':metadata_digest(raw)}
        job = {'run_id':1,'job_id':2,'head_sha':SOURCE_COMMIT,
               'conclusion':'success','metadata_sha256':metadata_digest(raw)}
        result = self.candidate(source=snap, full_metadata=evidence, observed_job=job)
        self.assertIsNotNone(result.resolution)
        self.assertFalse(result.ready_for_host_review)
        self.assertEqual(result.required_ci, WORKFLOWS)

    def test_ipc_inventory_does_not_bypass_typechecks(self):
        from drmgitgraf.manifest_graph import blob_sha
        rust = '#[tauri::command]\nfn load_model() {}\nfn main(){tauri::generate_handler![load_model];}'
        ts = "invoke('load_model')"
        inventory = {'source_sha':SOURCE_COMMIT,'files':{
            'apps/desktop/src/App.ts':{'content':ts,'blob_sha':blob_sha(ts)},
            'apps/desktop/src-tauri/src/lib.rs':{'content':rust,'blob_sha':blob_sha(rust)}}}
        result = self.candidate(ipc_snapshot=inventory)
        self.assertTrue(result.ipc.matched)
        self.assertFalse(result.publishable)
        self.assertTrue(any('runtime checks absent' in b for b in result.blockers))

    def test_forecast_integration_preserves_blockers(self):
        result = self.candidate()
        self.assertEqual(len(result.forecasts), 5)
        self.assertIn('IPC snapshot absent; typed IPC evidence required', result.blockers)
        for preview in result.forecasts:
            self.assertFalse(preview.publication_allowed)
            self.assertTrue(set(result.blockers) <= set(preview.conditions))
        stale = self.candidate(head='0'*40)
        self.assertTrue(all(p.route == 'refresh_head_and_sources' for p in stale.forecasts))
        self.assertEqual(stale.required_ci, WORKFLOWS)

    def test_integrated_advisory_reuse_and_recovery(self):
        name=WORKFLOWS[0]
        record=dict(tree="a",workflow_digest="b",source_tree="c",environment_digest="d",workflow_id=1,workflow_path=".github/workflows/model.yml",run_id=1,job_id=2,head="a"*40,status="completed",conclusion="success",check=name)
        result=self.candidate(reuse_candidates=((name,record,record),))
        self.assertEqual(result.reusable_checks,(name,))
        self.assertEqual(result.required_ci,WORKFLOWS)
        self.assertFalse(result.technical_status.technically_ready)
        self.assertFalse(result.technical_status.release_authorized)
        self.assertEqual(self.candidate(head='0'*40).recovery_action,"reconcile_without_force")

    def test_cancellation_inventory_keeps_all_seven_required_ci(self):
        from drmgitgraf.cancellation_inventory import CancellationInventory
        observed=CancellationInventory(False,False,False,False,False,True,True)
        result=self.candidate(cancellation_inventory=observed)
        self.assertIs(result.cancellation_inventory,observed)
        self.assertEqual(result.required_ci,WORKFLOWS)
        self.assertIn("cancellation dto incomplete",result.technical_status.blockers)
        self.assertIn("IPC cancellation command absent in pinned Studio",result.technical_status.blockers)
        self.assertFalse(result.technical_status.technically_ready)
        self.assertFalse(result.technical_status.release_authorized)

    def test_readiness_pipeline_preserves_runtime_blocker(self):
        result = self.candidate()
        self.assertIn('IPC runtime evidence incomplete', result.readiness.blockers)
        self.assertTrue(set(result.blockers) <= set(result.readiness.blockers))
        self.assertFalse(result.readiness.publishable)


if __name__ == '__main__':
    unittest.main()
