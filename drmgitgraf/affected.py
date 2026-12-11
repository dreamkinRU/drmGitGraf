"""Fail-closed affected-package selection from an independently verified graph."""
from dataclasses import dataclass
from .dependency_graph import clean_path, paths_overlap


@dataclass(frozen=True)
class Package:
    name: str
    directory: str
    internal_dependencies: tuple[str, ...] = ()

    def __post_init__(self):
        if type(self.name) is not str or not self.name.strip():
            raise ValueError('invalid package name')
        clean_path(self.directory)
        if type(self.internal_dependencies) is not tuple or any(type(x) is not str or not x.strip() for x in self.internal_dependencies):
            raise ValueError('invalid dependencies')
        if len(set(self.internal_dependencies)) != len(self.internal_dependencies):
            raise ValueError('duplicate dependency')


@dataclass(frozen=True)
class Selection:
    packages: tuple[str, ...]
    conservative: bool
    reasons: tuple[str, ...]


def affected_packages(packages: tuple[Package, ...], changed_paths: tuple[str, ...]) -> Selection:
    """Reverse-closure, but expand to all if package mapping is ambiguous."""
    by_name = {p.name: p for p in packages}
    if len(by_name) != len(packages) or len({p.directory.casefold() for p in packages}) != len(packages):
        raise ValueError('duplicate package')
    all_names = tuple(sorted(by_name))
    if any(dep not in by_name for p in packages for dep in p.internal_dependencies):
        return Selection(all_names, True, ('unresolved internal dependency',))
    # Cargo can have intentional nested packages. Their workspace memberships
    # cannot be inferred from path alone; do not silently select only the child.
    if any(paths_overlap(a.directory, b.directory) for i, a in enumerate(packages) for b in packages[i + 1:]):
        return Selection(all_names, True, ('nested or overlapping package directories',))
    direct: set[str] = set()
    for raw in changed_paths:
        path = clean_path(raw)
        if path in ('Cargo.toml', 'Cargo.lock') or path.startswith('.github/') or path.startswith('packages/contracts/'):
            return Selection(all_names, True, (f'global influence: {path}',))
        if path == 'README.md' or path.startswith('docs/'):
            continue
        matches = [p for p in packages if paths_overlap(path, p.directory)]
        if len(matches) != 1:
            return Selection(all_names, True, (f'ambiguous/unmapped file: {path}',))
        direct.add(matches[0].name)
    impacted = set(direct)
    while True:
        next_set = impacted | {p.name for p in packages if set(p.internal_dependencies) & impacted}
        if next_set == impacted:
            break
        impacted = next_set
    return Selection(tuple(sorted(impacted)), False,
                     ('reverse dependency closure of changed packages',) if direct else ())
