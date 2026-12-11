# drmGitGraf

Independent experimental home for **drmSmartBtn** and its adaptive execution graph.

Source review: [drmLLMstudio PR #155](https://github.com/dreamkinRU/drmLLMstudio/pull/155) is a draft with preliminary Python lease/CAS coordination code, **not an implemented button UI**. Its pending atomic persistence and publisher fencing are unresolved. Do not copy its publisher or treat lease ownership as permission to publish.

This repository contains a versioned **button contract, graph specification, pure Python reference implementation, and offline tests**. It is not a deployed ChatGPT component, GitHub Projects board, or autonomous execution service. The host must use its authenticated connectors, verify results and render UI.

- [Smart button contract](docs/SMART-BUTTON.md)
- [Adaptive graph](docs/GRAPH.md)
- [Reference model](drmgitgraf/flow.py)
- [Tests](tests/test_flow.py)

Run: `python -m unittest discover -s tests -v`

Changes here do not modify `drmLLMstudio` main, PR #154, or PR #155.
