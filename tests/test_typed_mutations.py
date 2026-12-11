import unittest
from dataclasses import replace
from drmgitgraf.typed_ipc import Contract,compare_contracts

class TypedMutationTests(unittest.TestCase):
    def test_signature_mutations(self):
        base=Contract("read_history",(("sessionId","string"),("limit","u32"),("after","optional-string")),"HistoryItem[]")
        mutants=[replace(base,name="read_other"),replace(base,result="HistoryItem"),
                 replace(base,arguments=base.arguments[:-1]),
                 replace(base,arguments=(("session_id","string"),)+base.arguments[1:]),
                 replace(base,arguments=(base.arguments[0],("limit","string"),base.arguments[2]))]
        for mutant in mutants:
            with self.subTest(mutant=mutant):
                self.assertTrue(compare_contracts([base],[mutant]))
        self.assertEqual(compare_contracts([base],[replace(base,arguments=tuple(reversed(base.arguments)))]),())
