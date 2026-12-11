"""Negative provenance and scoped runtime gates with GitHub-shaped fixtures."""
import unittest
from dataclasses import replace
from types import SimpleNamespace
from drmgitgraf.readiness_evidence import ObservedCheck, review_observed
from drmgitgraf.provenance import verify_kind, runtime_status, WORKFLOW_SOURCES

class ObservedEnginesTests(unittest.TestCase):
    def fixtures(self, kind="runtime"):
        collector=dict(sha="a"*40,tree=dict(sha="b"*40))
        studio=dict(sha="c"*40,tree=dict(sha="d"*40))
        source=studio if kind in ("runtime","structural") else collector
        wid,path,name=WORKFLOW_SOURCES[kind]
        claim=ObservedCheck(kind,collector["sha"],source["sha"],source["tree"]["sha"],101,201)
        run=dict(id=101,head_sha=collector["sha"],status="completed",conclusion="success",workflow_id=wid,path=path,run_attempt=1)
        job=dict(id=201,run_id=101,head_sha=collector["sha"],status="completed",conclusion="success",name=name)
        log="2026-12-11T23:21:04.1354189Z IPC_WEBVIEW_PROBE_PASS status hardware history-errors; cancellation and history-success unverified"
        return claim,run,job,log,collector,studio

    def test_scoped_webview_runtime_and_blockers(self):
        claim,run,job,log,collector,studio=self.fixtures()
        status=runtime_status(claim,run,job,log,collector,studio)
        self.assertTrue(status.observed and status.read_only_diagnostics)
        self.assertFalse(status.history_success_verified or status.cancellation_verified)
        target=SimpleNamespace(blockers=(),ready_for_host_review=True)
        result=review_observed(target,[(claim,run,job,log)],collector["sha"],studio,collector)
        self.assertNotIn("IPC runtime evidence incomplete",result.blockers)
        self.assertIn("IPC successful-history evidence incomplete",result.blockers)
        self.assertIn("IPC cancellation command absent in pinned Studio",result.blockers)
        self.assertFalse(result.publishable)

    def test_runtime_rejects_workflow_marker_and_stale_head(self):
        claim,run,job,log,collector,studio=self.fixtures()
        for bad in (dict(run,workflow_id=0),dict(run,path=".github/workflows/model-checks.yml"),dict(run,run_attempt=0),dict(run,head_sha="e"*40)):
            with self.assertRaises(ValueError):
                runtime_status(claim,bad,job,log,collector,studio)
        with self.assertRaises(ValueError):
            runtime_status(claim,run,job,log.replace("IPC_WEBVIEW_PROBE_PASS","IPC_WEBVIEW_PROBE_FAIL"),collector,studio)
        with self.assertRaises(ValueError):
            runtime_status(replace(claim,source_head=collector["sha"]),run,job,log,collector,studio)

    def test_each_kind_requires_matching_workflow(self):
        for kind in ("structural","mutation","benchmark"):
            claim,run,job,log,collector,studio=self.fixtures(kind)
            with self.assertRaisesRegex(ValueError,"workflow identity mismatch"):
                verify_kind(claim,dict(run,workflow_id=999),job,log,collector,studio)
