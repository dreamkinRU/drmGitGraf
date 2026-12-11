import unittest
from types import SimpleNamespace
from dataclasses import replace
from drmgitgraf.readiness_evidence import ObservedCheck,verify_check,review_observed

class ObservedTests(unittest.TestCase):
    def test_exact_identity_and_runtime_blocker(self):
        h,s,t="a"*40,"b"*40,"c"*40
        claim=ObservedCheck("structural",h,s,t,1,2)
        run=dict(id=1,head_sha=h,status="completed",conclusion="success")
        job=dict(id=2,run_id=1,head_sha=h,status="completed",conclusion="success",name="compare")
        source=dict(sha=s,tree=dict(sha=t))
        log="2026-12-11T20:04:35.1841626Z IPC_STRUCTURAL_MATCH 4 declarations; runtime not verified"
        self.assertEqual(verify_check(claim,run,job,h,source,log),claim)
        for bad in (replace(claim,source_head=h),replace(claim,job_id=3),replace(claim,collector_head=s)):
            with self.assertRaises(ValueError):
                verify_check(bad,run,job,h,source,log)
        run.update(workflow_id=450309263,path=".github/workflows/ipc-structural.yml",run_attempt=1)
        result=review_observed(SimpleNamespace(blockers=(),ready_for_host_review=True),[(claim,run,job,log)],h,source,dict(sha=h,tree=dict(sha='d'*40)))
        self.assertIn("IPC runtime evidence incomplete",result.blockers)
        self.assertFalse(result.publishable)
        self.assertNotIn("structural evidence incomplete",result.blockers)
