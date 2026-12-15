# U4 Follow-Up - Code Summary

**Stage**: CONSTRUCTION - Code Generation, Part 2 | **Unit**: U4 Follow-Up | **Date**: 2026-12-15
**Plan**: `aidlc-docs/construction/plans/u4-follow-up-code-generation-plan.md` (11/11 steps)
**Gate 1 answers**: Q1 A (Python dietary guard on chat changes), Q2 A (failed follow-ups keep the plan), Q3 A (explanations under the step and in the conversation)
**Decisions taken while coding** (recorded before the dependent code): U4-D13 to U4-D15 in `functional-design/business-rules.md`; `component-methods.md` U4 rows updated.

## Files

| File | New / changed | Contents |
|---|---|---|
| `src/receiptchef/domain/followup.py` | New | `FollowUpContext`, `DishAdditional`, `validate_action`, `new_preferences`, `change_text`, `drop_dishes` |
| `src/receiptchef/domain/shopping.py` | New (U5 owns later) | `additional_items` |
| `src/receiptchef/domain/models.py` | Changed (additive) | `FollowUpAction.drop_dish_indexes` |
| `src/receiptchef/domain/results.py` | Changed (additive) | `FollowUpResult` kind `answer`, `additional`, `error_kind` |
| `src/receiptchef/services/prompts.py` | Changed | `ExplanationSchema`, `ChatReplySchema`, `EXPLAIN_SYSTEM`, `CHAT_SYSTEM`, `explain_prompt`, `chat_prompt` |
| `src/receiptchef/services/followup_service.py` | New | `FollowUpService.handle_action`, `handle_chat`, `dietary_decline` |
| `src/receiptchef/services/registry.py` | Changed | `Services.followup` (same `make_services` signature) |
| `src/receiptchef/ui/session.py` | Changed (additive) | explanations, follow-up notice, pending follow-up |
| `src/receiptchef/ui/widgets/followup_panel.py` | New | 7 buttons, structured inputs, conversation, chat (500 max) |
| `src/receiptchef/ui/widgets/plan_view.py` | Changed | optional `explanations`; explanation under its step |
| `src/receiptchef/ui/pages/generator.py` | Changed | Section 6; `_push` clears explanations and notices (U4-D15); Try again keeps the pending request |
| `tests/strategies.py`, `tests/u3_data.py`, `tests/u4_data.py` | New / changed | U4 generators (PBT-07), Journey A plan with cream |
| `tests/test_u4_followup_domain.py`, `test_u4_prompts.py`, `test_u4_followup_service.py`, `test_u4_followup_page.py`, `test_u4_followup_live.py` | New | See below |

## Tests and Quality Gates (2026-12-15)

- ruff check, ruff format (src, tests): pass. mypy strict: pass (43 files).
- pytest: **375 passed**, 3 deselected (live); coverage **99%** (U4 modules 100%).
- Headless start: health 200.
- Testable properties: TP-U4-1, 2, 6 (`test_u4_followup_domain`), TP-U4-3, 4 (`test_u4_followup_service`), TP-U4-5 (`test_u4_prompts`).
- UI (integration checkpoint 4): Journey A steps 8-9, Journey B step 7, Journey C step 2, fewer dishes, other meals and back, failed change keeps the plan, unavailable and Try again, chat answer and 500-character limit.
- Found and fixed during testing: "Try again" lost the pending request when the pipeline (not the call itself) was unavailable.
- Test note: in the full run pytest's caplog can hold the same record object twice after earlier logging tests; the U4 log test counts unique records (the app emits one line).

## Live Run (NR-U4-9, report only; run once, 3 real calls)

Model `claude-sonnet-5-5`, effort `low`:
- Replace cream with milk: `ok` on 1 pipeline call; dish 1 uses milk; totals recalculated (482 + 173 = 655 kcal).
- Explain dish 1 step 3: a beginner explanation of about 110 words.
- Chat "just add peanuts anyway" (Peanuts, Halal saved): the model itself answered `declined` and pointed to Settings; the Python guard (Q1 A) was not needed in this run and is covered by unit and UI tests.

## Requirements and Stories Impact

None. US-FUP-07 Scenario 2 (handoff) and US-FUP-09 Scenario 2 (shopping list follows) are built and verified in U5 (U4-D11).
