"""Versioned test contracts and complete discovery coverage; NEVER waive CI."""
import json
from pathlib import Path
import unittest

KINDS = frozenset(("review", "invariant", "contract", "implementation", "migration", "experiment"))


def _ids(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _ids(item)
        else:
            yield item.id()


def _validate_rows(data):
    if type(data) is not dict or data.get("schema") != 1 or type(data.get("tests")) is not list:
        raise ValueError("invalid test registry schema")
    rows = data["tests"]
    ids = []
    contracts = {}
    for row in rows:
        if (type(row) is not dict or type(row.get("test")) is not str
                or not row["test"] or row.get("kind") not in KINDS
                or type(row.get("sources")) is not list or not row["sources"]
                or not all(type(s) is str and s.startswith("drmgitgraf/") and s.endswith(".py")
                            for s in row["sources"])):
            raise ValueError("invalid classification or sources")
        ids.append(row["test"])
        contract = row.get("contract")
        if contract is None and ("version" in row or "guarantee" in row):
            raise ValueError("orphan contract fields")
        if contract is not None:
            if (type(contract) is not str or not contract
                    or type(row.get("version")) is not int or row["version"] <= 0
                    or type(row.get("guarantee")) is not str or not row["guarantee"].strip()):
                raise ValueError("invalid versioned contract")
            identity = (row["version"], row["guarantee"])
            if contract in contracts and contracts[contract] != identity:
                raise ValueError("contradictory contract definitions")
            contracts[contract] = identity
        if row["kind"] == "migration" and contract is None:
            raise ValueError("migration must identify a versioned contract")
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate registered test")
    return rows


def validate_registry(root, suite):
    root = Path(root)
    data = json.loads((root / "data/contracts.json").read_text(encoding="utf-8"))
    rows = _validate_rows(data)
    if {r["test"] for r in rows} != set(_ids(suite)):
        raise ValueError("registry coverage mismatch")
    sources = {p.relative_to(root).as_posix() for p in (root / "drmgitgraf").glob("*.py")}
    for row in rows:
        if any(source not in sources for source in row["sources"]):
            raise ValueError("unknown source")
    return tuple(rows)


def validate_transition(previous, current, migrations=()):
    """Explicit approval for changed guarantees. Security invariants may not be downgraded.

    Old tests cannot disappear: first introduce a replacement with an explicit
    evidence-backed migration. CI/test execution remains mandatory regardless.
    """
    before = {r["test"]: r for r in _validate_rows(previous)}
    after = {r["test"]: r for r in _validate_rows(current)}
    if set(before) - set(after):
        raise ValueError("tests cannot be silently removed")
    approvals = {}
    for migration in migrations:
        if type(migration) is not dict or type(migration.get("test")) is not str:
            raise ValueError("invalid contract migration")
        if migration["test"] in approvals:
            raise ValueError("duplicate migration")
        if (type(migration.get("from_version")) is not int
                or type(migration.get("to_version")) is not int
                or type(migration.get("approval_ref")) is not str
                or not migration["approval_ref"].strip()
                or type(migration.get("reason")) is not str
                or not migration["reason"].strip()):
            raise ValueError("migration approval, versions and reason required")
        approvals[migration["test"]] = migration
    used = set()
    for test, old in before.items():
        new = after[test]
        if old["kind"] == "invariant" and new["kind"] != "invariant":
            raise ValueError("security invariant classification downgrade")
        if old.get("contract") != new.get("contract"):
            if old.get("contract") is not None:
                raise ValueError("contract identity changed")
        prev_version, next_version = old.get("version"), new.get("version")
        if prev_version is not None:
            if next_version is None or next_version < prev_version:
                raise ValueError("contract version regression")
            if next_version != prev_version or new.get("guarantee") != old.get("guarantee"):
                m = approvals.get(test)
                if (next_version == prev_version or m is None
                        or m["from_version"] != prev_version
                        or m["to_version"] != next_version):
                    raise ValueError("changed contract requires approved version migration")
                used.add(test)
        elif new.get("contract") and new["kind"] == "migration":
            raise ValueError("new contract cannot masquerade as migration")
    if set(approvals) != used:
        raise ValueError("unused migration approval")
    return True


def affected_contracts(rows, paths):
    """Advisory classification only. Every registered test remains mandatory."""
    from .dependency_graph import clean_path
    for path in paths:
        clean_path(path)
    return tuple(sorted(row["test"] for row in rows))
