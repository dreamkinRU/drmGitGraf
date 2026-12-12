# Observed history-marker provenance hardening and readiness blockers — 2026-12-12

## Identity and scope

- GitGraf branch `test/target-state-plus4-20261211`; validated code HEAD **`ff17b517ab1f7730dacc2b226d0eef750e8d42ec`**, tree **`84dc75b3165518537fd263f1df20df3e2a1075f7`**.
- Pinned Studio remains read-only at `9f31b7dfeb7f3226071e128a2d66d6c07613eaef`, tree `cb7b2e1839fe4da70583a75af17514a66ef3f738`.
- Main is unchanged; no merge/force/release authorization.

## Confirmed defect and correction

`drmgitgraf.provenance.runtime_status` previously detected `IPC_WEBVIEW_HISTORY_PASS ...` using `line.endswith(...)`, so a prefixed line such as `echo IPC_WEBVIEW_HISTORY_PASS ...` could set `history_success_verified=True` after independently valid run/job/source checks. This was weaker than the strict exact-line validation in `readiness_evidence.verify_check`.

The correction normalizes GitHub timestamp prefixes and requires **exact log-line equality**, not a suffix. A negative regression `test_history_marker_with_spurious_prefix_does_not_count` ensures an echoed or prefixed history success cannot be accepted. Rejection is classified as `invalid observed evidence` and `IPC runtime evidence incomplete`, not a history-success PASS.

## Actual CI progression

The first version, HEAD `74b6b4e03d901ad7d1b98031d791ec22eba7a144`, failed Model run `48911767693` and Benchmark run `48911767730`: a Python regex was double-escaped and the negative test incorrectly assumed the already-invalid log would be accepted. Structural `48911767674` and Cargo `48911767763` succeeded; both failures remain part of the audit record.

At HEAD `de737c4decdb2863e14bd25ee8d9ed196b512c3d`, Model `48911996705` and Benchmark `48911996743` again failed because the negative test asserted the wrong blocker after strict rejection; the code correctly raised `ValueError("WebView runtime evidence absent")`.

The final small test-only fix was published with expected_sha/force=false at `ff17b517ab1f7730dacc2b226d0eef750e8d42ec`, with all four real CI green:

| Workflow | Run | Job | Observed result |
| --- | ---: | ---: | --- |
| Python model | `48912142914` | `150429951102` | success, **169/169** tests |
| Repeated benchmark | `48912142945` | `150429951028` | success, **5 × 169** |
| Structural IPC | `48912142899` | `150429950939` | success |
| Cargo matrix | `48912142890` | verifier `150430144635` | success; **4/4 workspace jobs** |

Benchmark process durations: `3.5842653090000027, 3.3137226380000016, 3.3558523730000047, 3.273490209000002, 3.3213550059999974` seconds, median **3.3213550059999974 s**. They are Python process times, not total CI times or established CI reuse savings. No required gate was skipped, and realized reuse savings are **0 s**.

## Previous independent same-revision WebView and Browser

Original same-revision code HEAD `11cfbc3c20f535f8723a6307a35e600aa7de0766`, tree `a884138496da5c37213506fe3f07195380567a28`: Browser run `48910101971`, job `150422964234`, 2/2 Chromium fixtures and artifact ID `16587749965`; native Windows WebView run `48910101998`, job `150422964235`, `IPC_WEBVIEW_HISTORY_PASS`, job elapsed 358 seconds. These actual successes are historically valid, but **not new executions on the final Python-only HEAD**.

Scoped seven-gate target profile remains independently evidenced on the **pinned Studio SHA** and the earlier code-bound Browser run. It is not end-to-end generation or cancellation. Avoid treating the older WebView marker as new collector execution.

## Technical Readiness outcome

**technically_ready=false; release_authorized=false.** The pinned Studio lacks cancellation DTO, policy action, Core handler, Tauri IPC and capability. Its internal `WorkerSupervisor::request_stop` is not end-to-end user cancellation. Complete independent target fixture/typed IPC and final evidence bundle are not replaced by model tests or old runtime results.

Studio remains read-only; main unchanged; branch writes only with `expected_sha`, `force=false`. Development permitted; release prohibited.
