# drmGitGraf — pure target-state graph + real CI experiments

Independent experimental home for `drmSmartBtn` and Target State Execution. The model **does not execute GitHub writes, CI, or shell commands**. GitHub publishing and approval are host responsibilities.

## Verified capabilities

- Detailed immutable step-zero and forecast depths +1..+4, with a separate confirmation button, documented in [SMART-BUTTON](docs/SMART-BUTTON.md).
- Dependency DAG and safe rollup planning: `drmgitgraf/dependency_graph.py`, `batch.py`.
- Conservative affected-package and multi-workspace cheap-preflight recipes: `affected.py`, `preflight.py`.
- Verified Cargo.toml snapshot parsing including target/build/dev/optional dependencies and an unresolved dynamically-fetched upstream: `manifest_graph.py`, [Cargo snapshot](data/observed-cargo-manifests.json).
- Offline candidate patch with expected HEAD, source blob anchors and conflict checks: `patch_plan.py`.
- Actual GitHub Actions A/B, four sequential runs versus one Rollup, identical final source tree, [evidence](docs/REAL-CI-EXPERIMENT.md) and [machine data](data/ci-ab-results.json). This is only a lightweight Python CI demonstration, not measured Windows/Rust savings.
- [Detailed stage reports 7–8](reports/cycles-007-008.md) and [9–10](reports/cycles-009-010.md).
- [Detailed next-step forecast +1..+4](docs/NEXT-FORECASTS.md).

Offline verification: `python -m unittest discover -s tests -v`. The repository's own GitHub CI also runs these Python tests. Rust toolchains and platform-specific Windows/Vulkan/AppContainer checks are not available in the modeling container and remain mandatory where required.

Do **not** change drmGitGraf main, drmLLMstudio main, PR #154 or PR #155 while experimenting on the dedicated test branch. All expected-sha guards and non-force fast-forwards remain required. No merge is requested.
