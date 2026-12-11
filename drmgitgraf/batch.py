"""Plan the +3 target state without executing or publishing it."""
from dataclasses import dataclass
from .dependency_graph import Change, Rollup, plan_rollup
from .preflight import Preflight, plan_preflight


@dataclass(frozen=True)
class TargetState:
    rollup: Rollup
    preflight: Preflight
    publishable: bool
    blockers: tuple[str, ...]


def target_state(changes: tuple[Change, ...], available_tools: frozenset[str]) -> TargetState:
    plan = plan_rollup(changes)
    paths = tuple(sorted({p for change in changes for p in change.paths}))
    preflight = plan_preflight(paths, available_tools)
    issues = []
    if plan.shared_paths:
        issues.append('overlapping file edits require manual source reconciliation')
    if plan.uncertainties:
        issues.append('unknown prerequisites need observed evidence')
    issues.extend(preflight.blocked)
    issues.append('host must verify resulting patch, tests, HEAD and publication authorization')
    # Deliberately never grants write authority: this pure plan only proposes.
    return TargetState(plan, preflight, False, tuple(issues))
