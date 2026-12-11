import unittest
from drmgitgraf.recovery import recover_run, reconcile
from drmgitgraf.ci_reuse import queue_and_execution, reusable
from drmgitgraf.preflight import WORKFLOWS

class RecoveryObservedTests(unittest.TestCase):
    def test_existing_success_and_pending_are_never_restarted(self):
        head="a"*40
        run=dict(id=48896121886,head_sha=head,status="completed",conclusion="success")
        job=dict(id=150374965597,run_id=48896121886,head_sha=head,status="completed",conclusion="success")
        self.assertEqual(recover_run(head,run,[job]),"verify_published_commit")
        self.assertEqual(recover_run(head,dict(run,status="in_progress",conclusion=None),[dict(job,status="in_progress",conclusion=None)]),"wait_without_duplicate_run")
        self.assertEqual(recover_run("b"*40,run,[job]),"reconcile_without_force")
        self.assertEqual(recover_run(head,dict(run,status="completed",conclusion="failure"),[dict(job,conclusion="failure")]),"inspect_failure_logs")

    def test_commit_reconciliation_requires_observed_parent(self):
        parent="a"*40; intended="b"*40
        self.assertEqual(reconcile(intended,parent,intended),"fetch_intended_commit")
        self.assertEqual(reconcile(intended,parent,intended,dict(sha=intended,parents=[dict(sha=parent)])),"verify_published_commit")
        self.assertEqual(reconcile("c"*40,parent,intended),"reconcile_without_force")
        self.assertEqual(reconcile(parent,parent,intended),"publish_with_expected_sha_force_false")

    def test_elapsed_ci_wall_time_and_no_unproven_reuse(self):
        run=dict(id=48896121886,head_sha="a"*40,conclusion="success",created_at="2026-12-11T23:14:26Z")
        job=dict(run_id=48896121886,head_sha="a"*40,conclusion="success",started_at="2026-12-11T23:15:00Z",completed_at="2026-12-11T23:21:11Z")
        self.assertEqual(queue_and_execution(run,job),dict(queue_seconds=34.0,execution_seconds=371.0))
        candidate=dict(tree="a",workflow_digest="b",source_tree="c",environment_digest="d",workflow_id=1,workflow_path="wf",run_id=2,job_id=3,head="a"*40,check=WORKFLOWS[0],status="completed",conclusion="success")
        self.assertTrue(reusable(candidate,candidate,WORKFLOWS[0]))
        self.assertFalse(reusable(dict(candidate,head="b"*40),candidate,WORKFLOWS[0]))
        self.assertFalse(reusable(dict(candidate,run_id=None),candidate,WORKFLOWS[0]))
