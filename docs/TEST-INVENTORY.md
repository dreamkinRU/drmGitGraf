# Test inventory — stages 15–16

Source baseline: `06082bcd327148aa9151f8ef9abc0add27ba1dbb`. Observed GitHub Actions run 48846655136 / job 150200797909: **98/98 tests passed in 3.638s** on that baseline. This is NOT a result for the subsequent package commit.

The new registry records **122 discovered test IDs** (98 retained, 24 newly added). At authoring time the 122 count describes coverage of the proposed suite, not a confirmed green run. CI must independently confirm discovery and execution. Old ambiguous assertions remain `review`: classification is not a skip policy.

| Classification | Registered IDs | Meaning |
|---|---:|---|
| invariant | 38 | Fail-closed safety/provenance, invalid inputs, no test waiver |
| review | 83 | Existing mixed/ambiguous assertions; manual semantic review required |
| experiment | 1 | Observed historical Python A/B evidence; not native-Rust proof |

New checks: six resolver provenance tests; six conservative TypeScript/Tauri IPC tests; five versioned-contract migration tests; four strict metadata parsing tests; three TargetReview integration tests. They are intentionally all `invariant`; they do not represent successful native execution or semantic approval of older mixed tests.

## Contract rules

The registry schema remains 1. `validate_registry` enforces exact `unittest` discovery coverage and source mappings. Kinds: `invariant`, `contract`, `implementation`, `migration`, `experiment`, `review`. Every kind is required by CI. `validate_transition` rejects deleted tests, invariant downgrades, version regressions, contract identity changes, contradictory definitions, and changes of an existing guarantee without a strictly higher version and explicit migration approval reference/reason. A version migration is a documented change to expected behavior, **not** permission to suppress a failing test. Six existing stable contract IDs across seven tests retain their definitions and versions.

## Cargo and language boundaries

`resolved_metadata.parse_resolution` checks graph structure but makes no observation claim. `verify_full_metadata` requires one independently fetched successful GitHub job for the exact source SHA and Git tree SHA, locked full metadata argv, toolchain/runner details, and an independently captured digest of the complete JSON payload. A self-declared attestation is insufficient. Workspaces missing full observed outputs remain blocked.

`cross_language.inspect_ipc` binds source text to its Git blob SHA, records literal TypeScript `invoke` calls and Rust `tauri::generate_handler!` declarations, and reports missing registrations/definitions. It is explicitly **regex-based advisory inventory**; it does not type-check bindings, serialize IPC payloads, validate Tauri policy, or prove runtime or native security. Blockers remain in TargetReview. Unknown files or incomplete evidence cannot narrow the seven mandatory downstream workflows.

For historical depth-10-to-5 request migration, see the earlier inventory and flow tests. No test is skipped, marked expected-failure, or silently removed.
