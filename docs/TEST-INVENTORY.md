# Test inventory — stage 15

Baseline 015647dfb71b81cf4b67140fc9f4f9de8632f6ee; GitHub Actions 48837021534, job 150166429643: 89 tests in 4.557s, success. Reviewed all 13 test modules. Classification is advisory, never a skip list. Mixed modules require assertion-level review before migration.

| Module | Count | Classification and intent |
|---|---:|---|
| affected | 5 | Contract: reverse closure and isolation; invariant: unknown/lock/unresolved expand; docs-only heuristic requires review |
| batch | 6 | Contract/implementation: deterministic waves; invariant: conflicts, cycles, unknowns, invalid paths, no publication |
| ci_metrics | 3 | Contract: timing and invalid inputs; implementation: log span estimate |
| experiment | 7 | Experiment: modeled costs, retries, predictions; input validation contract |
| flow | 3 | Contract: routes and depth; invariant: failure precedence and strict input types |
| manifest_graph | 9 | Invariant: hashes, unresolved scope, path escape; contract: edges and closure; experiment: pinned historical snapshot |
| patch_plan | 9 | Invariant: no publication, stale HEAD/blob, scope, overlap, collision, missing evidence; contract: disjoint candidate |
| preflight | 7 | Contract/implementation: suggested workflow scope, fmt order and argv; invariant: unknown scope and missing toolchain; exclusions are not mandatory CI policy |
| real_ab_evidence | 1 | Experiment: immutable historical evidence, not a future performance target |
| safety_regressions | 19 | Mixed invariant: path safety, conservative graph, missing tools, CI failure/HEAD precedence, preview-only; contract/implementation: workspace routing, exact messages/waves |
| stress | 4 | Experiment/property: deterministic order, dependency ordering, disjoint waves, cycle rejection |
| target_pipeline | 5 | Invariant: stale evidence, no write authority, missing/inconsistent metadata; contract: review readiness. Partial metadata permitting narrow CI remains a review item, not an approved safety guarantee |
| upstream_and_metadata | 10 | Invariant: provenance, tampering, unresolved prepared Sandbox, partial != full; contract: edge resolution; experiment: historical root snapshot |

## Authorized migration: depth 10 to 5

Both request functions accept exact integers 1–5; reject -1, 0, 6–11, bool, floats, strings and None. Preview remains non-executing. Only the depth contract test changes; the depth-four safety regression remains valid. No test removed, skipped, or marked expected failure. Historical reports and branch name are unchanged. Future registry must distinguish invariant, contract, implementation, migration, experiment; unknown/mixed assertions require review. Mandatory CI remains external and cannot be waived by classification.

Stage 15 only; paired report after stage 16. No claim of full Cargo resolution or heavy CI comparison.
