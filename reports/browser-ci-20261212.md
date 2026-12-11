# Isolated Chromium browser evidence — observed acceptance

## Source identity

GitGraf collector HEAD `9a182b2e9f760cb70189a44968d330ef893af6b8`, tree `446e62cfdb98503d0e8d4a75f92d9661710595a6`.
Studio read-only source `9f31b7dfeb7f3226071e128a2d66d6c07613eaef`, tree `cb7b2e1839fe4da70583a75af17514a66ef3f738`. Both source Git objects independently obtained from GitHub after execution.

Workflow `.github/workflows/ipc-browser.yml` (workflow ID `450515696`), [run 48901760421](https://github.com/dreamkinRU/drmGitGraf/actions/runs/48901760421), job `150394313694`, event push, attempt 1; host-fetched run and job both `completed/success` with head SHA `9a182b2e9f760cb70189a44968d330ef893af6b8`. Job started 2026-12-11 23:55:12 UTC and completed 23:56:50 UTC: 98 s elapsed.

## Actual browser logs

Exact executed markers, independently fetched via GitHub job log endpoint:

```text
BROWSER_SOURCE_VERIFIED 9f31b7dfeb7f3226071e128a2d66d6c07613eaef cb7b2e1839fe4da70583a75af17514a66ef3f738
PASS: desktop React fixture; screenshots are not native/real telemetry evidence; Chromium 158.0.8127.0
BROWSER_FIXTURE_PASS desktop-browser.py
PASS: original DOM/SVG surfaces, hidden-to-visible update, RAM pressure policy, metrics, shutdown; Chromium 158.0.8127.0
BROWSER_FIXTURE_PASS render-monitor-browser.py
BROWSER_CHROMIUM_PASS 2 fixtures; mocked desktop Tauri IPC; native runtime unverified
```

All build and fixture steps passed. The desktop frontend and original drmRender plugin were built in an isolated checkout with Playwright 1.56.0 and actual Chromium. Screenshot fixture outputs never overwrite source-approved images. A favicon 404 appears in the localhost fixture server log but did not fail the page assertions.

Artifact `isolated-studio-chromium-evidence`, ID `16583868481`, was independently listed in the run artifact API (size 553134 bytes, not expired). Upload log says five files and an uploaded ZIP SHA-256 `1951994ea678b28975f75d6897d0c3db261073a6a24e06a18e1a2f591a755462`. [GitHub artifact link](https://github.com/dreamkinRU/drmGitGraf/actions/runs/48901760421/artifacts/16583868481). Archive contents were not independently downloaded/rehashed during this review; artifact presence, manifest name, size and log digest were confirmed.

## Independent host assertions

GitHub run identity (ID, head, workflow path, completion and success), GitHub job identity (ID, run ID, head, completion and success), collector and Studio commit/tree, all four required executed markers and artifact ID/name/not-expired were independently compared. **5/5 PASS**. This is host-side verification using actual API responses, not a byte-identical Python replay or a substituted model claim.

## Scope and remaining blockers

Browser acceptance is **PASS** for 2/2 original Playwright/Chromium fixtures. `desktop-browser.py` injects mock `window.__TAURI_INTERNALS__`; browser PASS is not a real Tauri IPC observation. `render-monitor-browser.py` uses original DOM/SVG plugin, not the native desktop host.

Independent real WebView runtime CI on this code head, [run 48901760275](https://github.com/dreamkinRU/drmGitGraf/actions/runs/48901760275), job 150394313179, was still `in_progress` at this report evidence snapshot. Do not equate it with Browser. Existing history-success and cancellation readiness blockers remain until separate actual evidence. Development permitted; release not authorized. Main and Studio unchanged.
