"""Conservative, pure dependency/rollup planning. No writes or CI dispatch."""
from dataclasses import dataclass
from pathlib import PurePosixPath
from bisect import bisect_left, insort


_WINDOWS_RESERVED = frozenset({'CON', 'PRN', 'AUX', 'NUL'} | {f'COM{i}' for i in range(1, 10)} | {f'LPT{i}' for i in range(1, 10)})
_WINDOWS_FORBIDDEN = frozenset('<>:"|?*\\')


def clean_path(path: str) -> str:
    """Strict repository-relative cross-platform path; reject aliases and controls."""
    if type(path) is not str or not path or path.startswith('/'):
        raise ValueError('invalid relative path')
    if any(ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF or c in _WINDOWS_FORBIDDEN for c in path):
        raise ValueError('control, surrogate, or platform-invalid path character')
    parts = path.split('/')
    if any(p in ('', '.', '..') or p.endswith((' ', '.')) or p.split('.')[0].upper() in _WINDOWS_RESERVED for p in parts):
        raise ValueError('invalid or ambiguous path component')
    return str(PurePosixPath(path))


def paths_overlap(a: str, b: str) -> bool:
    """One path may name a subtree, including case-insensitive Windows aliases."""
    a, b = clean_path(a).casefold(), clean_path(b).casefold()
    return a == b or a.startswith(b + '/') or b.startswith(a + '/')


class _PathIndex:
    """Sorted prefix index: lookup usually O(depth + log n), not O(n)."""

    def __init__(self):
        self._keys: list[str] = []
        self._owners: dict[str, list[tuple[str, str]]] = {}

    def overlapping(self, path: str) -> list[tuple[str, str]]:
        key = path.casefold()
        found = []
        parts = key.split('/')
        for length in range(1, len(parts) + 1):
            ancestor = '/'.join(parts[:length])
            found.extend(self._owners.get(ancestor, ()))
        prefix = key + '/'
        start = bisect_left(self._keys, prefix)
        while start < len(self._keys) and self._keys[start].startswith(prefix):
            found.extend(self._owners[self._keys[start]])
            start += 1
        return found

    def add(self, path: str, owner: str):
        key = path.casefold()
        if key not in self._owners:
            self._owners[key] = []
            insort(self._keys, key)
        self._owners[key].append((owner, path))


@dataclass(frozen=True)
class Change:
    key: str
    paths: tuple[str, ...]
    requires: tuple[str, ...] = ()
    unknowns: tuple[str, ...] = ()

    def __post_init__(self):
        if type(self.key) is not str or not self.key.strip() or '/' in self.key:
            raise ValueError('invalid change key')
        if type(self.paths) is not tuple or not self.paths:
            raise ValueError('expected nonempty tuple of paths')
        for p in self.paths:
            clean_path(p)
        if any(paths_overlap(a, b) for i, a in enumerate(self.paths) for b in self.paths[i + 1:]):
            raise ValueError('ambiguous paths within change')
        if type(self.requires) is not tuple or any(type(x) is not str or not x.strip() for x in self.requires):
            raise ValueError('invalid dependencies')
        if len(set(self.requires)) != len(self.requires) or self.key in self.requires:
            raise ValueError('invalid dependencies')
        if type(self.unknowns) is not tuple or any(type(x) is not str or not x.strip() for x in self.unknowns):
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
    """Deterministic DAG waves; conservative on ancestor and case collisions.

    A wave has no overlapping touched paths; sequential overlaps also need
    reconciliation before one patch can be accepted by an authorized host.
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
        touched = _PathIndex()
        for key in ready:
            paths = lookup[key].paths
            if not any(touched.overlapping(p) for p in paths):
                wave.append(key)
                for path in paths:
                    touched.add(path, key)
        waves.append(tuple(wave))
        remaining.difference_update(wave)
        completed.update(wave)
    order = tuple(k for wave in waves for k in wave)
    position = {key: i for i, key in enumerate(order)}
    seen_paths = _PathIndex()
    conflicts = []
    for key in order:
        for path in lookup[key].paths:
            for previous, older_path in seen_paths.overlapping(path):
                common = older_path if len(older_path) <= len(path) else path
                conflicts.append((previous, key, common))
            seen_paths.add(path, key)
    conflicts.sort(key=lambda c: (position[c[0]], position[c[1]], c[2]))
    unknowns = tuple(sorted({f'{c.key}: {u}' for c in changes for u in c.unknowns}))
    return Rollup(order, tuple(waves), tuple(conflicts), unknowns)
