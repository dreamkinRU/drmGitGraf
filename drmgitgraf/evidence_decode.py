"""Decode complete captured job logs; host supplies independently fetched identities."""
import base64
import json
import re
import zlib
from .resolution_evidence import metadata_digest, verify_matrix

_MARKER = re.compile(r"(?:^| )CARGO_EVIDENCE_V1 (\d+)/(\d+) ([A-Za-z0-9+/=]+)$")

def decode_job(log, job, run, source_commit, collector_head, workspace):
    if (run.get("head_sha") != collector_head or job.get("run_id") != run.get("id")
            or job.get("conclusion") != "success" or job.get("status") != "completed"):
        raise ValueError("independent collector job identity mismatch")
    chunks = {}
    total = None
    for line in log.splitlines():
        match = _MARKER.search(line)
        if not match:
            continue
        i,n = map(int,match.group(1,2))
        if not 1 <= i <= n <= 10000 or i in chunks or (total is not None and total != n):
            raise ValueError("invalid or duplicate evidence chunk")
        total = n
        chunks[i] = match.group(3)
    if total is None or len(chunks) != total:
        raise ValueError("incomplete evidence chunks")
    compressed = base64.b64decode("".join(chunks[i] for i in range(1,total+1)),validate=True)
    decoder = zlib.decompressobj()
    raw = decoder.decompress(compressed, 64*1024*1024)
    if not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
        raise ValueError("invalid or oversized evidence stream")
    payload = json.loads(raw)
    head = source_commit["sha"]
    tree = source_commit["tree"]["sha"]
    if (payload.get("source_sha") != head or payload.get("tree_sha") != tree
            or payload.get("run_id") != run["id"] or payload.get("workspace") != workspace):
        raise ValueError("source provenance mismatch")
    digest = metadata_digest(payload["metadata"])
    if digest != payload.get("metadata_sha256"):
        raise ValueError("payload digest mismatch")
    payload.update(kind="ACTUAL_CARGO_METADATA_RESOLVED_FROM_GITHUB_CI",job_id=job["id"])
    attestation = dict(run_id=run["id"],job_id=job["id"],head_sha=head,
                       conclusion="success",metadata_sha256=digest)
    return payload, attestation

def decode_matrix(captures, source_commit, collector_head):
    pairs = [decode_job(log,job,run,source_commit,collector_head,workspace)
             for log,job,run,workspace in captures]
    return verify_matrix([p for p,a in pairs],source_commit["sha"],source_commit,
                         {a["job_id"]:a for p,a in pairs})
