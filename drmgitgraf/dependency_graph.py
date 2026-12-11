"""Conservative, pure target-state dependency and rollup planner.

This module does NOT apply patches, authorize writes, or run GitHub jobs.
"""
from dataclasses import dataclass
from pathlib import PurePosixPath


def clean_path(path: str) -> str:
    if type(path) is not str or not path or '\\' in path or path.startswith('/'):
        raise ValueError('invalid relative path')
    parts = path.split('/')
    if any(p in ('', '.', '..') for p in parts) or path.endswith('/'):
        raise ValueError('invalid relative path')
    return str(PurePosixPath(path))


@dataclass(frozen=True)
class Change:
    key: str
    paths: tuple[str, ...]
    requires: tuple[str, ...] = ()
    unknowns: tuple[str, ...] = ()

    def __post_init__(self):
        if type(self.key) is not str or not self.key.strip() or '/' in self.key:
            raise ValueError('invalid change key')
        if not self.paths or len(self.paths) != len(set(self.paths)):
            raise ValueError('empty or repeated paths')
        for path in self.paths:
            clean_path(path)
        if len(set(self.requires)) != len(self.requires) or self.key in self.requires:
            raise ValueError('invalid dependencies')
        if any(type(x) is not str or not x.strip() for x in self.unknowns):
            raise ValueError('invalid uncertainty')


@dataclass(frozen=True)
class Rollup:
    order: tuple[str, ...]
    waves: tuple[tuple[str, ...], ...]
    shared_paths: tuple[tuple[str, str, str], ...]
    uncertainties: tuple[str, ...]

    @property
    def requires_review(self) -> bool:
        return bool(self.shared_paths or self.uncertainties)


def plan_rollup(changes: tuple[Change, ...]) -> Rollup:
    """Topologically order changes, pack disjoint ready changes into waves.

    All steps are retained in the final plan. Overlapping file writes and
    unknown prerequisites force human review; no automatic 3-way merging.
    """
    lookup = {c.key: c for c in changes}
    if len(lookup) != len(changes):
        raise ValueError('duplicate change key')
    if any(dep not in lookup for c in changes for dep in c.requires):
        raise ValueError('unknown prerequisite')
    remaining = set(lookup)
    completed: set[str] = set()
    waves: list[tuple[str, ...]] = []
    while remaining:
        ready = sorted(k for k in remaining if set(lookup[k].requires) <= completed)
        if not ready:
            raise ValueError('dependency cycle')
        wave: list[str] = []
        used_paths: set[str] = set()
        for key in ready:
            paths = set(lookup[key].paths)
            if not (paths & used_paths):
                wave.append(key)
                used_paths |= paths
        waves.append(tuple(wave))
        remaining.difference_update(wave)
        completed.update(wave)
    order = tuple(k for wave in waves for k in wave)
    conflicts = []
    for i, a in enumerate(order):
        for b in order[i+1:]:
            for path in sorted(set(lookup[a].paths) & set(lookup[b].paths)):
                conflicts.append((a, b, path))
    unknowns = tuple(sorted({f'{c.key}: {u}' for c in changes for u in c.unknowns}))
    return Rollup(order, tuple(waves), tuple(conflicts), unknowns)
