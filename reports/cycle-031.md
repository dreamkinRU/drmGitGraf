# Cycle 31: independent technical-readiness assessment

## Tested code revision
Collector `eb465b85a8964014f2453342d52b0397ca636132`, tree `e29d6edfe649440ab5eb3787e62ac592892730f2`, parent `30f9766f8031ab57cec1d9cf83e15ff7af227f9a`.
Pinned Studio `9f31b7dfeb7f3226071e128a2d66d6c07613eaef`, tree `cb7b2e1839fe4da70583a75af17514a66ef3f738`. Both commit/tree identities independently read through GitHub.

New API `technical_readiness.assess_observed` and `TargetReview.technical_status` require host-observed per-kind run/job/log and a separately evaluated seven-workflow Studio gate. Unsupported/missing evidence fails closed. Historical runtime evidence from a different collector HEAD is not promoted to this HEAD. Release authority always remains false.

## CI on tested revision
| CI | Run | Job | Result |
| --- | ---: | ---: | --- |
| Python Model | 48899874717 | 150387856209 | success, **152/152 tests**, 3.894 s |
| Structural IPC | 48899874713 | 150387855987 | success |
| Repeated benchmark | 48899874702 | 150387856149 | success, five runs of 152 tests |
| Cargo matrix | 48899874710 | verifier 150388153408 | success, four workspace digests |

Actual benchmark samples (s): `[5.096951265999998, 4.965316641000001, 4.998749998000001, 4.981151044999997, 5.072794564999995]`; median **4.998749998000001 s**. Previous `d5a19208` median 2.9192572759999997 s. No causal inference; no proven CI reuse savings. Root, desktop, native and sandbox metadata verifier hashes are exactly the same four SHA-256 values as earlier observed.

## Independent host replay
Actual GitHub run/job/log IDs:
- Structural: run 48899874713, job 150387855987, GitGraf workflow 450309263 / `.github/workflows/ipc-structural.yml`, Studio source above.
- Mutation: run 48899874717, job 150387856209, workflow 450089351 / `.github/workflows/model-checks.yml`, GitGraf source above.
- Benchmark: run 48899874702, job 150387856149, workflow 450302525 / `.github/workflows/repeated-model.yml`, GitGraf source above.

A standalone **actual Python execution** of transcribed `verify_kind` / `verify_check` / `summarize` logic, using these separately fetched GitHub API values and log lines, accepted 3/3 sources and rejected wrong workflow ID/path, wrong HEAD and source for each kind. It also rejected the previously successful runtime run 48896121886 at collector 83dbe809 when assessed under collector `eb465b85a8964014f2453342d52b0397ca636132`. This replay was not a byte-identical checkout and does not replace full target pipeline execution. Both new TechnicalObservedTests passed in the full 152-test CI suite.

## Technical decision
**technically_ready: false. release_authorized: false.** The scoped Technical Readiness engine implementation and negative regressions are accepted; the complete target is NOT accepted for deployment.

Open evidence blockers:
1. Current collector HEAD lacks an independently bound WebView runtime run; earlier read-only WebView probe is historical.
2. Successful-history retrieval remains untested. The cancellation command is absent in pinned Studio.
3. Independently fetched seven Studio platform workflow/job outcomes for the exact target revision have not been presented to this engine.
4. Full target fixture, typed IPC and complete final pipeline review still need independent acceptance beyond the standalone CI evidence.

No new Studio commits or changes to `main`. No release authorization. No workflow success is reinterpreted as permission to skip mandatory gates. No measured cache-related time saving is claimed.

All work was published with Git Data commit/tree + `expected_sha`, `force=false`; report-only commits do not trigger the current source-path-filtered CI.
