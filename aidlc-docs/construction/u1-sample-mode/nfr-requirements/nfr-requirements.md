# U1 Could Slot (Sample Mode) - NFR Requirements

**Stage**: CONSTRUCTION - NFR Requirements (minimal) | **Date**: 2026-12-15

| ID | Requirement | Source | How it is checked |
|---|---|---|---|
| NR-S-1 | Sample mode never constructs or calls the Anthropic client | NFR-3.2, NFR-5.11 | Full-app AppTest with `anthropic.Anthropic` patched to fail |
| NR-S-2 | Every recording validates into its schema | NFR-5.11 | TP-S-1 |
| NR-S-3 | Dietary checks apply to the recorded plan | FR-1.8, A-10 | TP-S-3; Scenario 4 UI test |
| NR-S-4 | Nothing new is written to disk; the flag is session-only | NFR-2.2 | Session-only design; test |
| NR-S-5 | Quality gates unchanged (ruff, mypy strict, coverage >= 80%, layer rules: infra imports no service code) | NFR-5, NFR-6 | Quality gate, `test_architecture.py` |

No live test (sample mode makes no API calls).
