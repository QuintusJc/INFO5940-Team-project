# U1 Could Slot (Sample Mode) - Code Generation Plan

**Stage**: CONSTRUCTION - Code Generation, Part 1 (Planning) | **Unit**: U1 Could slot - sample mode | **Date**: 2026-12-15
**This plan is the single source of truth for sample-mode Code Generation (Gate 2).**

## Unit Context

- **Story**: US-TRU-04 (Could), Scenarios 1-6. **Requirements**: FR-10.5, NFR-5.11.
- **Design**: `aidlc-docs/construction/u1-sample-mode/`; decisions S-D1 to S-D8; Q1 as answered at Gate 1.
- **Rule during generation (standing rule)**: decisions taken while coding are written into the design files first.

## Steps

- [x] **Step 1 - Recorded data** `data/sample/journey_a.json` from the prototype snapshot `e797206`.
- [x] **Step 2 - `infra/sample_llm_client.py`** and loader functions; tests TP-S-1, TP-S-2.
- [x] **Step 3 - Session flag and `ui/session_reset.py`**; tests.
- [x] **Step 4 - App shell**: setup offer, sample services, banner label.
- [x] **Step 5 - Settings toggle**.
- [x] **Step 6 - Generator**: sample receipt button, caption, no-fit text.
- [x] **Step 7 - Disabled actions**: follow-up panel and Planner.
- [x] **Step 8 - UI tests** `tests/test_u1_sample_mode.py` (Scenarios 1-6, TP-S-3, Anthropic never constructed).
- [x] **Step 9 - Quality gates**: ruff, ruff format (src, tests), mypy strict, pytest with coverage, headless start.
- [x] **Step 10 - Code summary** `aidlc-docs/construction/u1-sample-mode/code/code-summary.md`; `component-methods.md` rows.

## Estimated Scope

10 steps; 3 new source files and 1 data file, about 8 changed files, 2 test files. No live test (no API calls).
