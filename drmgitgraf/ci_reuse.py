"""Evidence-bound advisory CI reuse; mandatory checks are never waived."""
from datetime import datetime

def reusable(previous, current, required):
    """Match exact source, workflow and platform; never skip mandatory gates."""
    if type(previous) is not dict or type(current) is not dict:
        return False
    keys = ("tree", "workflow_digest", "source_tree", "environment_digest", "workflow_id", "workflow_path")
    if any(not isinstance(previous.get(k), (str, int)) or not previous[k] or previous[k] != current.get(k) for k in keys):
        return False
    if type(previous["workflow_id"]) is not int or previous["workflow_id"] <= 0:
        return False
    return (previous.get("status") == "completed" and previous.get("conclusion") == "success"
            and previous.get("check") == required and current.get("check") == required
            and type(previous.get("run_id")) is int and previous["run_id"] > 0
            and type(previous.get("job_id")) is int and previous["job_id"] > 0
            and previous.get("head") == current.get("head")
            and isinstance(previous.get("head"), str) and len(previous["head"]) == 40)

def elapsed_seconds(start, end):
    """Elapsed wall seconds from host-observed GitHub timestamps, not CPU time."""
    if not isinstance(start, str) or not isinstance(end, str):
        raise ValueError("actual timestamps required")
    try:
        a=datetime.fromisoformat(start.replace("Z","+00:00"))
        b=datetime.fromisoformat(end.replace("Z","+00:00"))
        seconds=(b-a).total_seconds()
    except (ValueError,TypeError):
        raise ValueError("invalid timestamps") from None
    if a.tzinfo is None or b.tzinfo is None or seconds < 0:
        raise ValueError("invalid time interval")
    return seconds

def queue_and_execution(run, job):
    """Queue and execution are distinct; a passing run is still mandatory."""
    if (run.get("id") != job.get("run_id")
        or run.get("head_sha") != job.get("head_sha")
        or run.get("conclusion") != "success"
        or job.get("conclusion") != "success"):
        raise ValueError("unverified run or job")
    return {"queue_seconds": elapsed_seconds(run["created_at"], job["started_at"]),
            "execution_seconds": elapsed_seconds(job["started_at"], job["completed_at"])}
