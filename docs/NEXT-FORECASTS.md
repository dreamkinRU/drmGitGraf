# Step 0 and four deep, visible forecasts after +4 Cargo/CI experiment

Step 0: Work only on `dreamkinRU/drmGitGraf` branch `test/target-state-plus4-20261211`. Before a write re-fetch HEAD, inspect exact source and tests, preserve compatibility and security controls. Do not modify drmGitGraf main or any drmLLMstudio branch/PR. Publish only atomic CAS (`expected_sha`, `force=false`); write detailed error/verification reports after every two completed stages. +1–+4 select a detailed preview, never launch work. A separate confirmation starts execution via the host. Never portray forecasts as observed GitHub outcomes.

## +1 — Pinned upstream Sandbox manifest

Read `.github/workflows/llama-native.yml`, `tools/sandbox-compat/Cargo.toml` and the pinned external upstream repository/commit used by CI. Obtain its actual manifest if accessible; compare source SHA and target-specific Windows dependency declarations to the existing GitHub manifest snapshot, without copying untrusted code or invoking a worker. If available, add it as a verified graph node and remove only the corresponding blocker. If inaccessible or a version conflict occurs, keep full test coverage. Expected result: fewer unknown Cargo path edges, *not* full resolver certainty or permission to publish native code.

## +2 — Accurate target/feature resolver boundary

Read actual Cargo metadata from each of four workspaces on supported runners or intentionally obtain a trusted metadata artifact. Compare package graph to static TOML analysis, track optional features, target-specific cfg and build/dev edges separately. If a target is omitted, cross-platform regression applies conservatively. If snapshot is stale, invalidate it and re-fetch source HEAD. Expected result: checked dependency mapping for a pinned commit, with errors traced to exact metadata rather than guessed edges.

## +3 — Integrated host-facing patch preview

Use `plan_patch` with concrete guarded file edits, verified observed tree, dependency DAG, trust rules and preflight plan. Compute deterministic final content SHAs and path conflicts; reject missing approvals/HEAD changes. Run allowed read-only checks and negative tests of stale blob, casefold alias, ancestor path, and unknown prerequisites. If all assumptions verified, **only the authorized host** can publish a single atomic commit, then check CI. Expected result: an auditable candidate, not an unattended publisher.

## +4 — Reproducible, representative cross-platform CI comparison

Use approved independent test branches containing *real comparable Rust/desktop changes* only when such writes are explicitly authorized and no PR/main invariants are affected. Compare identical final source tree, fixed workflow definitions, runner identity and toolchain, queue/setup/compile/test timings; include failure and retry runs with exact logs. If a comparable Rust test is not authorized or toolchain unavailable, report the blocker; do not extend the lightweight Python CI saving percentages to full native builds. Expected result: measured end-to-end benefit or evidence against a rollup, with transparent uncertainty.
