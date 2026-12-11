"""Compare a *real observed* cargo --no-deps metadata summary to TOML graph.

No network, rustup or cargo execution. Registry-resolved feature sets and
non-root Windows workspaces are NOT certified by a root --no-deps summary.
"""
from dataclasses import dataclass
from .manifest_graph import CargoGraph


@dataclass(frozen=True)
class MetadataComparison:
    workspace: str
    observed_package_count: int
    observed_path_edges: int
    discrepancies: tuple[str, ...]
    partial_verified: bool
    full_resolution_verified: bool = False


def compare_metadata(graph: CargoGraph, summary: dict) -> MetadataComparison:
    if type(summary) is not dict or summary.get('kind') != 'ACTUAL_CARGO_METADATA_NO_DEPS_FROM_GITHUB_CI_LOG':
        raise ValueError('actual Cargo log evidence required')
    if summary.get('source_sha') != graph.source_sha:
        raise ValueError('source HEAD mismatch between manifest and metadata')
    root = summary.get('workspace')
    if type(root) is not str or root not in ('', 'apps/desktop/src-tauri', 'tools/llama-native', 'tools/sandbox-compat'):
        raise ValueError('unknown Cargo workspace')
    if summary.get('format_version') != 1 or summary.get('resolve_present') is not False:
        raise ValueError('expected --no-deps format-version 1 evidence')
    packages = summary.get('packages')
    if type(packages) is not list:
        raise ValueError('missing metadata packages')
    issues = []
    actual = {}
    actual_edges = set()
    for pkg in packages:
        if type(pkg) is not dict or type(pkg.get('directory')) is not str or type(pkg.get('name')) is not str:
            raise ValueError('invalid Cargo metadata package')
        directory = pkg['directory']
        if directory in actual:
            issues.append(f'duplicate metadata package: {directory}')
        actual[directory] = pkg['name']
        if type(pkg.get('dependencies')) is not list:
            raise ValueError('invalid Cargo metadata dependencies')
        for dep in pkg['dependencies']:
            if type(dep) is not dict:
                raise ValueError('invalid Cargo metadata path dependency')
            actual_edges.add((directory, dep.get('directory'), dep.get('alias'), dep.get('kind'),
                              dep.get('target'), dep.get('optional')))
    expected_packages = {p.directory: p.name for p in graph.nodes if p.workspace == root}
    if actual != expected_packages:
        issues.append('package set/name mismatch')
    expected_edges = {(e.source,e.target,e.alias,e.kind,e.selector,e.optional)
                      for e in graph.edges if e.source in expected_packages}
    if expected_edges != actual_edges:
        issues.append('Cargo path-dependency mismatch')
    # Partial verification is *never* equated to a full resolved cross-target graph.
    return MetadataComparison(root, len(packages), len(actual_edges), tuple(sorted(set(issues))), not issues)
