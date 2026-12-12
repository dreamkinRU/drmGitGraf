"""Check scoped instrumented WebView history acceptance without release authority."""
import unittest
from types import SimpleNamespace
from dataclasses import replace
from drmgitgraf.provenance import runtime_status
from drmgitgraf.readiness_evidence import ObservedCheck,review_observed
from drmgitgraf.technical_readiness import assess_observed

class HistoryEvidenceTests(unittest.TestCase):
    def evidence(self):
        collector=dict(sha="a"*40,tree=dict(sha="b"*40))
        studio=dict(sha="c"*40,tree=dict(sha="d"*40))
        claim=ObservedCheck("runtime",collector["sha"],studio["sha"],studio["tree"]["sha"],101,201)
        run=dict(id=101,head_sha=collector["sha"],status="completed",conclusion="success",
                 workflow_id=450484961,path=".github/workflows/ipc-runtime.yml",run_attempt=1)
        job=dict(id=201,run_id=101,head_sha=collector["sha"],status="completed",conclusion="success",name="runtime")
        log=("2026-12-11T00:00:00Z IPC_HISTORY_FIXTURE_SEEDED session=probe-history-ready generation=probe-generation-1 schema=v2\n"
             "2026-12-11T00:01:00Z IPC_WEBVIEW_HISTORY_PASS status hardware history-errors history-success pagination; cancellation unverified")
        return collector,studio,claim,run,job,log

    def test_scoped_success_removes_only_history_blocker(self):
        collector,studio,claim,run,job,log=self.evidence()
        result=runtime_status(claim,run,job,log,collector,studio)
        self.assertTrue(result.history_success_verified)
        self.assertFalse(result.cancellation_verified)
        target=SimpleNamespace(blockers=(),ready_for_host_review=True)
        status=review_observed(target,((claim,run,job,log),),collector["sha"],studio,collector)
        self.assertNotIn("IPC successful-history evidence incomplete",status.blockers)
        self.assertIn("IPC cancellation command absent in pinned Studio",status.blockers)
        self.assertIn("structural evidence incomplete",status.blockers)
        technical=assess_observed(target,((claim,run,job,log),),collector,studio)
        self.assertNotIn("IPC successful-history evidence incomplete",technical.blockers)
        self.assertFalse(technical.technically_ready)
        self.assertFalse(technical.release_authorized)

    def test_reject_marker_only_fake_source_and_stale_runtime(self):
        collector,studio,claim,run,job,log=self.evidence()
        for bad in (log.splitlines()[-1], log.replace("IPC_HISTORY_FIXTURE_SEEDED", "IPC_HISTORY_FIXTURE_FAILED")):
            with self.assertRaises(ValueError):
                runtime_status(claim,run,job,bad,collector,studio)
        with self.assertRaises(ValueError):
            runtime_status(claim,dict(run,head_sha="z"*40),job,log,collector,studio)
        with self.assertRaises(ValueError):
            runtime_status(replace(claim,source_tree="f"*40),run,job,log,collector,studio)
