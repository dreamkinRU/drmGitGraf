# drmGitGraf — isolated +4 test branch

Independent experimental home for `drmSmartBtn` and Target State Execution. The model **does not execute GitHub writes, CI, or shell commands**. GitHub publication and approval are host responsibilities.

Current experimental scope: P0/P1 safety repairs, four forecast depths, parent/child path conflicts, separate Rust workspaces, nested-package fallback, cancelled CI diagnosis, stress tests at 10/100/1000 changes, and hypothetical CI cost comparison.

- [Always-visible step 0 and +1–+4 button contract](docs/SMART-BUTTON.md)
- [Conditional graph and safe target-state planning](docs/GRAPH.md)
- [Detailed next-step forecast](docs/NEXT-FORECASTS.md)
- [Base +3 target-state design](docs/TARGET-STATE.md)
- [P0/P1 repair evidence](reports/cycles-003-004.md)
- [Stress, measured local planning, synthetic CI comparison](reports/cycles-005-006.md)

Commands:

```sh
python -m unittest discover -s tests -v
python -m benchmarks.run_experiment
```

The GitHub workflow runs only Python offline model regressions. The CI-comparison estimates do not establish an observed build acceleration. No `drmLLMstudio` branch or PR should be changed by this experiment.
