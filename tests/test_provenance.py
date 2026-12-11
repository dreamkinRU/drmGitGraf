import unittest
from drmgitgraf.provenance import verify_kind
from drmgitgraf.readiness_evidence import ObservedCheck

class ProvenanceTests(unittest.TestCase):
    def test_kind_source_binding(self):
        collector=dict(sha="collector",tree=dict(sha="ct"))
        studio=dict(sha="studio",tree=dict(sha="st"))
        run=dict(id=1,head_sha="collector",status="completed",conclusion="success",workflow_id=450089351,path=".github/workflows/model-checks.yml",run_attempt=1)
        job=dict(id=2,run_id=1,head_sha="collector",status="completed",conclusion="success",name="pure-model")
        log="test_source_mutations (x) ... ok\ntest_signature_mutations (x) ... ok"
        good=ObservedCheck("mutation","collector","collector","ct",1,2)
        self.assertEqual(verify_kind(good,run,job,log,collector,studio),good)
        bad=ObservedCheck("mutation","collector","studio","st",1,2)
        with self.assertRaises(ValueError):
            verify_kind(bad,run,job,log,collector,studio)
