"""Conservative, read-only recovery based on host-observed run and publication state."""
from .flow import Signal

def recover(evidence, intended_commit=None):
    if intended_commit and evidence.observed_head == intended_commit:
        return "verify_published_commit"
    signal = evidence.classify()
    if signal == Signal.HEAD_CHANGED:
        return "reconcile_without_force"
    if signal == Signal.FAILED:
        return "inspect_failure_logs"
    if signal == Signal.INTERRUPTED:
        return "inspect_interruption"
    if signal == Signal.PENDING:
        return "wait_without_duplicate_run"
    return "refresh_evidence"

def reconcile(actual_branch_head, expected_parent, intended_commit, observed_commit=None):
    """No mutation: choose verification vs lease-safe reconciliation.
    
    Observed commit must be independently fetched, not a local SHA assertion.
    """
    if not all(isinstance(s, str) and len(s) == 40 for s in (actual_branch_head, expected_parent, intended_commit)):
        return "refresh_evidence"
    if actual_branch_head == intended_commit:
        if (type(observed_commit) is dict and observed_commit.get("sha") == intended_commit
                and any(p.get("sha") == expected_parent for p in observed_commit.get("parents", ()))):
            return "verify_published_commit"
        return "fetch_intended_commit"
    if actual_branch_head != expected_parent:
        return "reconcile_without_force"
    return "publish_with_expected_sha_force_false"

def recover_run(actual_head, run, jobs):
    """Deduplicate pending work; only logs authorize diagnosis, never writes."""
    if not isinstance(run, dict) or not isinstance(jobs, (tuple,list)):
        return "refresh_evidence"
    if not actual_head or run.get("head_sha") != actual_head or not jobs:
        return "reconcile_without_force"
    if any(j.get("head_sha") != actual_head or j.get("run_id") != run.get("id") for j in jobs):
        return "refresh_evidence"
    if run.get("status") in ("queued","in_progress","waiting") or any(j.get("status") != "completed" for j in jobs):
        return "wait_without_duplicate_run"
    if run.get("conclusion") == "success" and all(j.get("conclusion") == "success" for j in jobs):
        return "verify_published_commit"
    if run.get("conclusion") in ("cancelled","timed_out","action_required","stale"):
        return "inspect_interruption"
    if run.get("conclusion") == "failure" or any(j.get("conclusion") == "failure" for j in jobs):
        return "inspect_failure_logs"
    return "refresh_evidence"
