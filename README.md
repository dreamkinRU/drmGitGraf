# drmGitGraf

Independent experimental home for **drmSmartBtn** and the **Target State Execution** model for conservative rollup planning and cheap preflight.

The project contains offline planning/diagnostics and tests. **It is not a deployed ChatGPT component, autonomous GitHub publisher, CI replacement or GitHub Projects board.** Actions and writes require an authorized host to verify GitHub results and enforce permissions.

- [Always-visible step 0, detailed +1–+4 previews and separate confirmation](docs/SMART-BUTTON.md)
- [Execution graph / conditional results](docs/GRAPH.md)
- [Target State Execution +3, stage design and safe limits](docs/TARGET-STATE.md)
- [Real seven-workflow CI baseline and stage 1–2 report](reports/cycles-001-002.md)
- Model: `drmgitgraf/dependency_graph.py`, `affected.py`, `batch.py`, `preflight.py`, `ci_metrics.py`
- Regression tests: `python3 -m unittest discover -s tests -v`

Source review: [drmLLMstudio PR #155](https://github.com/dreamkinRU/drmLLMstudio/pull/155) is a draft with preliminary Python lease/CAS coordination code, **not the smart-button UI**. Pending publisher fencing is unresolved; never equate a lease with publication authority. No PR #155 code was copied here.

All changes in this repository are independent. `drmLLMstudio` main, PR #154 and PR #155 must remain unchanged.
