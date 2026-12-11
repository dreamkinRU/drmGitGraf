# drmSmartBtn v0.2 — detailed step zero and forecast buttons

## Always-visible step 0

The complete executable task text must remain visible. Show repository, target/base branch, last *observed* HEAD, inspected files, trust restrictions, explicit write permissions, command/test plan, evidence, and final acceptance criteria. Do not truncate the detailed plan into a one-line heading; show verified outcome and unresolved blockers alongside it.

## Buttons +1, +2, +3, +4, +5

A button **selects a detailed forecast depth; clicking it must not start tool execution or GitHub publication**. Selecting +N displays the predicted target state N dependent steps ahead, not N unconditional commits or five guaranteed CI runs. Forecast text must contain concrete paths, prerequisite reads, expected operations, alternative results (success, CI failure, pending, changed HEAD, unavailable tool), preparation that can be safely done independently, mandatory checks and criteria for accepting a result. Unknowns remain unknown.

A separate explicit "Confirm execution" control asks the host to attempt the target state. The host refreshes HEAD/CI before acting, batches compatible changes, reroutes on evidence, and reports what actually happened. Never treat a preview or speculatively prepared patch as a completed cycle.

The transfer icon copies step zero, observed evidence, all five detailed forecasts, constraints and the current repository target, then offers a new chat. Opening a URL cannot guarantee a new tab or automatically submit clipboard contents.

## Reporting and limits

After two **actually completed** stages, produce a detailed `reports/cycles-XXX-YYY.md` report: initial observations, expectations, real mistakes, corrections, unresolved uncertainties, source links, exact SHA, checks run, checks omitted, and causal explanation. Clearly distinguish forecasts from facts. When not enough stages were completed, report partial progress rather than fabricate an artifact.

No button itself has direct GitHub write permissions; an authenticated host must enforce `expected_sha`, `force=false`, branch/PR rules, required tests, and explicit authorization. Never change drmLLMstudio main, PR #154 or PR #155 while working in drmGitGraf. Safety constraints CHAT-06, SEC-01 and TRUST-01 remain mandatory in their relevant workflows.

For implementation, see [Target State Execution +3](TARGET-STATE.md) and [Graph](GRAPH.md).
