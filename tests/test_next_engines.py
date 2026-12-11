import unittest
from drmgitgraf.technical_readiness import assess
from drmgitgraf.release_readiness import Readiness
from drmgitgraf.recovery import recover
from drmgitgraf.flow import Evidence
from drmgitgraf.ci_reuse import reusable

class NextEnginesTests(unittest.TestCase):
    def test_technical_status(self):
        self.assertTrue(assess(Readiness(())).technically_ready)
        self.assertFalse(assess(Readiness(())).release_authorized)
        self.assertFalse(assess(Readiness(("runtime",))).technically_ready)

    def test_recovery(self):
        self.assertEqual(recover(Evidence("a","b",()),"b"),"verify_published_commit")
        self.assertEqual(recover(Evidence("a","b",())),"reconcile_without_force")
        self.assertEqual(recover(Evidence("a","a",("pending",))),"wait_without_duplicate_run")

    def test_reuse(self):
        a=dict(tree="a",workflow_digest="b",source_tree="c",environment_digest="d",workflow_id=1,workflow_path=".github/workflows/model.yml",run_id=1,job_id=2,head="a"*40,status="completed",conclusion="success",check="model")
        self.assertTrue(reusable(a,a,"model"))
        self.assertFalse(reusable(a,dict(a,tree="x"),"model"))
        self.assertFalse(reusable(a,dict(a,environment_digest=None),"model"))
