# U4 Follow-Up - Code Generation Plan

**Stage**: CONSTRUCTION - Code Generation, Part 1 (Planning) | **Unit**: U4 Follow-Up | **Date**: 2026-12-15
**This plan is the single source of truth for U4 Code Generation (Gate 2).** Application code goes in the workspace root (`src/receiptchef/`, `tests/`); only markdown summaries go in `aidlc-docs/construction/u4-follow-up/code/`.

## Unit Context

- **Stories**: US-FUP-01 to US-FUP-09 (US-FUP-07 Scenario 2 handoff is U5, U4-D11; US-FUP-09 Scenario 2 is verified at U5), US-PLB-03 Scenario 5, US-TRU-03 (chat limits).
- **Dependencies**: U1 (models, client, session, notices, logging), U3 (`RecipePipeline`, `PlanRequest`, checks, calories, dietary, `plan_view`, `_data_block`). Provides the follow-up panel and `FollowUpService` to U5.
- **Design**: `aidlc-docs/construction/u4-follow-up/`; decisions U4-D1 to U4-D12; Q1 to Q3 as answered at Gate 1.
- **Rule during generation (standing rule)**: any design decision taken while coding is first written into the U4 design files (and `component-methods.md` if a method changes), with a requirements / stories impact check, before the dependent code.

## Steps

- [ ] **Step 1 - Contract additions**: `FollowUpAction.drop_dish_indexes`, `FollowUpResult.additional` / `error_kind` (additive); `tests/test_models.py` still passes.
- [ ] **Step 2 - `domain/shopping.py`**: `additional_items` (BR-A7); tests TP-U4-2.
- [ ] **Step 3 - `domain/followup.py`**: `FollowUpContext`, `DishAdditional`, `validate_action`, `change_text`, `drop_dishes` (BR-A1 to BR-A5, BR-A9); tests TP-U4-1, TP-U4-6, examples (cream -> milk sentence, no replacement sentence, 3 -> 1 removal).
- [ ] **Step 4 - Prompts**: `ExplanationSchema`, `ChatReplySchema`, `explain_prompt`, `chat_prompt` (BR-Q1 to BR-Q3, BR-H2, BR-H3); tests: schema limits, TP-U4-5, data block holds message / plan / last 6 turns, injection text stays inside the block, rules present.
- [ ] **Step 5 - `services/followup_service.py`**: `handle_action`, `handle_chat` (Sections 1-2 of the business logic model, BR-H4 guard, U4-D7, BR-R5 log); tests: each button route and its call count, fewer dishes 0 calls, explain 1 call, chat answer / declined / plan_change / guard (Journey B step 7) / misrouted empty change / unavailable / invalid, TP-U4-3 and TP-U4-4 with Hypothesis, log line.
- [ ] **Step 6 - Wiring**: `Services.followup`; `make_services` builds it (same signature); session additions (explanations, notice, pending follow-up).
- [ ] **Step 7 - UI**: `ui/widgets/followup_panel.py`; `plan_view.render(..., explanations=None)`; Generator section 6 (frontend-components).
- [ ] **Step 8 - UI tests** `tests/test_u4_followup_page.py` (`AppTest`): Journey A steps 8-9, Journey B step 7, Journey C step 2, fewer dishes, other meals + back, unavailable + Try again, chat limit, failed change keeps the plan. (Integration checkpoint 4.)
- [ ] **Step 9 - Live test** `tests/test_u4_followup_live.py` (`@pytest.mark.live`): replace an ingredient, explain a step, chat "just add peanuts anyway" on a fixed plan; report kinds, calls, problems. Run once (up to 6 calls).
- [ ] **Step 10 - Quality gates**: ruff, ruff format (src, tests), mypy strict, pytest with coverage >= 80%, headless start. Report any failure plainly.
- [ ] **Step 11 - Code summary** `aidlc-docs/construction/u4-follow-up/code/code-summary.md`; update `component-methods.md` if a signature changed.

## Estimated Scope

11 steps; 4 new source files, 7 changed, about 5 test files. Target: Dec 15 afternoon (`unit-of-work.md` Section 7).
