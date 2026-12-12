"""Host-observed CI evidence; static checks never establish runtime readiness."""
from dataclasses import dataclass
import re
from .performance import summarize

@dataclass(frozen=True)
class ObservedCheck:
    kind: str
    collector_head: str
    source_head: str
    source_tree: str
    run_id: int
    job_id: int

def verify_check(claim, run, job, expected_collector, source_commit, log):
    """Run, job, source commit and log must be independently fetched by host."""
    if (claim.collector_head != expected_collector or run.get("head_sha") != expected_collector
        or job.get("head_sha") != expected_collector or run.get("id") != claim.run_id
        or job.get("id") != claim.job_id or job.get("run_id") != claim.run_id
        or run.get("status") != "completed" or run.get("conclusion") != "success"
        or job.get("status") != "completed" or job.get("conclusion") != "success"
        or source_commit.get("sha") != claim.source_head
        or source_commit.get("tree",{}).get("sha") != claim.source_tree):
        raise ValueError("CI provenance mismatch")
    lines=[re.sub(r"^\S+Z ","",line).strip() for line in log.splitlines()]
    if claim.kind == "structural":
        if job.get("name") != "compare" or "IPC_STRUCTURAL_MATCH 4 declarations; runtime not verified" not in lines:
            raise ValueError("structural evidence absent")
    elif claim.kind == "mutation":
        if job.get("name") != "pure-model" or not all(any(line.startswith(name+" (") and line.endswith(" ... ok") for line in lines) for name in ("test_source_mutations","test_signature_mutations")):
            raise ValueError("mutation evidence absent")
    elif claim.kind == "benchmark":
        import json
        records=[json.loads(line[len("REPEATED_MODEL_TIMING "):]) for line in lines if line.startswith("REPEATED_MODEL_TIMING ")]
        if job.get("name") != "repeat" or len(records)!=1 or len(records[0]["samples"])!=5 or summarize(records[0]["samples"])!=records[0]["summary"]:
            raise ValueError("benchmark evidence absent")
    elif claim.kind == "runtime":
        diagnostic = "IPC_WEBVIEW_PROBE_PASS status hardware history-errors; cancellation and history-success unverified"
        history = "IPC_WEBVIEW_HISTORY_PASS status hardware history-errors history-success pagination; cancellation unverified"
        fixture = "IPC_HISTORY_FIXTURE_SEEDED session=probe-history-ready generation=probe-generation-1 schema=v2"
        if job.get("name") != "runtime" or not (diagnostic in lines or (history in lines and fixture in lines)):
            raise ValueError("WebView runtime evidence absent")
    else:
        raise ValueError("unsupported evidence kind")
    return claim

def review_observed(target, captures, expected_collector, source_commit, collector_commit=None):
    """Each capture is claim, independently fetched run, job and log."""
    from .release_readiness import Readiness
    blockers=set(target.blockers)
    accepted=set()
    for claim,run,job,log in captures:
        try:
            from .provenance import verify_kind
            if collector_commit is None or collector_commit.get("sha") != expected_collector:
                raise ValueError("independent collector commit missing")
            accepted.add(verify_kind(claim,run,job,log,collector_commit,source_commit).kind)
        except (ValueError,TypeError,KeyError) as exc:
            blockers.add("invalid observed evidence: "+str(exc))
    for kind in ("structural","mutation","benchmark"):
        if kind not in accepted:
            blockers.add(kind+" evidence incomplete")
    history = False
    # Each history marker must belong to its own independently accepted run/job.
    # An invalid capture cannot borrow the validity of another runtime claim.
    for claim,run,job,log in captures:
        if claim.kind == "runtime":
            try:
                from .provenance import runtime_status
                if runtime_status(claim, run, job, log, collector_commit, source_commit).history_success_verified:
                    history = True
            except (ValueError, KeyError, TypeError, AttributeError):
                pass
    if "runtime" in accepted:
        if not history:
            blockers.add("IPC successful-history evidence incomplete")
        blockers.add("IPC cancellation command absent in pinned Studio")
    else:
        blockers.add("IPC runtime evidence incomplete")
    if not target.ready_for_host_review:
        blockers.add("target review incomplete")
    return Readiness(tuple(sorted(blockers)))
