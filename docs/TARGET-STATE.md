# Target State Execution +3 (experimental)

**Goal:** compute one candidate final state for up to three dependent changes, execute available cheap independent checks first, and avoid avoidable full CI reruns. This is a conservative planning aid; no GH writes or job dispatch are performed by its Python modules.

## Observation (stage +1)

Use real GitHub Actions run metadata and job logs from an explicitly identified commit; never compare durations from different revisions without labeling them. `ci_metrics.run_timing` splits queue time from elapsed workflow time. `estimate_log_spans` approximates elapsed intervals between `##[group]Run` markers (NOT exact job-step runtime). Runner provisioning and post-processing can be included. Measure rather than assume cache effectiveness.

## Graph (stage +2)

`Change(key, paths, requires, unknowns)` gives a path-scoped operation with prerequisite IDs. `plan_rollup` topologically sorts all changes and packs simultaneously ready, disjoint edits into waves. It rejects missing prerequisites, cycles and invalid paths. Shared-path writes are flagged **even if ordered**: textual or semantic patch conflict must be resolved by a human/host with source evidence. Unknown constraints block automatic promotion. `target_state` returns a candidate; `publishable` is intentionally always `False`, since only an authorized external host with fresh HEAD and verified checks can publish.

This is analogous to a rollup but is not a git merge algorithm, nor a bypass of CI gates. Each actual source change and prerequisite remains necessary; no speculative result is treated as observed.

## Fast preflight (stage +3)

`preflight.plan_preflight` constructs **argv arrays**, never a shell command string and never executes them. For changed Rust source, with Cargo present, it suggests `cargo fmt --all -- --check`, `cargo metadata --locked --format-version 1 --no-deps`, and `cargo check --workspace --all-targets --locked` for the root workspace. Other workspaces and platform-specific Windows/Vulkan tests remain mandatory in CI. For desktop it suggests `npm run build` only when npm is present and installed dependencies are provisioned. Missing tools are reported as blocked, not successful.

`affected.affected_packages` computes reverse dependency closure **only from an explicitly verified manifest graph**. Unknown files, global changes, and missing internal dependency edges expand to all packages. `preflight.required_workflows` selects a conservative CI shortlist based on the observed drmLLMstudio workflows; it may overselect and **must not** be used to disable required GitHub checks.

`drmgitgraf/ci_metrics.py` supports repeatable metadata/log accounting. The lightweight drmGitGraf CI runs only offline Python tests. It does not substitute for the Windows native security, lifecycle, launcher, Vulkan or desktop checks in drmLLMstudio.

## End-to-end host handoff

1. Fetch current source/head and actual dependency manifests, classify environmental limits.
2. Define changes and independently validate each prerequisite; produce `TargetState` with review flags.
3. Prepare one candidate patch in an isolated worktree; run cheap preflight first.
4. Review conflicts and unknowns, perform real affected tests and security checks.
5. Re-fetch exact HEAD/branch, validate target and approvals. Publish a fast-forward commit atomically with `expected_sha`, `force=false` only if authorized.
6. Run mandatory workflows; if any fail, retrieve exact logs and repair confirmed causes, then revalidate.
7. Report verified results and regenerate +1–+5 forecast; never claim future branch results occurred.

The repository itself has no GitHub credentials, process launcher or automated publisher.
