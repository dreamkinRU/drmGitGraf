"""Rebuild pinned graphs; derived manifests are not observed resolver evidence."""
from .manifest_graph import build_graph, blob_sha
from .sandbox_upstream import verify_pinned_upstream, NATIVE_FIXTURE_BLOB_SHA

def refresh_graph(snapshot, expected_head):
    graph = build_graph(snapshot)
    if graph.source_sha != expected_head:
        raise ValueError('dependency snapshot HEAD mismatch')
    return graph

def model_prepared_manifest(evidence, preparation_script):
    _, original = verify_pinned_upstream(evidence)
    if blob_sha(preparation_script) != NATIVE_FIXTURE_BLOB_SHA:
        raise ValueError('fixture script mismatch')
    if '[features]' in original:
        raise ValueError('unexpected upstream features')
    return original + '\n[features]\ndrm-native-fixture = []\n' + '\n[dependencies.drm-llm]\npath = "../../../crates/drm-llm"\n'

def refresh_with_prepared_sandbox(snapshot, expected_head, evidence, preparation_script):
    """Add a derived edge, retaining every unresolved-evidence blocker."""
    from dataclasses import replace
    import tomllib
    from .manifest_graph import CargoEdge, relative_directory
    from .sandbox_upstream import add_verified_upstream, UPSTREAM_PATH
    prepared = tomllib.loads(model_prepared_manifest(evidence, preparation_script))
    graph = refresh_graph(add_verified_upstream(snapshot, evidence), expected_head)
    source = UPSTREAM_PATH.rsplit('/', 1)[0]
    spec = prepared['dependencies']['drm-llm']
    target = relative_directory(source, spec['path'])
    if not any(n.directory == target and n.name == 'drm-llm' for n in graph.nodes):
        raise ValueError('modeled Sandbox dependency target missing')
    edge = CargoEdge(source, target, 'drm-llm', 'dependencies', 'all', False)
    return replace(graph, edges=graph.edges + (edge,),
                   unresolved=graph.unresolved + ('modeled Sandbox edge; full resolver evidence absent',)), (edge,)
