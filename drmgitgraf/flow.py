"""Pure, non-executing drmGitGraf decision model. Never publishes GitHub data."""
from dataclasses import dataclass
from enum import Enum


class Signal(str, Enum):
    HEAD_CHANGED = 'head_changed'
    FAILED = 'failed'
    INTERRUPTED = 'interrupted'
    PENDING = 'pending'
    PASSED = 'passed'
    UNKNOWN = 'unknown'


class Action(str, Enum):
    RECONCILE = 'refresh_head_and_sources'
    REPAIR = 'read_failure_logs_and_repair_confirmed_issue'
    REVIEW = 'independent_nonconflicting_review'
    ADVANCE = 'guarded_next_feature'
    DIAGNOSE = 'diagnose_unresolved_state'


ROUTES = {
    Signal.HEAD_CHANGED: Action.RECONCILE,
    Signal.FAILED: Action.REPAIR,
    Signal.INTERRUPTED: Action.DIAGNOSE,
    Signal.PENDING: Action.REVIEW,
    Signal.PASSED: Action.ADVANCE,
    Signal.UNKNOWN: Action.DIAGNOSE,
}


@dataclass(frozen=True)
class Evidence:
    expected_head: str
    observed_head: str | None
    checks: tuple[str, ...]

    def classify(self) -> Signal:
        if self.observed_head is None:
            return Signal.UNKNOWN
        if self.expected_head != self.observed_head:
            return Signal.HEAD_CHANGED
        if not self.checks:
            return Signal.UNKNOWN
        if any(c == 'failure' for c in self.checks):
            return Signal.FAILED
        if any(c in ('cancelled', 'timed_out', 'action_required', 'stale') for c in self.checks):
            return Signal.INTERRUPTED
        if any(c in ('pending', 'in_progress', 'queued') for c in self.checks):
            return Signal.PENDING
        if all(c == 'success' for c in self.checks):
            return Signal.PASSED
        return Signal.UNKNOWN


@dataclass(frozen=True)
class Preview:
    signal: Signal
    action: Action
    description: str


def next_step(evidence: Evidence) -> Preview:
    signal = evidence.classify()
    return Preview(signal, ROUTES[signal], {
        Signal.HEAD_CHANGED: 'Refresh HEAD, reread changed files and reconcile work.',
        Signal.FAILED: 'Read actual failing CI logs; repair only confirmed errors.',
        Signal.INTERRUPTED: 'Inspect cancellation/timeout before re-running; do not classify as a source defect.',
        Signal.PENDING: 'Do independent nonconflicting review while CI runs.',
        Signal.PASSED: 'Continue the next authorized feature after reading sources.',
        Signal.UNKNOWN: 'Diagnose missing or contradictory evidence before changes.',
    }[signal])


def forecast_requests(depth: int) -> tuple[str, ...]:
    """Ten UI preview depths; no operation is executed by selection."""
    if type(depth) is not int or depth not in range(1, 11):
        raise ValueError('Only +1 through +10 forecast depths supported')
    return tuple(f'preview conditional target state at depth {n}' for n in range(1, depth + 1))


def cycle_requests(count: int) -> tuple[str, ...]:
    """Host-confirmed, sequential cycles; never assert outcomes in advance."""
    if type(count) is not int or count not in range(1, 11):
        raise ValueError('Only +1 through +10 requested cycles supported')
    return tuple('observe, classify, act only with permission, verify, re-plan' for _ in range(count))
