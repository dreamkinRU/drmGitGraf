# Independent seven-platform CI evidence review — 2026-12-12

## Branch, source identity and scope

- GitGraf **tested code HEAD**: `35f3cce3f4c9b0e299d92bfa3a3a90d477d245dd`, tree `1cdcf53f3d1672745588b2aee5bb3dd6bc3158e3`, branch `test/target-state-plus4-20261211`.
- Studio **pinned source**: `9f31b7dfeb7f3226071e128a2d66d6c07613eaef`, tree `cb7b2e1839fe4da70583a75af17514a66ef3f738`. GitHub commit/tree independently fetched.
- Studio native CI remains distinct from GitGraf's seven-gate target review. The browser gate is in an isolated GitGraf runner and uses mocked Tauri IPC; it does not prove native runtime functionality.
- Changes are restricted to GitGraf branch. No edits to Studio repository, no main modifications, no release authorization.

## Confirmed source-level defect in former Technical Readiness

Previous `assess_observed` converted a tuple of caller-supplied `CheckEvidence(name,head,"success")` into `studio_ci_state="passed"`, without fetching GitHub runs, jobs, workflow paths, or Browser provenance. This admitted a modeled seven-gate PASS. The new `platform_ci_evidence.verify_platform` requires observed run/job identity and pinned Studio commit/tree. It rejects missing Browser execution markers and associated artifact metadata. The old `studio_checks` parameter is retained for compatibility but is **no longer accepted as independent evidence**.

## Independently fetched seven target gates

Each of the six Studio gate runs/jobs was fetched from GitHub and validated against exact Studio head, successful conclusion and status, workflow numeric ID/path, job names, per-job run ID/head and completion:

| Gate | Workflow ID | Run ID | Job IDs | Result |
| --- | ---: | ---: | --- | --- |
| Core | 446306503 | 48853756004 | 150225886275 | accepted |
| Desktop | 446371515 | 48853756057 | 150225948369 | accepted |
| Native | 446396933 | 48853756096 | 150229184754 | accepted |
| Vulkan | 446427159 | 48853755891 | 150226642706 | accepted |
| Telemetry | 447353115 | 48853756162 | 150225852453, 150225852928 | accepted |
| Smoke | 447504076 | 48853756128 | 150225852519, 150225853040 | accepted |

**Browser** is separate from those six Studio runs. Its GitGraf workflow ID **450515696**, path `.github/workflows/ipc-browser.yml`, actual [run 48901760421](https://github.com/dreamkinRU/drmGitGraf/actions/runs/48901760421), job **150394313694** succeeded on historical GitGraf collector commit **`9a182b2e9f760cb70189a44968d330ef893af6b8`** (tree `446e62cfdb98503d0e8d4a75f92d9661710595a6`). The job log includes:

```text
BROWSER_SOURCE_VERIFIED 9f31b7dfeb7f3226071e128a2d66d6c07613eaef cb7b2e1839fe4da70583a75af17514a66ef3f738
BROWSER_FIXTURE_PASS desktop-browser.py
BROWSER_FIXTURE_PASS render-monitor-browser.py
BROWSER_CHROMIUM_PASS 2 fixtures; mocked desktop Tauri IPC; native runtime unverified
```

Actual GitHub artifact ID **16583868481**, name `isolated-studio-chromium-evidence`, `expired=false`, references the exact Browser run ID and collector head. This evidence is **historical** to the earlier GitGraf collector, but bound to the same pinned Studio source revision. It cannot be relabeled as an execution on current GitGraf HEAD.

**Host-side independent source/run/job/log/artifact assertions: 7/7 gates accepted for this scoped composite platform profile.** This is an actual GitHub API observation checked by the host, separate from the synthetic unit test fixtures. It does NOT establish end-to-end generation or cancellation.

## Actual CI on tested GitGraf code HEAD

| Workflow | Run | Job | Observed result |
| --- | ---: | ---: | --- |
| Python model | 48909218959 | 150419964252 | **success, 166/166 tests, 3.410 s** |
| Structural IPC | 48909218957 | 150419964196 | success |
| Repeated benchmark | 48909218992 | 150419964302 | success, five runs of 166 tests |
| Cargo matrix | 48909219029 | verifier 150420104372 | success, 4 source workspaces |

Benchmark process durations in seconds: `[4.5192945909999995, 4.464360381000002, 4.324773904999997, 4.278540349, 4.246418622]`; median **4.324773904999997 s**. Four Cargo metadata SHA-256 values were independently printed by verifier for Studio source `9f31b7df` and matching tree, with all matrix jobs successful.

Five new negative/positive regression tests `test_platform_ci_evidence.py` were included in the observed 166/166 model success. They cover workflow/path/job tampering, missing Browser, pinned-source tree mismatch, artifact/marker tampering, mocked-IPC labeling and retention of release blockers. Existing `test_technical_observed` now explicitly asserts that synthetic `CheckEvidence` cannot produce an accepted platform state.

## Readiness decision and release controls

- **Seven scoped target platform gates: accepted based on real host-fetched evidence.**
- **Studio engineering CI profile 9/9:** separately confirmed from pinned Studio runs/jobs; it is not identical to the seven target gates.
- **History-success read-only WebView:** earlier scoped runtime [run 48906081033](https://github.com/dreamkinRU/drmGitGraf/actions/runs/48906081033), collector HEAD `839663f52e248fdbc92a5b303dbcb47243521c29`, not silently promoted to the current code HEAD.
- **Cancellation:** five external DTO/policy/Core/Tauri/capability interfaces missing at pinned Studio commit; internal `WorkerSupervisor::request_stop` is not successful user-level cancellation. `technically_ready=false`, `release_authorized=false`. Missing full same-revision target evidence cannot be waived.
- **CI reuse realized savings: 0 seconds.** Changes in benchmark medians across different revisions are not attributed to reuse.

No bypass or relaxation of mandatory gates. No Studio Git writes. No change to main, no merge, no force push. This report-only commit should not produce new source-path-filtered CI.
