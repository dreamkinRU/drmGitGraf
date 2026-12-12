"""Bind each CI evidence kind to an independently fetched workflow and source."""
from dataclasses import dataclass
from .readiness_evidence import verify_check

WORKFLOW_SOURCES = {
    "structural": (450309263, ".github/workflows/ipc-structural.yml", "compare"),
    "mutation": (450089351, ".github/workflows/model-checks.yml", "pure-model"),
    "benchmark": (450302525, ".github/workflows/repeated-model.yml", "repeat"),
    "runtime": (450484961, ".github/workflows/ipc-runtime.yml", "runtime"),
}

@dataclass(frozen=True)
class RuntimeStatus:
    observed: bool
    read_only_diagnostics: bool
    history_success_verified: bool = False
    cancellation_verified: bool = False

def verify_workflow(kind, run, job):
    try:
        workflow_id, path, job_name = WORKFLOW_SOURCES[kind]
    except KeyError:
        raise ValueError("unsupported evidence kind") from None
    if (type(run.get("workflow_id")) is not int or run["workflow_id"] != workflow_id
        or run.get("path") != path or job.get("name") != job_name
        or type(run.get("run_attempt")) is not int or run["run_attempt"] < 1):
        raise ValueError("workflow identity mismatch")

def verify_kind(claim, run, job, log, collector_commit, studio_commit):
    verify_workflow(claim.kind, run, job)
    source = studio_commit if claim.kind in ("structural", "runtime") else collector_commit
    if not source or not collector_commit or not collector_commit.get("sha"):
        raise ValueError("independent source missing")
    return verify_check(claim, run, job, collector_commit["sha"], source, log)

def runtime_status(claim, run, job, log, collector_commit, studio_commit):
    if claim.kind != "runtime":
        raise ValueError("not a runtime claim")
    verify_kind(claim, run, job, log, collector_commit, studio_commit)
    import re
    lines = [re.sub(r"^\\S+Z ", "", line).strip() for line in log.splitlines()]
    history = "IPC_WEBVIEW_HISTORY_PASS status hardware history-errors history-success pagination; cancellation unverified" in lines
    return RuntimeStatus(True, True, history, False)
