"""Bind evidence to the independently observed source for each check kind."""
from .readiness_evidence import verify_check

def verify_kind(claim, run, job, log, collector_commit, studio_commit):
    if claim.kind not in ("structural", "mutation", "benchmark"):
        raise ValueError("unsupported evidence kind")
    source = studio_commit if claim.kind == "structural" else collector_commit
    if not source or not collector_commit or not collector_commit.get("sha"):
        raise ValueError("independent source missing")
    return verify_check(claim, run, job, collector_commit["sha"], source, log)
