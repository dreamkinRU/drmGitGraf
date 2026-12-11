"""Pinned source inventory; declarations are not Cargo resolver output."""
from dataclasses import dataclass
import tomllib
from .manifest_graph import blob_sha, build_graph
from .dependency_graph import clean_path

@dataclass(frozen=True)
class Inventory:
    features: tuple
    platform_dependencies: tuple
    blockers: tuple

def collect_snapshot(head, roots, tree, read_blob):
    """Host supplies a complete pinned Git tree and a blob reader."""
    if tree.get('truncated') is not False:
        raise ValueError('incomplete Git tree')
    manifests = {}
    for entry in tree['tree']:
        path = clean_path(entry['path'])
        if path.rsplit('/', 1)[-1] != 'Cargo.toml':
            continue
        if entry['type'] != 'blob' or entry['mode'] not in ('100644', '100755'):
            raise ValueError('unsupported manifest object')
        content = read_blob(entry['sha'])
        if blob_sha(content) != entry['sha'] or path in manifests:
            raise ValueError('manifest integrity or duplicate path')
        manifests[path] = {'content':content, 'blob_sha':entry['sha']}
    snapshot = {'source_sha':head, 'workspace_roots':list(roots), 'manifests':manifests}
    build_graph(snapshot)
    return snapshot

def inspect_declarations(snapshot):
    graph = build_graph(snapshot)
    features, platforms = [], []
    for path, entry in sorted(snapshot['manifests'].items()):
        doc = tomllib.loads(entry['content'])
        for name, members in sorted(doc.get('features', {}).items()):
            if not isinstance(members, list) or not all(isinstance(x, str) for x in members):
                raise ValueError('invalid feature declaration')
            features.append((path, name, tuple(members)))
        for selector, table in sorted(doc.get('target', {}).items()):
            for kind in ('dependencies','dev-dependencies','build-dependencies'):
                for alias in sorted(table.get(kind, {})):
                    platforms.append((path, selector, kind, alias))
    return Inventory(tuple(features), tuple(platforms), graph.unresolved + (
        'full Cargo feature resolution not observed',
        'Rust/Tauri/TypeScript dependency evidence incomplete',
    ))

def collect_from_git(head, roots, read_commit, read_tree, read_blob):
    """Read through a trusted Git transport; validate returned object identities."""
    import re
    if not re.fullmatch(r'[0-9a-f]{40}', head):
        raise ValueError('invalid commit identity')
    commit = read_commit(head)
    if commit.get('sha') != head:
        raise ValueError('commit identity mismatch')
    tree_sha = commit['tree']['sha']
    if not re.fullmatch(r'[0-9a-f]{40}', tree_sha):
        raise ValueError('invalid tree identity')
    tree = read_tree(tree_sha)
    if tree.get('sha') != tree_sha:
        raise ValueError('tree identity mismatch')
    snapshot = collect_snapshot(head, roots, tree, read_blob)
    snapshot['tree_sha'] = tree_sha
    return snapshot
