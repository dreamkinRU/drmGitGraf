"""Pinned third-party Sandbox manifest evidence: read-only, no native code execution.

These anchors were read independently from the drmLLMstudio pinned native CI
workflow and the upstream repository commit. They are intentionally strict:
updating the source pin requires a reviewed update to these constants.
The host must fetch all objects from GitHub and verify source provenance.
"""
from dataclasses import dataclass
from .manifest_graph import blob_sha

SOURCE_REPOSITORY = 'dreamkinRU/drmLLMstudio'
SOURCE_COMMIT = '242bb0c319d53dee7f1dd4ca12cdecb2a9a902a0'
WORKFLOW_BLOB_SHA = 'eda0c10b2dde1d6f98f3b0bf271980a3f6c27c4e'
PREPARATION_BLOB_SHA = '452cd1da17d0ec92722fa4bfb75c5e6eda1a304e'
NATIVE_FIXTURE_BLOB_SHA = '70a94c03af9d8749256abaac40558e3971fb3571'
UPSTREAM_REPOSITORY = 'TarunKurella/sandboxrs-windows'
UPSTREAM_COMMIT = '81e14e5567fab1b88236e0b89c6741e8aa5f8f58'
UPSTREAM_BLOB_SHA = '3fc7696d3c0203f4d28fa48abd91f086d8856806'
UPSTREAM_PATH = 'tools/sandbox-compat/upstream/Cargo.toml'


@dataclass(frozen=True)
class ExternalEvidence:
    source_repository: str
    source_commit: str
    workflow_blob_sha: str
    preparation_blob_sha: str
    native_fixture_blob_sha: str
    upstream_repository: str
    upstream_commit: str
    upstream_path: str
    upstream_blob_sha: str
    upstream_manifest: str


def verify_pinned_upstream(evidence: ExternalEvidence) -> tuple[str, str]:
    """Return the one approved manifest path and content or raise.

    This is an integrity/consistency check of evidence supplied by an authorized
    host; it cannot independently authenticate where the host obtained bytes.
    """
    expected = (
        SOURCE_REPOSITORY, SOURCE_COMMIT, WORKFLOW_BLOB_SHA,
        PREPARATION_BLOB_SHA, NATIVE_FIXTURE_BLOB_SHA, UPSTREAM_REPOSITORY, UPSTREAM_COMMIT,
        UPSTREAM_PATH, UPSTREAM_BLOB_SHA,
    )
    observed = (
        evidence.source_repository, evidence.source_commit,
        evidence.workflow_blob_sha, evidence.preparation_blob_sha,
        evidence.native_fixture_blob_sha, evidence.upstream_repository, evidence.upstream_commit,
        evidence.upstream_path, evidence.upstream_blob_sha,
    )
    if observed != expected:
        raise ValueError('pinned Sandbox upstream identity or source anchor mismatch')
    if type(evidence.upstream_manifest) is not str or blob_sha(evidence.upstream_manifest) != UPSTREAM_BLOB_SHA:
        raise ValueError('pinned Sandbox upstream manifest Git blob mismatch')
    return UPSTREAM_PATH, evidence.upstream_manifest


def add_verified_upstream(snapshot: dict, evidence: ExternalEvidence) -> dict:
    """Copy and attach an independently fetched manifest with precise provenance.

    The resulting `external_manifests` must be processed by `build_graph` under
    its explicit, pinned authorization check; arbitrary extra manifests fail.
    """
    if snapshot.get('repo') != SOURCE_REPOSITORY or snapshot.get('source_sha') != SOURCE_COMMIT:
        raise ValueError('first-party snapshot differs from upstream pin source')
    path, content = verify_pinned_upstream(evidence)
    original = snapshot.get('manifests')
    if type(original) is not dict or path in original:
        raise ValueError('unexpected duplicate or invalid manifest snapshot')
    result = dict(snapshot)
    result['manifests'] = dict(original)
    result['manifests'][path] = {'blob_sha': blob_sha(content), 'content': content}
    result['external_manifests'] = {
        path: {
            'repository': UPSTREAM_REPOSITORY,
            'commit': UPSTREAM_COMMIT,
            'blob_sha': UPSTREAM_BLOB_SHA,
            'source_repository': SOURCE_REPOSITORY,
            'source_commit': SOURCE_COMMIT,
            'workflow_blob_sha': WORKFLOW_BLOB_SHA,
            'preparation_blob_sha': PREPARATION_BLOB_SHA,
            'native_fixture_blob_sha': NATIVE_FIXTURE_BLOB_SHA,
        }
    }
    return result
