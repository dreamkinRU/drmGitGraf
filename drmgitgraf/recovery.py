"""Conservative recovery decisions; no network writes."""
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
