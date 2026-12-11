# Heavy Rust / Windows CI A/B protocol (not yet executed)

## Objective and safety boundary

The existing real lightweight GitHub comparison is [REAL-CI-EXPERIMENT.md](REAL-CI-EXPERIMENT.md). The user has not authorized changes to any branch or PR of `dreamkinRU/drmLLMstudio` and specifically prohibits changing its main, PR #154, and PR #155. Therefore do not dispatch a new heavyweight workflow on the source repo, inject new tests, or mutate its branches. Re-running old runs would also be a poor A/B because the compared trees would not be controlled. No native A/B is claimed in this stage.

## Prerequisites for a future approved heavy experiment

1. Explicitly authorize two **separate disposable refs** of drmLLMstudio or a faithful isolated fork where running the same required checks is safe; never touch its protected main or active PR heads.
2. Pin toolchains and runner images, workflow definition blobs, root and standalone Cargo.lock files, third-party upstream exact commit, test fixtures and CPU/Vulkan feature selections.
3. Prepare one set of meaningful yet independent Rust/desktop changes. Both modes must converge to the **same final Git tree SHA**; no guessed patch results are allowed. A shared final tree is necessary but not sufficient for equivalent effective dependency resolution and cached runner state.
4. Sequential mode: publish each independently verified change only after its appropriate preceding CI outcome is observed, then run all mandatory checks. Record actual retry count and logs. Rollup mode: run all cheap independent preflight checks, prepare one gated final patch, publish one atomic commit, then run the *same* mandatory checks; don't suppress failure or skip security workflows.
5. Store per-run creation, runner job start/completion, step timing, CLI/toolchain versions, cache-hit flags, test counts and failures. Analyze both aggregate compute time and wall-clock completion from baseline. Report queue/setup/compile/link/test separately where evidence supports it.
6. Repeat experiments to distinguish random runner variation from systematic savings; a single A/B pair only supports an anecdotal observation.

## Existing evidence / absent evidence

The Windows Core job in [run 48822976947](https://github.com/dreamkinRU/drmLLMstudio/actions/runs/48822976947) logged **real** root `cargo metadata --locked --format-version 1 --no-deps` JSON; portable summary is in `data/observed-cargo-metadata-root.json`. Desktop and Native logs printed the metadata command but redirected its JSON to `/dev/null`; no metadata output for those workspaces or Sandbox was collected. The pinned upstream manifest and exact SHA were fetched separately, but upstream CI subsequently patches native source files **and appends the drm-llm path dependency to Cargo.toml**. This is not a real Windows build.

## Decision

Until an isolated, authorized source/runner is available, retain the previous real Python A/B as the **only** empirical Rollup CI comparison. The heavy A/B remains explicitly **blocked by source-read-only constraints and absent matching native build evidence**, rather than claimed as finished.
