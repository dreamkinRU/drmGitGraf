# Controlled GitHub Actions comparison, 2026-12-11

This experiment is the first **real GitHub Actions A/B test in drmGitGraf**. It is **not** a Rust build, AppContainer test, or demonstration that all future integrations can be collapsed into one CI. Source project drmLLMstudio and its PRs were read-only throughout.

## Controlled setup

- Both experiment branches forked the same verified drmGitGraf commit `3f756ec069c99d5bb621bdd4f2d439002b585307`.
- Four independent, real regression test files were added: `tests/test_ci_ab_a.py`, `tests/test_ci_ab_b.py`, `tests/test_ci_ab_c.py`, `tests/test_ci_ab_d.py`.
- **Sequential branch:** `experiment/ci-sequential-20261211`, one atomic commit per file, four push-triggered workflow runs.
- **Rollup branch:** `experiment/ci-rollup-20261211`, one atomic commit with all four files, one push-triggered workflow run.
- Verified **identical final Git tree SHA**: `aea7074c5ab265e9d005145693c9e533239f8b18`.
- Workflow: unchanged `.github/workflows/model-checks.yml`, Linux Python unittest; none of the required Windows/Rust checks from drmLLMstudio were disabled or affected.

## Real observed results

| Mode | Commit HEAD | GitHub run | UTC created → updated | Elapsed | Tests | Result |
|---|---|---|---|---:|---:|---|
| Sequential 1 | `2aa877cfb842282bb5225912fae4c99983cb8dd7` | [48832861032](https://github.com/dreamkinRU/drmGitGraf/actions/runs/48832861032) | 17:08:21 → 17:08:35 | 14s | 56 | success |
| Sequential 2 | `39e598d0f17ae1d7886dcb2b88373ed5b7676069` | [48832875847](https://github.com/dreamkinRU/drmGitGraf/actions/runs/48832875847) | 17:08:26 → 17:08:44 | 18s | 57 | success |
| Sequential 3 | `ebb864310d04ed59045b054f7c11c06f3f3b543e` | [48832892816](https://github.com/dreamkinRU/drmGitGraf/actions/runs/48832892816) | 17:08:32 → 17:08:50 | 18s | 58 | success |
| Sequential 4 | `a6fa2bf592f8601242cbeb2b7a4830c0ae5106b0` | [48832906821](https://github.com/dreamkinRU/drmGitGraf/actions/runs/48832906821) | 17:08:36 → 17:08:53 | 17s | 59 | success |
| Rollup | `e34b9aa684983770bece438ca36bc5cd10158f37` | [48832923094](https://github.com/dreamkinRU/drmGitGraf/actions/runs/48832923094) | 17:08:41 → 17:08:58 | 17s | 59 | success |

**Aggregate per-run elapsed time:** sequential 67s, rollup 17s, reduction 50s (approximately 74.6%). **Number of completed runs:** 4 versus 1. This is measured, not modeled.

**Important limitation:** sequential CI runs overlapped in wall-clock time; the observed sequential first-created to last-updated window was 32s, while rollup was 17s. These are not controlled end-to-end times for human coding and waiting. GitHub `run_started_at` matched created timestamps, so runner queue versus initialization time cannot be cleanly separated from run metadata. Job-step times and selected Python test counts were checked using decoded job logs. This experiment uses deliberately independent and inexpensive Python regression tests: a complex Rust PR with interdependent fixes, caching, Windows machines and real test failures can behave differently. The experiment demonstrates fewer CI invocations, not a general 75% reduction in project delivery time or billed minutes.

## Safety

Only temporary experiment refs in drmGitGraf were created/updated, each ref fast-forwarded with `expected_sha` and `force=false`. `drmGitGraf/main` and `drmLLMstudio` were unchanged. This test is intentionally not an A/B experiment on `drmLLMstudio` because that would violate the read-only restriction and potentially launch costly protected workflows.

For machine-checkable observed evidence, see [`data/ci-ab-results.json`](../data/ci-ab-results.json). The synthetic model in `benchmarks/observed-example.json` remains separate.
