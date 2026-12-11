import unittest
from drmgitgraf.contract_registry import validate_transition, affected_contracts


def row(test="test_a.Case.test_contract", kind="invariant", version=1, guarantee="reject stale HEAD"):
    return {"test": test, "kind": kind, "sources": ["drmgitgraf/contract_registry.py"],
            "contract": "HEAD-001", "version": version, "guarantee": guarantee}


class ContractMigrationTests(unittest.TestCase):
    def test_unchanged_contract_is_compatible(self):
        data = {"schema": 1, "tests": [row()]}
        self.assertTrue(validate_transition(data, data))

    def test_changed_guarantee_requires_version_and_approval(self):
        before = {"schema": 1, "tests": [row()]}
        after = {"schema": 1, "tests": [row(version=2, guarantee="reject stale HEAD and blobs")]}
        with self.assertRaises(ValueError):
            validate_transition(before, after)
        migration = {"test": row()["test"], "from_version": 1, "to_version": 2,
                     "approval_ref": "approved-review-42", "reason": "extended stale proof"}
        self.assertTrue(validate_transition(before, after, (migration,)))

    def test_invariant_downgrade_and_version_regression_block(self):
        before = {"schema": 1, "tests": [row(version=2)]}
        for change in (row(kind="review", version=3), row(version=1)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_transition(before, {"schema": 1, "tests": [change]})

    def test_unregistered_removal_and_duplicate_block(self):
        before = {"schema": 1, "tests": [row()]}
        with self.assertRaises(ValueError):
            validate_transition(before, {"schema": 1, "tests": []})
        with self.assertRaises(ValueError):
            validate_transition(before, {"schema": 1, "tests": [row(), row()]})

    def test_semantics_never_skip_implementation_or_experiment(self):
        rows = ({"test": "a", "kind": "implementation", "sources": ["drmgitgraf/flow.py"]},
                {"test": "b", "kind": "experiment", "sources": ["drmgitgraf/flow.py"]})
        self.assertEqual(affected_contracts(rows, ("README.md",)), ("a", "b"))

    def test_orphan_fields_and_unused_approval(self):
        data = {"schema": 1, "tests": [row()]}
        orphan = row()
        del orphan["contract"]
        with self.assertRaises(ValueError):
            validate_transition(data, {"schema": 1, "tests": [orphan]})
        approval = {"test": row()["test"], "from_version": 1, "to_version": 2,
                    "approval_ref": "review", "reason": "unused"}
        with self.assertRaises(ValueError):
            validate_transition(data, data, (approval,))
