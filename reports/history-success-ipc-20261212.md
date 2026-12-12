# Scoped History-success IPC: observed WebView acceptance

## Identity and publication

- Repository: `dreamkinRU/drmGitGraf`, branch `test/target-state-plus4-20261211`; pinned Studio `dreamkinRU/drmLLMstudio` commit `9f31b7dfeb7f3226071e128a2d66d6c07613eaef`, tree `cb7b2e1839fe4da70583a75af17514a66ef3f738`.
- History-success code HEAD **`839663f52e248fdbc92a5b303dbcb47243521c29`**, tree **`c207967bfa498cbddf67c069296eb8ba4162164f`**.
- Contract-registry-only follow-up HEAD **`e96d251a20502077220554168ef4e951d2d13738`**, tree **`19fb9d76add701107fb11ed99bbde1496b85d073`**. The report uses the code HEAD of the actual Runtime run; no attempt is made to convert it into evidence for the later registry-only HEAD.

## Observed failure and confirmed correction

- First history workflow `48902745447` (job `150397682703`) on `b0529285`: `failure`, although fixture creation succeeded. The WebView returned `DRM_IPC_PROBE_FAIL`, not a positive history marker.
- Source cause: Python `Path.read_text` normalizes CRLF in the checked-out Windows `schema.sql` whereas pinned Rust's `include_str!` compares the exact `schema_migrations.definition`. The corrective change reads `schema_file.read_bytes().decode("utf-8")`, preserving CRLF. This cause is supported by the successful rerun and exact-newline regression; no claim of proving all other hypothetical causes.
- Diagnostics now use stage-specific failure titles in the isolated probe. Negative provenance checks prevent an invalid claim from borrowing another run's success.
- Initial Model CI `48906080919` on code HEAD failed because newly registered fixture tests listed `harness/` sources, prohibited by the unchanged strict contract registry. The registry-only correction passed the next full Model CI.

## Actual successful WebView

- [GitHub Actions runtime run 48906081033](https://github.com/dreamkinRU/drmGitGraf/actions/runs/48906081033), workflow ID `450484961`, path `.github/workflows/ipc-runtime.yml`, run_attempt 1; host-observed `completed/success` on **`839663f52e248fdbc92a5b303dbcb47243521c29`**.
- Job `150409243004`, name `runtime`, `completed/success`, started `2026-12-12T00:29:12Z`, completed `2026-12-12T00:35:29Z`: **377 s job wall time**.
- Release compilation: `Finished \`release\` profile [optimized] target(s) in 5m 13s`. Seed marker at 00:35:15.606Z, WebView marker at 00:35:22.760Z (~7.15 s apart, includes app startup).
- The instrumented frontend uses the **actual pinned Studio Rust** `read_history` IPC command, and validates a seeded completed generation (`persistedSeq=1`) plus empty next-page query. This test is intentionally scoped to the isolated Windows runner; no command is added to Studio's committed source.

```text
IPC_HISTORY_FIXTURE_SEEDED session=probe-history-ready generation=probe-generation-1 schema=v2
IPC_WEBVIEW_HISTORY_PASS status hardware history-errors history-success pagination; cancellation unverified
```

Actual GitHub run/job metadata, GitGraf code commit/tree, Studio commit/tree, both executed markers and distinction between actual output and script echo were checked independently: **6/6 PASS**. This acceptance is not a forecast and is not a claim that the release is authorized.

## Regression and mandatory gates

On registry-only `e96d251a20502077220554168ef4e951d2d13738`, four automatic GitGraf workflows all passed:
- Model `48906334444`, job `150410077773`: **157/157 tests PASS**.
- Repeated benchmark `48906334457`, job `150410077718`: 5 × 157, median **5.100656716 s** (observed).
- IPC structural `48906334570`, job `150410078188`: success.
- Cargo `48906334589`, verifier job `150410226542`: success, 4/4 source workspaces.

All mandatory model gates remained enabled. CI reuse realized time saving: **0 s**. Successful-run duration is not attributed to reuse or cache.

## Readiness outcome

**Scoped history-success IPC is verified. Full Technical Readiness is still blocked.** Pinned Studio lacks a tested cancellation command; pending end-to-end generation/cancel evidence cannot be inferred from history success. Browser fixture 48901760421 uses mocked Tauri and remains separate. GitGraf's seven platform gates and Studio's separate nine-gate engineering profile must retain their own required evidence.

No writes to `main` or to the Studio GitHub repository, no merge, no force push. The runner makes ephemeral changes to its *isolated checkout* solely for instrumentation. Development authorized; release **not** authorized.
