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
