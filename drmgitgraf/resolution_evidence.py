"""Provenance-gated Cargo resolver evidence. Only a trusted host can attest logs."""
from dataclasses import dataclass
import hashlib
import json
import re
from .resolved_metadata import parse_resolution

_SHA = re.compile(r"[0-9a-f]{40}\Z")
_HASH = re.compile(r"[0-9a-f]{64}\Z")
_ROOTS = ("", "apps/desktop/src-tauri", "tools/llama-native", "tools/sandbox-compat")


def metadata_digest(document):
    """Deterministic digest of parsed JSON, NOT proof of GitHub provenance."""
    if type(document) is not dict:
        raise ValueError("metadata must be an object")
    raw = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class VerifiedResolution:
    source_sha: str
    tree_sha: str
    workspace: str
    run_id: int
    job_id: int
    metadata_sha256: str
    resolution: object


def verify_full_metadata(evidence, expected_head, expected_tree_sha, observed_job):
    """Require independent, host-fetched job attestation and matching metadata.

    observed_job must come from an authenticated GitHub Actions fetch AND a
    host-verifiable captured metadata payload. Never synthesize it from
    evidence itself. A bare resolver JSON or self-asserted host_verified flag
    is deliberately insufficient.
    """
    if type(evidence) is not dict or type(observed_job) is not dict:
        raise ValueError("trusted host job evidence required")
    if type(expected_head) is not str or not _SHA.fullmatch(expected_head):
        raise ValueError("invalid expected HEAD")
    if type(expected_tree_sha) is not str or not _SHA.fullmatch(expected_tree_sha):
        raise ValueError("verified Git tree SHA required")
    if evidence.get("kind") != "ACTUAL_CARGO_METADATA_RESOLVED_FROM_GITHUB_CI":
        raise ValueError("unverified resolver evidence kind")
    if evidence.get("source_sha") != expected_head or evidence.get("tree_sha") != expected_tree_sha:
        raise ValueError("resolver source/tree provenance mismatch")
    workspace = evidence.get("workspace")
    if type(workspace) is not str or workspace not in _ROOTS:
        raise ValueError("unknown resolver workspace")
    run_id, job_id = evidence.get("run_id"), evidence.get("job_id")
    if type(run_id) is not int or run_id <= 0 or type(job_id) is not int or job_id <= 0:
        raise ValueError("positive GitHub run/job identifiers required")
    if (observed_job.get("run_id") != run_id or observed_job.get("job_id") != job_id
            or observed_job.get("head_sha") != expected_head
            or observed_job.get("conclusion") != "success"):
        raise ValueError("independent GitHub job does not match resolver evidence")
    if type(evidence.get("cargo_version")) is not str or not evidence["cargo_version"].startswith("cargo "):
        raise ValueError("Cargo toolchain version missing")
    if type(evidence.get("rustc_version")) is not str or not evidence["rustc_version"].startswith("rustc "):
        raise ValueError("Rust toolchain version missing")
    if type(evidence.get("runner_os")) is not str or not evidence["runner_os"]:
        raise ValueError("runner OS missing")
    command = evidence.get("command")
    if type(command) is not list or not all(type(a) is str for a in command):
        raise ValueError("Cargo command argv required")
    if (len(command) < 4 or command[:2] != ["cargo", "metadata"]
            or "--locked" not in command or "--no-deps" in command
            or not any(command[i:i + 2] == ["--format-version", "1"]
                       for i in range(len(command) - 1))):
        raise ValueError("full locked Cargo metadata invocation required")
    payload = evidence.get("metadata")
    digest = metadata_digest(payload)
    if (type(evidence.get("metadata_sha256")) is not str
            or not _HASH.fullmatch(evidence["metadata_sha256"])
            or evidence["metadata_sha256"] != digest
            or observed_job.get("metadata_sha256") != digest):
        raise ValueError("metadata digest not independently attested")
    resolution = parse_resolution(payload)
    return VerifiedResolution(expected_head, expected_tree_sha, workspace,
                              run_id, job_id, digest, resolution)


def verify_matrix(evidence, expected_head, observed_commit, observed_jobs):
    """Host must independently fetch Git Data commit and job attestations."""
    if type(observed_commit) is not dict or observed_commit.get("sha") != expected_head:
        raise ValueError("independent Git commit required")
    tree = observed_commit.get("tree")
    if type(tree) is not dict or type(tree.get("sha")) is not str or not _SHA.fullmatch(tree["sha"]):
        raise ValueError("independent Git tree required")
    if type(evidence) not in (tuple, list) or type(observed_jobs) is not dict:
        raise ValueError("resolver matrix and independent jobs required")
    verified = {}
    for item in evidence:
        if type(item) is not dict or type(item.get("job_id")) is not int:
            raise ValueError("invalid matrix entry")
        result = verify_full_metadata(item, expected_head, tree["sha"],
                                      observed_jobs.get(item["job_id"]))
        if result.workspace in verified:
            raise ValueError("duplicate resolver workspace")
        verified[result.workspace] = result
    if set(verified) != set(_ROOTS):
        raise ValueError("incomplete resolver workspace matrix")
    return tuple(verified[root] for root in _ROOTS)
