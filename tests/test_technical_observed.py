"""Technical status is evidence-bound, not a release decision."""
import unittest
from types import SimpleNamespace
from drmgitgraf.technical_readiness import assess_observed
from drmgitgraf.readiness_evidence import ObservedCheck
from drmgitgraf.flow import CheckEvidence
from drmgitgraf.preflight import WORKFLOWS

class TechnicalObservedTests(unittest.TestCase):
    def fixtures(self):
        collector=dict(sha="a"*40,tree=dict(sha="b"*40))
        studio=dict(sha="c"*40,tree=dict(sha="d"*40))
        claim=ObservedCheck("runtime",collector["sha"],studio["sha"],studio["tree"]["sha"],101,201)
        run=dict(id=101,head_sha=collector["sha"],status="completed",conclusion="success",
                 workflow_id=450484961,path=".github/workflows/ipc-runtime.yml",run_attempt=1)
        job=dict(id=201,run_id=101,head_sha=collector["sha"],status="completed",conclusion="success",name="runtime")
        log="2026-12-11T23:21:04.1354189Z IPC_WEBVIEW_PROBE_PASS status hardware history-errors; cancellation and history-success unverified"
        target=SimpleNamespace(blockers=(),ready_for_host_review=True)
        return collector,studio,(claim,run,job,log),target

    def test_scoped_runtime_with_all_studio_gates_still_blocks_release(self):
        collector,studio,capture,target=self.fixtures()
        gates=tuple(CheckEvidence(name,studio["sha"],"success") for name in WORKFLOWS)
        result=assess_observed(target,(capture,),collector,studio,gates)
        self.assertEqual(result.verified_evidence,("runtime",))
        # Synthetic CheckEvidence is NOT independently fetched GitHub evidence.
        self.assertEqual(result.studio_ci_state,"unknown")
        self.assertIn("seven Studio platform CI gates not independently verified",result.blockers)
        self.assertIn("IPC successful-history evidence incomplete",result.blockers)
        self.assertIn("IPC cancellation command absent in pinned Studio",result.blockers)
        self.assertFalse(result.technically_ready or result.release_authorized)

    def test_missing_studio_gates_and_stale_runtime_provenance(self):
        collector,studio,capture,target=self.fixtures()
        result=assess_observed(target,(capture,),collector,studio)
        self.assertEqual(result.studio_ci_state,"unknown")
        self.assertIn("seven Studio platform CI gates not independently verified",result.blockers)
        stale=dict(collector,sha="e"*40)
        result=assess_observed(target,(capture,),stale,studio)
        self.assertNotIn("runtime",result.verified_evidence)
        self.assertIn("IPC runtime evidence incomplete",result.blockers)
        self.assertFalse(result.technically_ready)
