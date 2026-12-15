# U4 Follow-Up - NFR Requirements

**Stage**: CONSTRUCTION - NFR Requirements (minimal) | **Unit**: U4 Follow-Up | **Date**: 2026-12-15
U1 (NR-1 to NR-14), U2 (NR-U2-*) and U3 (NR-U3-*) requirements still apply.

| ID | Requirement for U4 | Source | How it is checked |
|---|---|---|---|
| NR-U4-1 | Call budget per follow-up: explain 1; chat 1 + at most 3 pipeline calls; plan-change buttons at most 3; "What else to buy" and fewer dishes 0 | FR-5.6, NFR-3.2, D-5 | TP-U4-3, TP-U4-4 with `FakeLLMClient.calls` |
| NR-U4-2 | Model output validated against `ExplanationSchema` / `ChatReplySchema`; nothing executed | FR-5.8, NFR-2.5 | Schema and service tests |
| NR-U4-3 | Chat and typed text are data in the `<data>` block; they cannot change rules or saved preferences | FR-8.7, NFR-2.4 | Prompt tests with "Ignore all previous instructions"; US-FUP-08 Scenario 3 |
| NR-U4-4 | Dietary safety: a follow-up never shows a plan with a dietary conflict; chat changes that break the saved preferences are declined (Q1) | FR-1.8, US-PLB-03 Scenario 5 | TP-U4-3; Journey B step 7 test |
| NR-U4-5 | Chat messages 500 characters at most; conversation in session only | FR-8.3, FR-8.8 | UI test; no file writes (session store only) |
| NR-U4-6 | Logging: stage, step, timing, revisions, error kind only | NFR-2.6 | Log capture test |
| NR-U4-7 | Visible progress during model calls; friendly error with Try again | NFR-3.1, FR-10.1, FR-10.3 | AppTest |
| NR-U4-8 | Pure functions tested directly; blocking PBT for TP-U4-1 to TP-U4-6; coverage >= 80%; ruff and mypy strict | NFR-5.1, NFR-5.2, NFR-6 | Quality gate |
| NR-U4-9 | One manual live run (Journey A step 8 replace, step 9 explain, Journey B step 7 chat); report only | NFR-5.3, Section 5 checkpoint | `tests/test_u4_followup_live.py` (`@pytest.mark.live`) |

## Not Applicable to U4

Scalability, availability, persistence (U4 writes no file).
