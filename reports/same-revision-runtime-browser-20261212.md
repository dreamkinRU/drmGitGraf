# Same-revision Browser + real WebView acceptance — 2026-12-12

## Exact code and immutable Studio source

- GitGraf test branch: `test/target-state-plus4-20261211`; **tested code HEAD `11cfbc3c20f535f8723a6307a35e600aa7de0766`**, tree **`a884138496da5c37213506fe3f07195380567a28`**.
- Pinned Studio source: commit `9f31b7dfeb7f3226071e128a2d66d6c07613eaef`, tree `cb7b2e1839fe4da70583a75af17514a66ef3f738`. Studio remained read-only; CI generated ephemeral instrumented checkouts only.
- Reason: former Browser `48901760421` and WebView history-success `48906081033` ran on **different historical GitGraf collector commits**. Historical evidence was not falsely relabeled as a current execution. This review re-ran both on **one new exact collector HEAD**.
- The collector checkout was checked inside each workflow against `GITHUB_SHA`, with its tree emitted in the actual CI log. The Windows probe used the original pinned Studio Tauri/Rust host; the Chromium fixture still uses mocked Tauri and cannot substitute for runtime IPC.

## Independently verified GitGraf CI on same code HEAD

| Workflow | Run | Job | Final result |
| --- | ---: | ---: | --- |
| Python mutation/model | 48910101951 | 150422964339 | **completed/success, 168/168 tests** |
| Repeated benchmark | 48910101950 | 150422964044 | **completed/success**, 5 × 168 |
| IPC structural | 48910101957 | 150422964200 | completed/success |
| Cargo source matrix | 48910102082 | verifier 150423122866 | completed/success, **4/4 workspaces** |
| Isolated Studio Browser | 48910101971 | 150422964234 | completed/success, **2/2 original Chromium fixtures** |
| Real Windows WebView IPC | 48910101998 | 150422964235 | completed/success, **positive history and pagination** |

The benchmark log supplied five process samples (seconds):
`3.3567772520000005, 3.3537929360000014, 3.148615462000002, 3.1564861610000037, 3.182205119999999`.
Independently recomputed median **3.182205119999999 s**. This measures Python process timing, **not** total CI elapsed time. No mandatory gate was skipped, and realized CI reuse saving was **0 s**.

Cargo verifier independently emitted `VERIFIED_CARGO` records for root, `apps/desktop/src-tauri`, `tools/llama-native` and `tools/sandbox-compat`, all bound to the pinned Studio SHA/tree; all four source workspace jobs and verifier succeeded.

## Actual Browser verification

- [GitHub Browser run 48910101971](https://github.com/dreamkinRU/drmGitGraf/actions/runs/48910101971), workflow ID `450515696`, job `150422964234`, HEAD exactly `11cfbc3c20f535f8723a6307a35e600aa7de0766`, `completed/success`; job duration **113 s**.
- Host independently verified **5/5**: run identity, job identity, both source commits/trees, executed log markers, and artifact identity/linkage.
- Exact executed log outputs:

```text
COLLECTOR_SOURCE_VERIFIED 11cfbc3c20f535f8723a6307a35e600aa7de0766 a884138496da5c37213506fe3f07195380567a28
BROWSER_SOURCE_VERIFIED 9f31b7dfeb7f3226071e128a2d66d6c07613eaef cb7b2e1839fe4da70583a75af17514a66ef3f738
BROWSER_FIXTURE_PASS desktop-browser.py
BROWSER_FIXTURE_PASS render-monitor-browser.py
BROWSER_CHROMIUM_PASS 2 fixtures; mocked desktop Tauri IPC; native runtime unverified
```

- Artifact `isolated-studio-chromium-evidence`, ID **16587749965**, size **553134 bytes**, `expired=false`, with linked workflow run ID and collector SHA. Its ZIP contents were not independently downloaded/rehashed; only identity, presence and expiration were checked.

## Actual real native WebView verification

- [GitHub Windows runtime run 48910101998](https://github.com/dreamkinRU/drmGitGraf/actions/runs/48910101998), workflow ID `450484961`, job `150422964235`, HEAD exactly `11cfbc3c20f535f8723a6307a35e600aa7de0766`; both run and job `completed/success`.
- Job started `2026-12-12T01:02:34Z`, completed `01:08:32Z`: **358 s**. Native `cargo build --release --locked` completed in **5m01s**. These measurements are not CI reuse savings.
- Six independent host checks **6/6 PASS**: workflow ID/path/attempt, run ID and successful result, job identity/source/status, exact collector commit/tree, exact Studio commit/tree, and **executed** rather than echoed log lines.
- Actual executed lines:

```text
COLLECTOR_SOURCE_VERIFIED 11cfbc3c20f535f8723a6307a35e600aa7de0766 a884138496da5c37213506fe3f07195380567a28
IPC_HISTORY_FIXTURE_SEEDED session=probe-history-ready generation=probe-generation-1 schema=v2
IPC_WEBVIEW_HISTORY_PASS status hardware history-errors history-success pagination; cancellation unverified
```

- A seeded SQLite schema-v2 session containing a completed generation was read via **real** `read_history` through the pinned Tauri/Rust host in Windows WebView. The probe checked the record and a subsequent empty page. This is intentionally a scoped read-only history test, **not** end-to-end inference or cancellation.

## Platform gates and remaining Technical Readiness blockers

All **six** native Studio platform gates (Core, Desktop, Native, Vulkan, Telemetry, Smoke) were independently refetched as successful GitHub runs and jobs on pinned Studio `9f31b7df`, with workflow paths/IDs and expected names. Combined with the current Browser run, the scoped seven-gate target profile is **7/7** with same-collector Browser evidence. Studio's own nine-gate engineering profile is a separate profile.

Direct source review reverified five missing user-level cancellation surfaces in Studio:

| Source layer | Available at pinned Studio commit? |
| --- | --- |
| DTO `CancelGeneration` | No |
| Policy cancellation action | No |
| Core cancellation dispatcher | No |
| Tauri cancellation IPC | No |
| Cancellation capability | No |
| Internal `WorkerSupervisor::request_stop` | Yes; **not** end-to-end cancellation |

GitGraf technical review now explicitly rejects historic Browser evidence being silently promoted to the current collector. Its source and platform validations, synthetic tests and actual host checks have different roles. Neither Chromium mocks nor model predictions are claimed to prove native cancellation.

**Technical Readiness remains blocked; `technically_ready=false`, `release_authorized=false`.** Cancellation runtime evidence and the five external cancellation interfaces remain absent in pinned Studio; full target fixture/typed IPC and final evidence bundle are not granted by these scoped checks. No change to Studio or main, no merge, no force push, no release authorization.
