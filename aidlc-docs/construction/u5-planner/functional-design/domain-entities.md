# U5 Planner - Domain Entities

**Stage**: CONSTRUCTION - Functional Design (minimal, R3-Q1 A) | **Unit**: U5 Planner | **Date**: 2026-12-15
**Builds on**: U1 contracts (`ShoppingList`, `ShoppingListItem`, `RecipePreferences`), U2 `normalize_name`, U3 (`PlanRequest`, `RecipePipeline`, `PipelineResult`, `plan_view`, `preference_form`, icons), U4 (`FollowUpService`, `followup_panel`, `additional_items`)
**Decisions**: U5-D1 to U5-D12 in `business-rules.md` Section 7

## 1. Shared Contracts U5 Uses (unchanged)

| Entity | How U5 uses it |
|---|---|
| `ShoppingList(to_buy, already_have)` | Built from the current plan every time it is shown (FR-9.9); never stored |
| `ShoppingListItem` | `name` (first spelling in the plan), `combined_quantity`, `store_unit_hint` (model estimate, shown as approximate, A-6), `already_have`, `auto_marked` (came from the confirmed list) |
| `PipelineResult`, `PlanRequest` | Planner requests use `source="planner"`, `confirmed=None`, `description` (FR-9.1) |

## 2. Handoff and Planner State (`services/planner_service.py`)

```python
class PlannerState(FrozenModel):         # what the Generator hands to the Planner (US-PLN-04)
    result: PipelineResult               # the current Generator result (plan or Plan B), unchanged
    preferences: RecipePreferences
    confirmed: ConfirmedIngredientList | None
```

## 3. Plan Slots (`ui/plan_slot.py`, U5-D1)

The Generator and the Planner each keep their own plan history, explanations, follow-up notice, pending follow-up, conversation and recipe preferences. `PlanSlot(store, "generator" | "planner")` gives both pages the same methods (`current_result`, `previous_result`, `push_result`, `recipe_preferences`, `explanations`, `followup_notice`, `pending_followup`, `conversation`, ...). The Generator slot uses the existing U1-U4 session keys unchanged; the Planner slot uses keys with a `planner_` prefix. Planner-only state in `SessionStore` (additive): `planner_description`, `planner_confirmed` (copy of the Generator confirmed list, taken at the handoff or at a request from scratch, U5-D11), `planner_accepted` ("Use these dishes" clicked), `planner_marks` (names marked "already have"), `planner_unmarked` (auto marks the user undid).

## 4. Shopping List Functions (`domain/shopping.py`, C-20; U5 owns the file)

| Function | Rule |
|---|---|
| `parse_quantity(text) -> tuple[Fraction, str] \| None` | Leading number (`2`, `0.5`, `1/2`, `1 1/2`) and the rest as unit, unit words normalized (`cloves` -> `clove`, `tablespoons` -> `tbsp`, ...); `None` if no leading number |
| `combine_quantities(quantities) -> str` | **[Q1]** Same unit -> summed ("5 cloves"); different units or no number -> joined in first-seen order with " + " |
| `shopping_key(name) -> str` | `normalize_name` (U2), used to combine lines and to keep marks |
| `build_shopping_list(plan, confirmed, marks, unmarked) -> ShoppingList` | One line per key in plan order, from every ingredient of every dish (any source); auto-marked when a confirmed name `names_match`es and the key is not in `unmarked`; marked when the key is in `marks` |

## 5. Session Keys Added by U5

`planner_results`, `planner_recipe_preferences`, `planner_explanations`, `planner_followup_notice`, `planner_pending_followup`, `planner_conversation` (slot), plus the Planner-only keys of Section 3.

## 6. Testable Properties (PBT-01)

| ID | Property | Kind | Component | Rule |
|---|---|---|---|---|
| TP-U5-1 | For any plan whose repeated ingredients share a unit, each line's combined amount equals the sum of that ingredient's amounts across dishes | Invariant | C-20 | PBT-03 |
| TP-U5-2 | For any plan and marks, every recipe ingredient is on exactly one line (to buy or already have), and no line names something not in the recipes | Invariant | C-20 | PBT-03 |
| TP-U5-3 | For any plan, confirmed list and marks, adding a mark never adds a to-buy item (to-buy with the mark is a subset of to-buy without it) | Invariant | C-20 | PBT-03 |
| TP-U5-4 | With no confirmed list and no marks, nothing is "already have"; nothing is ever `auto_marked` without a confirmed list | Invariant | C-20 | PBT-03 |
| TP-U5-5 | JSON round-trip of `ShoppingList` and `PlannerState` returns an equal value | Round-trip | C-11, C-13 | PBT-02 |
| TP-U5-6 | `combine_quantities([q])` of one parsable amount keeps its number and unit; order of same-unit amounts does not change the total | Invariant | C-20 | PBT-03 |

Generators added to `tests/strategies.py` (PBT-07): `quantity_texts()`, `planner_states()`, `shopping_lists()` (exists), plans with repeated ingredients.
