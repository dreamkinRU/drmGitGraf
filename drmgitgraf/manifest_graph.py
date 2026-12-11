"""Offline Cargo manifest graph, grounded in per-file Git blob SHAs.

This is not `cargo metadata`. Target/optional/dev/build edges are retained in a
conservative union; missing path manifests block narrowed test selection.
"""
from dataclasses import dataclass
import hashlib
import posixpath
import re
import tomllib
from .dependency_graph import clean_path, paths_overlap

ROOTS = ('', 'apps/desktop/src-tauri', 'tools/llama-native', 'tools/sandbox-compat')
_SHA = re.compile(r'[0-9a-f]{40}\Z')
_KINDS = ('dependencies', 'dev-dependencies', 'build-dependencies')


def blob_sha(content: str) -> str:
    data = content.encode('utf-8')
    return hashlib.sha1(b'blob ' + str(len(data)).encode('ascii') + b'\0' + data).hexdigest()


def relative_directory(base: str, dependency: str) -> str:
    """Resolve a Cargo relative path, refusing escape above repository root."""
    if type(dependency) is not str or not dependency or '\\' in dependency or dependency.startswith('/'):
        raise ValueError('invalid Cargo dependency path')
    target = posixpath.normpath(posixpath.join(base, dependency))
    if target in ('.', ''):
        return ''
    clean_path(target)
    return target


@dataclass(frozen=True)
class CargoEdge:
    source: str
    target: str
    alias: str
    kind: str
    selector: str
    optional: bool


@dataclass(frozen=True)
class CargoNode:
    directory: str
    name: str
    workspace: str


@dataclass(frozen=True)
class CargoSelection:
    directories: tuple[str, ...]
    conservative: bool
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class CargoGraph:
    source_sha: str
    nodes: tuple[CargoNode, ...]
    edges: tuple[CargoEdge, ...]
    unresolved: tuple[str, ...]

    def affected(self, paths: tuple[str, ...]) -> CargoSelection:
        all_dirs = tuple(sorted(node.directory for node in self.nodes))
        if self.unresolved:
            return CargoSelection(all_dirs, True, self.unresolved)
        changed: set[str] = set()
        for path in paths:
            path = clean_path(path)
            if path in ('Cargo.toml', 'Cargo.lock') or path.startswith('.github/'):
                return CargoSelection(all_dirs, True, (f'global influence: {path}',))
            if path == 'README.md' or path.startswith('docs/'):
                continue
            if path.endswith(('/Cargo.toml', '/Cargo.lock')):
                return CargoSelection(all_dirs, True, (f'manifest/lock change: {path}',))
            matches = [node.directory for node in self.nodes if paths_overlap(path, node.directory)]
            if len(matches) != 1:
                return CargoSelection(all_dirs, True, (f'unmapped or ambiguous path: {path}',))
            changed.add(matches[0])
        impacted = set(changed)
        while True:
            expanded = impacted | {edge.source for edge in self.edges if edge.target in impacted}
            if expanded == impacted:
                break
            impacted = expanded
        return CargoSelection(tuple(sorted(impacted)), False, ('conservative union of reverse Cargo path dependencies',))


def _tables(document: dict):
    for kind in _KINDS:
        yield kind, 'all', document.get(kind, {})
    for selector, table in document.get('target', {}).items():
        if not isinstance(table, dict):
            raise ValueError('target selector must contain a table')
        for kind in _KINDS:
            yield kind, selector, table.get(kind, {})


def build_graph(snapshot: dict) -> CargoGraph:
    """Parse an authenticated host's pinned, content-hash-checked snapshot.

    Required: source_sha (commit SHA), manifests[path] = {blob_sha, content}.
    Caller remains responsible for confirming those bytes were fetched from
    source_sha in GitHub; local blob verification detects accidental alteration.
    """
    sha = snapshot.get('source_sha')
    if type(sha) is not str or _SHA.fullmatch(sha) is None:
        raise ValueError('pinned Git source SHA required')
    manifests = snapshot.get('manifests')
    if type(manifests) is not dict:
        raise ValueError('snapshot manifests required')
    parsed = {}
    for path, entry in manifests.items():
        clean_path(path)
        if not path.endswith('Cargo.toml') or type(entry) is not dict:
            raise ValueError('invalid manifest path/entry')
        content, expected = entry.get('content'), entry.get('blob_sha')
        if type(content) is not str or type(expected) is not str or blob_sha(content) != expected:
            raise ValueError(f'blob SHA mismatch: {path}')
        try:
            parsed[path] = tomllib.loads(content)
        except tomllib.TOMLDecodeError as exc:
            raise ValueError(f'invalid Cargo TOML {path}: {exc}') from exc
    issues = []
    roots = snapshot.get('workspace_roots', ROOTS)
    if not isinstance(roots, (list, tuple)) or not roots:
        raise ValueError('workspace roots required')
    directories = {}
    workspace_by_dir = {}
    for root in roots:
        if root != '':
            clean_path(root)
        root_manifest = posixpath.join(root, 'Cargo.toml')
        doc = parsed.get(root_manifest)
        if doc is None:
            issues.append(f'missing workspace root {root_manifest}')
            continue
        workspace = doc.get('workspace')
        if not isinstance(workspace, dict):
            issues.append(f'workspace not declared: {root_manifest}')
            continue
        if 'package' in doc:
            directories[root] = doc
            workspace_by_dir[root] = root
        for member in workspace.get('members', []):
            if '*' in member or '?' in member:
                issues.append(f'unresolved workspace member pattern: {root_manifest}: {member}')
                continue
            try:
                directory = relative_directory(root, member)
            except ValueError:
                issues.append(f'invalid workspace member: {root_manifest}: {member}')
                continue
            path = posixpath.join(directory, 'Cargo.toml')
            if path not in parsed:
                issues.append(f'missing workspace member manifest {path}')
                continue
            if directory in workspace_by_dir and workspace_by_dir[directory] != root:
                issues.append(f'workspace membership collision: {directory}')
            directories[directory] = parsed[path]
            workspace_by_dir[directory] = root
    # An external manifest is *never* treated as an ordinary repo member.
    # Only the precise upstream identity attested by first-party pinned CI
    # may become a graph node. This does not certify native runtime safety.
    external = snapshot.get('external_manifests', {})
    if type(external) is not dict:
        raise ValueError('invalid external manifest attestations')
    if external:
        from .sandbox_upstream import (UPSTREAM_PATH, UPSTREAM_REPOSITORY,
            UPSTREAM_COMMIT, UPSTREAM_BLOB_SHA, SOURCE_REPOSITORY,
            SOURCE_COMMIT, WORKFLOW_BLOB_SHA, PREPARATION_BLOB_SHA,
            NATIVE_FIXTURE_BLOB_SHA)
        wanted = {'repository': UPSTREAM_REPOSITORY,
                  'commit': UPSTREAM_COMMIT, 'blob_sha': UPSTREAM_BLOB_SHA,
                  'source_repository': SOURCE_REPOSITORY,
                  'source_commit': SOURCE_COMMIT,
                  'workflow_blob_sha': WORKFLOW_BLOB_SHA,
                  'preparation_blob_sha': PREPARATION_BLOB_SHA,
                  'native_fixture_blob_sha': NATIVE_FIXTURE_BLOB_SHA}
        if set(external) != {UPSTREAM_PATH} or external[UPSTREAM_PATH] != wanted:
            issues.append('external manifest provenance mismatch')
        elif snapshot.get('repo') != SOURCE_REPOSITORY or sha != SOURCE_COMMIT:
            issues.append('external manifest pinned source mismatch')
        elif UPSTREAM_PATH not in parsed:
            issues.append('external manifest content missing')
        else:
            directory = UPSTREAM_PATH[:-len('/Cargo.toml')]
            directories[directory] = parsed[UPSTREAM_PATH]
            workspace_by_dir[directory] = 'tools/sandbox-compat/upstream'
            # Native CI's pinned prepare_native_fixture.py appends both a
            # drm-native-fixture feature and a path dependency on drm-llm.
            # The unmodified upstream manifest cannot certify prepared CI code.
            issues.append('prepared Sandbox upstream Cargo.toml not observed: native fixture appends drm-llm path dependency')
    nodes = []
    for directory, doc in sorted(directories.items()):
        name = doc.get('package', {}).get('name')
        if type(name) is not str or not name:
            issues.append(f'missing package name: {directory}')
            continue
        nodes.append(CargoNode(directory, name, workspace_by_dir[directory]))
    node_names = {node.directory: node.name for node in nodes}
    edges = []
    for node in nodes:
        doc = directories[node.directory]
        for kind, selector, deps in _tables(doc):
            if type(deps) is not dict:
                issues.append(f'bad dependencies table: {node.directory}/{kind}')
                continue
            for alias, specification in deps.items():
                if not isinstance(specification, dict):
                    continue  # version-only dependency from registry
                if specification.get('workspace') is True:
                    issues.append(f'workspace-inherited dependency not resolved: {node.directory}: {alias}')
                    continue
                if 'path' not in specification:
                    continue
                try:
                    target_dir = relative_directory(node.directory, specification['path'])
                except ValueError:
                    issues.append(f'invalid path dependency: {node.directory}: {alias}')
                    continue
                if target_dir not in node_names:
                    issues.append(f'missing internal path manifest: {node.directory} -> {target_dir} ({alias})')
                    continue
                declared = specification.get('package', alias)
                if declared != node_names[target_dir]:
                    issues.append(f'path dependency name mismatch: {node.directory}: {alias} != {node_names[target_dir]}')
                    continue
                edges.append(CargoEdge(node.directory, target_dir, alias, kind, selector, specification.get('optional') is True))
    unknown_manifests = sorted(set(parsed) - {posixpath.join(directory, 'Cargo.toml') for directory in directories} - {posixpath.join(root, 'Cargo.toml') for root in roots})
    issues.extend(f'unassigned manifest: {path}' for path in unknown_manifests)
    return CargoGraph(sha, tuple(nodes), tuple(sorted(edges, key=lambda x:(x.source,x.target,x.kind,x.selector,x.alias))), tuple(sorted(set(issues))))
