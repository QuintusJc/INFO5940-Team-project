# U5 Planner - Code Summary

**Stage**: CONSTRUCTION - Code Generation, Part 2 | **Unit**: U5 Planner | **Date**: 2026-12-15
**Plan**: `aidlc-docs/construction/plans/u5-planner-code-generation-plan.md` (11/11 steps)
**Gate 1 answers**: Q1 A (sum same units, no conversion), Q2 A (icons on shopping-list lines), Q3 A (confirmed list plus marked items for Planner follow-ups)
**Decisions taken while coding** (recorded before the dependent code): U5-D11 (Planner keeps a copy of the confirmed list, also for requests from scratch, per FR-9.7), U5-D12 (page objects per browser session), U5-D13 (a single amount keeps its text; notes ignored for summing; found in the live run). `component-methods.md` U5 rows added.

## Files

| File | New / changed | Contents |
|---|---|---|
| `src/receiptchef/domain/shopping.py` | Changed (U5 owns) | `parse_quantity`, `combine_quantities`, `shopping_key`, `build_shopping_list` |
| `src/receiptchef/services/planner_service.py` | New | `PlannerState`, `PlannerService.propose`, `from_generator`, `shopping_list`, `followup_confirmed` |
| `src/receiptchef/services/registry.py` | Changed | `Services.planner` |
| `src/receiptchef/ui/plan_slot.py` | New | `PlanSlot` (Generator keys unchanged; Planner keys `planner_*`) |
| `src/receiptchef/ui/session.py` | Changed (additive) | `raw` / `set_raw`; Planner-only state |
| `src/receiptchef/ui/navigation.py` | New | `register`, `go_to` |
| `src/receiptchef/ui/widgets/followup_section.py` | New (moved from `generator.py`) | Section 6 logic for both pages |
| `src/receiptchef/ui/widgets/followup_panel.py` | Changed | `key_prefix` (default `fup`, keys unchanged) |
| `src/receiptchef/ui/widgets/preference_form.py` | Changed | `key_prefix`, `submit_label`, `disabled` (U3 defaults unchanged) |
| `src/receiptchef/ui/widgets/shopping_list_view.py` | New | "To buy" / "Already have" columns, "I have it" / "Undo", icons, approximate units |
| `src/receiptchef/ui/pages/planner.py` | Replaced | Planner page sections 1-4 |
| `src/receiptchef/ui/pages/generator.py` | Changed | "Make a shopping list" (plan and additional list); section 6 via `followup_section` |
| `src/receiptchef/app.py` | Changed | Registers the pages for navigation |
| `tests/strategies.py`, `tests/u5_data.py` | Changed / new | U5 generators (PBT-07), Journey D plans |
| `tests/test_u5_shopping.py`, `test_u5_planner_service.py`, `test_u5_planner_page.py`, `test_u5_planner_live.py` | New | See below |

## Tests and Quality Gates (2026-12-15)

- ruff check, ruff format (src, tests): pass. mypy strict: pass (48 files).
- pytest: **405 passed**, 4 deselected (live); coverage **99%** (`planner_service.py` 100%, `shopping.py` 99%).
- All U2 to U4 Generator UI tests pass unchanged after section 6 moved to the shared widget.
- Headless start: health 200. Full app (`AppTest.from_file`, scratch preferences file): "Make a shopping list" opens the Planner page with the shopping list.
- Testable properties: TP-U5-1 to 4, 6 (`test_u5_shopping`), TP-U5-5 (`test_u5_planner_service`).
- UI (integration checkpoint 5): Journey D (suggest disabled until a description, vegetarian check revises a chicken dish, fewer dishes with no call, accept, combined list "garlic: 3 cloves - about 1 head (approximate)", mark rice and onion, undo), Journey C steps 3-4 (handoff with no call, confirmed items auto-marked, to buy = additional + unconfirmed pantry, undo an auto mark), US-FUP-09 Scenario 2 (cream replaced by milk; the list follows), unavailable + Try again, icons on each line, handoff from the additional list.
- Found and fixed: a zero denominator ("2/0 cup") crashed `parse_quantity` (found by a test); quantities with notes were shown mangled (found in the live run, U5-D13).

## Live Run (NR-U5-8, report only)

Model `claude-sonnet-5-5`, effort `low`, Journey D step 1 (vegetarian, 3 dishes, 45 minutes, Mexican). Run twice (before and after the U5-D13 fix; 2 calls each):
- `ok` on call 2 (the pipeline revised the first answer); no dietary problems; 3 dishes, 40 minutes; sources `additional` and `assumed_pantry` only (U5-D10 works as designed).
- 15-line shopping list; after the fix, lines such as "canned black beans: 1 can (15 oz), drained - about 1 can (approximate)" and "salt: 1.25 tsp" (summed across dishes).
- Different units stay side by side as designed (Q1 A), for example "onion: 0.5 medium + 2 tbsp, chopped".

## Requirements and Stories Impact

None. US-PLN-01 to 04, US-FUP-07 Scenario 2 and US-FUP-09 Scenario 2 are built as written.
