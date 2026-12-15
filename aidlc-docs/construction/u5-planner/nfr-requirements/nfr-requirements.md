# U5 Planner - NFR Requirements

**Stage**: CONSTRUCTION - NFR Requirements (minimal) | **Unit**: U5 Planner | **Date**: 2026-12-15
U1 to U4 requirements (NR-*, NR-U2-*, NR-U3-*, NR-U4-*) still apply.

| ID | Requirement for U5 | Source | How it is checked |
|---|---|---|---|
| NR-U5-1 | A Planner request uses the U3 pipeline (at most 3 calls); the handoff and every shopping-list action make no model call | FR-9.3, FR-9.10, NFR-3.2 | `FakeLLMClient.calls` in service and UI tests |
| NR-U5-2 | The shopping list is always derived from the current recipes (never stored) | FR-9.9 | TP-U5-2; UI test after a follow-up |
| NR-U5-3 | Dietary safety unchanged: Planner plans pass the same checks; the description is data in the `<data>` block | FR-1.8, NFR-2.4 | U3 pipeline tests; prompt test with a Planner description |
| NR-U5-4 | Store units labeled approximate | A-6, FR-9.6 | UI test |
| NR-U5-5 | Description at most 500 characters; nothing written to disk | FR-9.1, NFR-2.2 | UI test; session only |
| NR-U5-6 | Logging unchanged (pipeline log line; no description or names) | NFR-2.6 | U3 / U4 log tests still pass |
| NR-U5-7 | Pure functions tested directly; blocking PBT for TP-U5-1 to TP-U5-6; coverage >= 80%; ruff and mypy strict; U1-U4 tests still pass after the follow-up section move | NFR-5, NFR-6 | Quality gate |
| NR-U5-8 | One manual live run of a Planner request (Journey D step 1, vegetarian) and its shopping list; report only | NFR-5.3 | `tests/test_u5_planner_live.py` (`@pytest.mark.live`) |

## Not Applicable to U5

Scalability, availability, persistence.
