# drmGitGraf — adaptive execution graph v0.1

`drmGitGraf` is the project name. The **execution graph** is an internal planning model, not a second product named drmExecutionGraph.

## Cycle algorithm

1. **Observe** real HEAD, branch, CI, permissions, PR draft/base, and relevant sources via connector tools.
2. **Classify** evidence in priority order: `head_changed`, `failed`, `pending`, `passed`, `unknown`.
3. **Choose** exactly one evidence-grounded next action: refresh/reconcile; inspect failure log and repair; independent review; guarded feature work; or diagnostics.
4. **Act** through host capabilities with appropriate authorization and CAS. Never emit speculative tool results.
5. **Verify** actual post-action state and update the next-step preview. If verification is absent, mark partial and preserve the unresolved dependency.
6. For `+2`, repeat steps 1–5 using the **new** observed state; never execute two guesses from a stale plan.

For failure: first obtain the real failing step/log, reproduce or reason from exact source, then make the smallest confirmed fix and verify. For pending: work only on an independent, nonconflicting check. For unknown: diagnose instead of manufacturing success.

## Truthfulness and invariants

- A completed cycle is an **observed** check/action with a verified result, not a time estimate or an attempt count.
- Two cycles are a target, not a guarantee. Report exactly how many completed and why remaining work is blocked.
- Host-side cancellation, permissions, external CI, network errors and concurrent HEAD updates override the planned route.
- The graph cannot decide the "one true path" under all future surprises. It selects a currently defensible path and recalculates.
- `+1` and `+2` do **not** bypass external approval, CI or branch protection.
