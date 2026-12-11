"""Exact-tree reuse only; no inferred path equivalence."""
def reusable(previous, current, required):
    keys = ("tree", "workflow_digest", "source_tree", "environment_digest")
    if any(not isinstance(previous.get(k), str) or not previous[k] or previous[k] != current.get(k) for k in keys):
        return False
    return (previous.get("status") == "completed" and previous.get("conclusion") == "success"
            and previous.get("check") == required and current.get("check") == required)
