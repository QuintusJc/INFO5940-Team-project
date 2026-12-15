# U4 Follow-Up - Domain Entities

**Stage**: CONSTRUCTION - Functional Design (minimal, R3-Q1 A) | **Unit**: U4 Follow-Up | **Date**: 2026-12-15
**Builds on**: U1 contracts (`FollowUpAction`, `FollowUpResult`, `ChatTurn`, `MealPlan`), U3 (`PlanRequest`, `RecipePipeline`, `PipelineResult`, `check_plan`, `apply_totals`, `DietaryTerms`); `component-methods.md` C-10, C-12, C-14, C-20
**Decisions**: U4-D1 to U4-D12 in `business-rules.md` Section 7

## 1. Shared Contracts U4 Uses

| Entity | How U4 uses it |
|---|---|
| `FollowUpAction` | One button action with its structured inputs (FR-8.2). **Additive change (U4-D3)**: `drop_dish_indexes: list[int] = []` for "Change the number of dishes" when lowering the count; `drop_dish_index` stays unused (kept for compatibility) |
| `FollowUpResult` | `kind` explanation / plan_updated / additional_list / declined / unavailable, **plus `answer` (U4-D13)**; `text`; `pipeline`. **Additive change (U4-D4)**: `additional: list[DishAdditional] = []` for "What else do I need to buy?"; `error_kind: ErrorKind \| None = None` for explain / chat failures |
| `ChatTurn` | Conversation lines (user max 500 characters), session only (FR-8.8) |
| `PlanRequest` (U3) | Plan changes use `source="followup"`, `current_plan`, `change` (plain sentence, max 500, U3-D1) |

## 2. Follow-Up Context (`domain/followup.py`, U4-D1)

```python
class FollowUpContext(FrozenModel):
    plan: MealPlan                               # the current plan (shown on the page)
    confirmed: ConfirmedIngredientList | None    # Generator list, or Planner "already have" list (U5)
    description: str | None                      # Planner text (U5), else None
    preferences: RecipePreferences               # the preferences the plan was made with
    dietary: DietaryPreferences                  # saved preferences (session copy)
    conversation: list[ChatTurn]                 # last turns, session only
    source: Literal["generator", "planner"]

class DishAdditional(FrozenModel):               # one dish in "What else do I need to buy?"
    dish_index: int
    dish_name: str
    to_buy: list[RecipeIngredient]               # source "additional"
    pantry: list[RecipeIngredient]               # source "assumed_pantry" (please check)
```

Pure functions in `domain/followup.py`: `change_text(action, plan) -> str` (the sentence sent as `PlanRequest.change`, BR-A1 to BR-A5), `drop_dishes(plan, indexes) -> MealPlan` (BR-A3), `validate_action(action, plan) -> str | None` (plain error text for impossible inputs).
`domain/shopping.py` (created by U4, owned by U5, `unit-of-work.md` Section 3 note): `additional_items(plan) -> list[DishAdditional]` (BR-A7, D-5).

## 3. Model Output Schemas (`services/prompts.py`)

```python
class ExplanationSchema(BaseModel):     # extra="forbid"
    text: str                           # 1-800 chars, plain English, beginner level

class ChatReplySchema(BaseModel):       # extra="forbid"
    kind: Literal["answer", "plan_change", "declined"]
    text: str                           # 1-800 chars, shown to the user
    change: str | None                  # at most 300 chars; required for plan_change: the requested
                                        # change restated as one plain instruction
```

A `plan_change` reply without `change` is treated as `answer` (U4-D7).

## 4. Session State Added by U4 (C-07, additive)

| Method | Purpose |
|---|---|
| `explanations() -> dict[str, str]` / `add_explanation(key, text)` / `clear_explanations()` | Step explanations for the current plan, key `"<dish>-<step>"` (Q3 A); cleared whenever a new result is pushed |
| `followup_notice() -> FollowUpResult \| None` / `set_followup_notice(r)` | Last follow-up outcome that did not replace the plan (declined, failure, additional list) |
| `pending_followup() -> FollowUpAction \| str \| None` / `set_pending_followup(x)` | The last request, for "Try again" after `unavailable` |

`push_result` is wrapped by the page so explanations are cleared with every new plan.

## 5. Results Mapping

| Follow-up | Model calls | `FollowUpResult.kind` | Page |
|---|---|---|---|
| Replace ingredient, different dish, more dishes, adjust time / calories, other meals | 0-3 (pipeline) | `plan_updated` with `pipeline` | Plan with a plan -> push as current; otherwise keep the plan and show the message (Q2 A) |
| Fewer dishes | 0 | `plan_updated` | Push as current |
| Explain a step | 1 | `explanation` | Under the step (Q3 A) and in the conversation |
| What else do I need to buy? | 0 | `additional_list` | In the panel, grouped by dish |
| Chat | 1 (+0-3) | `answer` / `declined` / `plan_updated` | Conversation; plan pushed when it has a plan |
| Any call `unavailable` | - | `unavailable` with `error_kind` | Error and "Try again" (re-sends the pending request) |

## 6. Testable Properties (PBT-01)

| ID | Property | Kind | Component | Rule |
|---|---|---|---|---|
| TP-U4-1 | For any plan and valid set of indexes to drop, `drop_dishes` keeps the other dishes unchanged and in order, and totals equal the sums (after `apply_totals`) | Invariant | C-10 / domain | PBT-03 |
| TP-U4-2 | `additional_items` returns exactly the `additional` and `assumed_pantry` ingredients of each dish, in plan order, and nothing else | Invariant | C-20 | PBT-03 |
| TP-U4-3 | For any fake chat reply and any pipeline response sequence, `handle_chat` makes at most 4 model calls, and a returned plan never has a `dietary` or `unconfirmed_ingredient` problem | Invariant (safety) | C-10 | PBT-03 |
| TP-U4-4 | For any plan and step, `handle_action(explain_step)` returns no pipeline result and makes exactly 1 call; `identify_additional` and fewer-dish changes make 0 calls | Invariant | C-10 | PBT-03 |
| TP-U4-5 | JSON round-trip of `ChatReplySchema`, `ExplanationSchema`, `FollowUpAction`, `FollowUpContext` returns an equal value | Round-trip | C-12, C-13 | PBT-02 |
| TP-U4-6 | For any valid action on any plan, `change_text` is non-empty and at most 500 characters (fits `PlanRequest.change`) | Invariant | domain | PBT-03 |

Generators added to `tests/strategies.py` (PBT-07): `follow_up_contexts()`, `chat_replies()`, `explanations()`, and actions valid for a given plan.
