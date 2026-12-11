# drmGitGraf — pure target-state graph + observed GitHub CI

Independent experimental home for `drmSmartBtn` and Target State Execution. The Python model **does not execute GitHub writes, CI, or shell commands**; authenticated host authorization and mandatory platform gates remain separate.

## Capabilities

- Full step zero and five *preview-only* forecast depths +1..+5: [SMART-BUTTON](docs/SMART-BUTTON.md) and [NEXT-FORECASTS](docs/NEXT-FORECASTS.md). Confirm execution separately; previews never publish.
- Deterministic DAG Rollup, safe multi-workspace preflight and path scope: `dependency_graph.py`, `batch.py`, `preflight.py`, `patch_plan.py`.
- Verified first-party 12-manifest Cargo snapshot and independent pinned third-party Sandbox upstream (unsigned external source; prepared fixture adds an unverified drm-llm path edge): `manifest_graph.py`, `sandbox_upstream.py`, `data/observed-cargo-manifests.json`, `data/observed-sandbox-upstream.json`.
- **Real historical root** `cargo metadata --locked --no-deps` parsed from Core CI logs, 8 local root packages / 9 local path edges, compared with pinned manifest graph: `metadata_compare.py`, `data/observed-cargo-metadata-root.json`. Other three workspace metadata results and full Cargo feature resolution **not verified**.
- Host-facing pure integrated final patch/preflight preview, with fail-closed CI coverage and **no write authorization**: `target_pipeline.py`.
- **Real lightweight Python GitHub Actions A/B**: four successive successful jobs (67 s summed) versus one Rollup job (17 s), identical final Git tree: [experiment](docs/REAL-CI-EXPERIMENT.md). This is **not** a Rust/Windows speed-up claim.
- Representative Rust/Windows heavy CI test is **not executed**, because the source repository and its PRs must remain unchanged: [safe protocol](docs/HEAVY-CI-EXPERIMENT.md).
- Detailed reports: [11–12](reports/cycles-011-012.md), [13–14](reports/cycles-013-014.md) (previous stage reports remain available).

Test Python model: `python -m unittest discover -s tests -v`. Native AppContainer, Vulkan, trusted launcher and production IPC checks remain mandatory and were not replaced by this model. Never modify `drmGitGraf/main`, `drmLLMstudio/main` or PR #154/#155 in these experiments. All allowed test-branch publications use `expected_sha` and `force=false`.

Test classification and contract migration: [inventory](docs/TEST-INVENTORY.md).
