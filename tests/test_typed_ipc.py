import unittest
from drmgitgraf.typed_ipc import Contract,compare_contracts
from drmgitgraf.release_readiness import review
from types import SimpleNamespace
from unittest.mock import patch

class TypedTests(unittest.TestCase):
    def test_signature_differential(self):
        a=Contract("load",(("path","string"),),"bool")
        b=Contract("load",(("path","number"),),"bool")
        self.assertEqual(compare_contracts([a],[a]),())
        self.assertEqual(compare_contracts([a],[b]),("load",))
        self.assertEqual(compare_contracts([a],[]),("load",))
        with self.assertRaises(ValueError):
            compare_contracts([a,a],[a])
    def test_release_gate_never_authorizes(self):
        target=SimpleNamespace(blockers=("Cargo absent",),ready_for_host_review=False)
        r=review(target,(),True,True,True)
        self.assertIn("Cargo absent",r.blockers)
        self.assertFalse(r.publishable)
        self.assertFalse(review(SimpleNamespace(blockers=(),ready_for_host_review=True),(),True,True,True).publishable)
