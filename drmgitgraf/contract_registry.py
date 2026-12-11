"""Validate test inventory against unittest discovery; never waive checks."""
import json
from pathlib import Path
import unittest

def _ids(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _ids(item)
        else:
            yield item.id()

def validate_registry(root, suite):
    root = Path(root)
    data = json.loads((root / 'data/contracts.json').read_text(encoding='utf-8'))
    rows = data['tests']
    ids = [r['test'] for r in rows]
    if data['schema'] != 1 or len(ids) != len(set(ids)) or set(ids) != set(_ids(suite)):
        raise ValueError('registry coverage mismatch')
    for row in rows:
        if row['kind'] not in ('review', 'invariant') or not row['sources']:
            raise ValueError('invalid classification')
        for source in row['sources']:
            if source not in {p.relative_to(root).as_posix() for p in (root / 'drmgitgraf').glob('*.py')}:
                raise ValueError('unknown source')
    return tuple(rows)

def affected_contracts(rows, paths):
    """Advisory only: unknown mappings and invariants remain in scope."""
    from .dependency_graph import paths_overlap
    return tuple(sorted(row['test'] for row in rows
                        if row['kind'] in ('review','invariant')
                        or any(paths_overlap(p,s) for p in paths for s in row['sources'])))
