"""Fail-closed affected-package analysis over an explicitly verified graph."""
from dataclasses import dataclass
from .dependency_graph import clean_path


@dataclass(frozen=True)
class Package:
    name: str
    directory: str
    internal_dependencies: tuple[str, ...] = ()

    def __post_init__(self):
        if not self.name or type(self.name) is not str:
            raise ValueError('invalid package name')
        clean_path(self.directory)


@dataclass(frozen=True)
class Selection:
    packages: tuple[str, ...]
    conservative: bool
    reasons: tuple[str, ...]


def affected_packages(packages: tuple[Package, ...], changed_paths: tuple[str, ...]) -> Selection:
    """Reverse dependency closure. Unknown paths/dependency links imply all.

    Caller must provide graph derived from actual Cargo manifests/metadata;
    no dependency graph is guessed from package names.
    """
    by_name = {p.name: p for p in packages}
    if len(by_name) != len(packages) or len({p.directory for p in packages}) != len(packages):
        raise ValueError('duplicate package')
    all_names = tuple(sorted(by_name))
    if any(dep not in by_name for p in packages for dep in p.internal_dependencies):
        return Selection(all_names, True, ('unresolved internal dependency',))
    direct: set[str] = set()
    reasons = []
    for raw in changed_paths:
        path = clean_path(raw)
        if path in ('Cargo.toml', 'Cargo.lock') or path.startswith('.github/') or path.startswith('packages/contracts/'):
            return Selection(all_names, True, (f'global influence: {path}',))
        if path == 'README.md' or path.startswith('docs/'):
            continue
        matches = [p for p in packages if path == p.directory or path.startswith(p.directory + '/')]
        if not matches:
            return Selection(all_names, True, (f'unmapped file: {path}',))
        direct.add(max(matches, key=lambda p: len(p.directory)).name)
    impacted = set(direct)
    while True:
        next_set = impacted | {p.name for p in packages if set(p.internal_dependencies) & impacted}
        if next_set == impacted:
            break
        impacted = next_set
    if direct:
        reasons.append('reverse dependency closure of changed packages')
    return Selection(tuple(sorted(impacted)), False, tuple(reasons))
