# Detailed next-steps forecast — not a record of execution

**Step 0 (always visible):** Work only in `dreamkinRU/drmGitGraf` on an isolated test branch based on verified `0bcc6a1dee49ec26fbb3bfa88e6371e36c32e481`. Read source and real GitHub logs first; distinguish actual and synthetic results; fail closed on unknown dependencies. Check tests, branch/HEAD, required CI, permissions before publish. Use atomic `expected_sha` and `force=false`, never mutate drmLLMstudio, its main, PR #154 or PR #155. After two verified stages write separate failure-and-repair evidence report. Selecting forecast depth must not start execution.

## +1 — inspect published +4 test branch and execute regression checks

Files: changed `dependency_graph.py`, `affected.py`, `preflight.py`, `flow.py`, `tests/test_*`, `benchmarks/observed-example.json`. Confirm branch SHA, compare patch to parent, confirm model-check workflow. Repeat all Python unit tests, inspect failures and exact logs. Cases: success means next stage is manifest ingestion; CI fails => exact log and minimal fix; stale HEAD => reconcile; no workflow => diagnose trigger without claiming success. No native CI should be skipped on future actual Rust patches.

## +2 — derive real Cargo graph and run preflight on an actual target checkout

Files: `drmgitgraf/affected.py`, potential `manifest_reader.py`, Cargo manifests of root, Native, Sandbox and Tauri. Read all real manifests or `cargo metadata`, resolve optional/target-specific dependencies, detect unknown graph members. Test full reverse dependency closure and deep nested packages. Success => produce verified graph; unknown edges => expand scope and block optimized selection; host missing cargo => record blocker, do not claim typecheck success; HEAD moved => invalidate graph.

## +3 — guarded final patch generation with real source merge

Files: potential `patch_plan.py`, `batch.py`, `tests/test_patch_plan.py`. Given verified dependency DAG, generate one candidate patch in isolation. Detect shared-file edits, ancestor path conflicts, incompatible branch heads, external modifications and untrusted tool outputs. Only independent preflight may proceed ahead of CI. Success => final candidate awaiting mandatory checks; conflicts => isolate/manual merge; changed branch => re-fetch and reconcile; permissions absent => no mutation.

## +4 — controlled real GitHub CI A/B comparison

Files: potential `experiment_runner.py`, `ci_metrics.py`, reports. Select comparable authorized branches and a fixed set of small actual source changes; conduct matched sequential vs combined commits, with identical mandatory checks and runner environments where possible. Record queue, toolchain, build, tests, retries, source SHAs and uncertainty. On CI failure collect real error logs, fix confirmed causes then rerun the affected job where allowed. Success => statistically grounded results; noisy host/cache state => inconclusive; safety tests fail => stop candidate. No implicit main or PR merge.

Forecast +1..+4 is a conditional, detailed preview; execution requires a separate explicit confirmation and a fresh GitHub observation.
