# U5 Planner - Code Generation Plan

**Stage**: CONSTRUCTION - Code Generation, Part 1 (Planning) | **Unit**: U5 Planner | **Date**: 2026-12-15
**This plan is the single source of truth for U5 Code Generation (Gate 2).** Application code goes in the workspace root; only markdown summaries go in `aidlc-docs/construction/u5-planner/code/`.

## Unit Context

- **Stories**: US-PLN-01 to US-PLN-04; US-FUP-07 Scenario 2, US-FUP-09 Scenario 2, US-PLB-02 Scenario 2 (handoff and list follows); US-PLN-02 Scenario 4 (Could, if Q2 A).
- **Dependencies**: U1 to U4. Last Must unit; the U1 Could slot (sample mode) follows only if time allows.
- **Design**: `aidlc-docs/construction/u5-planner/`; decisions U5-D1 to U5-D10; Q1 to Q3 as answered at Gate 1.
- **Rule during generation (standing rule)**: design decisions taken while coding are written into the U5 design files (and `component-methods.md`) with an impact check before the dependent code.

## Steps

- [x] **Step 1 - `domain/shopping.py`**: `parse_quantity`, `combine_quantities`, `shopping_key`, `build_shopping_list` (BR-L1 to BR-L6); tests TP-U5-1 to TP-U5-4, TP-U5-6, examples ("2 cloves" + "3 cloves" = "5 cloves", "1/2 cup" + "1 cup" = "1.5 cups", "2 tbsp + 1/4 cup", auto-mark, undo, manual mark).
- [x] **Step 2 - `services/planner_service.py`**: `PlannerState`, `propose`, `from_generator`, `shopping_list`; `Services.planner`; tests (request fields, no call on handoff, TP-U5-5).
- [x] **Step 3 - Session and slot**: Planner-only methods in `SessionStore`; `ui/plan_slot.py`; tests with a plain dict.
- [x] **Step 4 - Shared follow-up section**: move U4 section 6 into `ui/widgets/followup_section.py` (slot-based), `followup_panel` `key_prefix`; Generator uses it; all U4 UI tests still pass unchanged.
- [x] **Step 5 - `preference_form` options and `ui/navigation.py`**; `app.py` registers the pages.
- [x] **Step 6 - `ui/widgets/shopping_list_view.py`** (BR-L7, icons if Q2 A).
- [x] **Step 7 - Planner page** (frontend-components Section 1) and **Generator handoff buttons** (BR-O1 to BR-O3).
- [x] **Step 8 - UI tests** `tests/test_u5_planner_page.py` (`AppTest`): Journey D, Journey C steps 3-4, list follows a follow-up, unavailable + Try again, icons. (Integration checkpoint 5.)
- [x] **Step 9 - Live test** `tests/test_u5_planner_live.py`: Journey D step 1 (vegetarian, 3 dishes, 45 minutes, Mexican) and its shopping list; report only. Run once (up to 3 calls).
- [x] **Step 10 - Quality gates**: ruff, ruff format (src, tests), mypy strict, pytest with coverage >= 80%, headless start.
- [x] **Step 11 - Code summary** `aidlc-docs/construction/u5-planner/code/code-summary.md`; `component-methods.md` U5 rows.

## Estimated Scope

11 steps; 5 new source files, 8 changed, about 5 test files. Target: Dec 15 evening (`unit-of-work.md` Section 7).
