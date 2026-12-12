# Cancellation gap and independent Technical Readiness — 2026-12-12

## Source identity and restrictions

GitGraf code HEAD **`4e63e01551463004779948d848e080633d920488`**, tree **`a85606bcf79fc75275f572ef03b4c7d18168fe37`**, branch `test/target-state-plus4-20261211`. Studio source pinned to commit **`9f31b7dfeb7f3226071e128a2d66d6c07613eaef`**, tree **`cb7b2e1839fe4da70583a75af17514a66ef3f738`**, independently fetched from GitHub. All Studio accesses were read-only. Main was not modified; this report cannot authorize release.

## Verified cancellation gap in pinned Studio

Six exact source files were independently fetched and inspected:

| Layer | Source | Observed |
| --- | --- | --- |
| Typed command | `crates/drm-contracts/src/dto.rs` | `Command` has `Generate` and `ReadHistory`, but no `CancelGeneration` |
| Authorization | `crates/drm-policy/src/lib.rs` | `Action` has `Generate`, but no cancellation action |
| Core dispatch | `crates/drm-composition/src/lib.rs` | `Core::submit` permits status, hardware, create-session, read-generation, read-history only; no cancellation dispatcher |
| Tauri IPC | `apps/desktop/src-tauri/src/main.rs` | Registered commands are `read_status`, `read_hardware`, `read_history` only |
| Capability | `apps/desktop/src-tauri/capabilities/diagnostics.json` | Grants status, hardware, history only |
| Worker machinery | `crates/drm-runtime/src/worker.rs` | `request_stop` can emit `WorkerEvent::SendCancel`, but does not attest delivery or exit |

**Five missing interfaces + one internal worker-stop facility.** There is no full authorization-to-IPC-to-worker cancellation chain at the pinned Studio SHA. Source inspection is not a Rust typecheck, but missing public commands are directly established. An internal worker-stop request is not evidence that a generation was cancelled.

## GitGraf implementation, independently checked

- `drmgitgraf/cancellation_inventory.py`: fail-closed six-file inventory (DTO, policy, Core, Tauri, capability, worker), distinguishing internal stop from end-to-end cancellation. Missing or unverified source prevents positive assessment.
- `drmgitgraf/technical_readiness.py`: accepts optional cancellation inventory; incomplete chain retains `IPC cancellation command absent in pinned Studio`. Even a complete source inventory would still require **actual runtime cancellation evidence**.
- `drmgitgraf/target_pipeline.py`: forwards independently supplied inventory into technical status and preserves **all seven required target platform gates**, without publication authority.
- `tests/test_cancellation_inventory.py` and `tests/test_target_pipeline.py`: negative source and pipeline regressions.

First commit `a233eb3b4e8182fad0b5100769c2a5aaa86d4b1e` failed Model and Benchmark on malformed Python regex escaping. Actual failure trace in Model run `48907920214` was `re.error: missing ), unterminated subpattern`. Corrective commit `99593f7b575d041081abd442934958c77ba500d9` fixed regex; integration commit `4e63e01551463004779948d848e080633d920488` added guarded pipeline plumbing. These failed jobs are **not** erased from the audit trail.

## Verified latest GitGraf CI on code HEAD

| Workflow | Run | Job | Result |
| --- | --- | --- | --- |
| Model | 48908338024 | 150416965207 | success, **161/161 tests**, 3.758 s test runner |
| Benchmark | 48908338022 | 150416964684 | success, 5 × 161, **3.009549925 s median** |
| Structural IPC | 48908338035 | 150416964816 | success |
| Cargo | 48908338023 | verifier 150417154161 | success, all 4 workspace jobs also succeeded |

Benchmark five measured process samples (s): `3.034296843, 3.015837416, 2.9824106000000015, 3.0095499250000017, 2.9872092420000023`. These are process samples, not total CI times and not attributable to reuse. Realized CI reuse savings remain **0 s**.

## Independent Studio CI reconciliation

For pinned Studio `9f31b7df...`, the actual GitHub run AND all corresponding job states were independently checked as `completed/success`:

- Core: run `48853756004`, job `150225886275`
- Desktop: run `48853756057`, job `150225948369`
- Native: run `48853756096`, job `150229184754`
- Vulkan: run `48853755891`, job `150226642706`
- Telemetry: run `48853756162`, jobs `150225852453, 150225852928`
- Smoke: run `48853756128`, jobs `150225852519, 150225853040`
- Sandbox: run `48853755875`, job `150225851184`
- Shared environment: run `48853756280`, job `150226759402`
- Engineering evidence: run `48853756141`, job `150225852056`

This independently confirms **9/9 Studio engineering workflow and job outcomes**. Final acceptance is additionally successful (run `48853756183`, job `150225852583`). GitGraf's seven-gate target profile is **not the same set** as Studio's nine-gate engineering profile. Its Browser gate is supported separately by the isolated GitGraf Chromium run `48901760421` (2/2 original Playwright fixtures, mocked desktop Tauri). Browser PASS must never be treated as cancellation IPC runtime PASS.

Previously observed real WebView history-success, run `48906081033`, job `150409243004`, collector HEAD `839663f52e248fdbc92a5b303dbcb47243521c29`, was independently accepted by exact run/job/commit/tree/marker checks. That evidence is *scoped to its own code SHA* and cannot silently be rebound to the latest code HEAD.

## Technical Readiness decision

**technically_ready = false; release_authorized = false.**

Confirmed blockers: five missing cancellation layers in pinned Studio, no actual generation/cancellation runtime observation, and no complete same-revision independent final target evidence bundle. All seven GitGraf target gates remain required; the nine Studio engineering gates are a separate verified CI profile. Source-level cancellation inventory is advisory and cannot authorize publication or override actual CI. No main modifications, no Studio repository writes, no force push, no release authorization.

The next actionable implementation of cancellation would require an explicitly authorized change to Studio, outside this read-only scope. A GitGraf-only cancellation simulator must not be used to claim real Studio cancellation.
