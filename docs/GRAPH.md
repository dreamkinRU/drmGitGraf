# drmGitGraf execution graph v0.2

This **drmGitGraf** model distinguishes predicted branches from verified state. It is not a second project named `drmExecutionGraph`.

1. Observe actual HEAD, workflow metadata, job logs, sources, manifests, branch rules and tool availability.
2. Build a dependency DAG for proposed changes. Record explicit paths and unknown prerequisites.
3. Predict the +1–+4 target states with conditional success/failure/pending/head-changed branches. Never assert a hypothetical result occurred.
4. Apply **rollup** to independent file-disjoint changes; preserve dependency ordering for dependent changes. Shared files require manual reconciliation and reinspection.
5. Precompute only safe independent read-only work and offline tests. Do not submit a GitHub mutation on the basis of an anticipated success.
6. Use conservative affected-package reverse dependencies and mandatory workflow mapping to choose cheap preflight; never silently bypass security/lifecycle/platform checks.
7. After explicit approval, execute the prepared target patch through a trusted host, run available real tests, re-fetch HEAD, atomically publish with expected SHA and non-force fast-forward if authorized.
8. Re-read CI, repair only actual errors, invalidate predictions dependent on changed evidence, and report real completion.

`dependency_graph.py`, `affected.py`, `preflight.py`, `batch.py`, and `ci_metrics.py` are **pure offline models**. No GitHub writes, automatic task runner or scheduler is implemented here. Model results describe a possible target state, not actual release readiness.

When preflight toolchains are absent, log blockers. No choice of +4 eliminates dependencies or proves code correctness; grouping saves CI starts only when independent preparatory checks actually catch defects before an integrated run.
