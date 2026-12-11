import unittest
from drmgitgraf.structural_ipc import compare_structures,NAMES

class StructuralTests(unittest.TestCase):
    def test_source_mutations(self):
        rust="\n".join('#[derive(Serialize)]\n#[serde(rename_all = "camelCase")]\nstruct '+n+' { some_field: Option<String>, }' for n in NAMES)
        ts="\n".join("type "+n+" = { someField: string | null };" for n in NAMES)
        self.assertEqual(compare_structures(rust,ts),())
        for mutant in (ts.replace("string | null","string",1),ts.replace("someField","otherField",1),ts.replace("string | null","number | null",1)):
            self.assertTrue(compare_structures(rust,mutant))
        with self.assertRaises(ValueError):
            compare_structures(rust.replace("camelCase","snake_case",1),ts)
