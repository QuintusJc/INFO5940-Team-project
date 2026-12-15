# U3 Recipe Engine - Business Logic Model

**Stage**: CONSTRUCTION - Functional Design (minimal) | **Unit**: U3 Recipe Engine | **Date**: 2026-12-15
Rules: `business-rules.md`. Journeys: A steps 6-7, B steps 1 and 4-6 and 8, C step 1 (`stories.md` Section 11).

## 1. Generate From the Generator Page (C-03 preferences and results sections)

1. Shown only when `confirmed_list()` exists (BR-F5). The user submits the form -> `set_recipe_preferences(p)`.
2. Build `PlanRequest(source="generator", confirmed=..., description=None, preferences=p, dietary=store.dietary(), current_plan=None, change=None)`.
3. `result = services.pipeline.run(request, on_progress)` inside a status box (BR-G10).
4. `push_result(result)`; `set_preferences_changed(False)`; the page renders `plan_view.render(result)`.

## 2. `RecipePipeline.run(request, on_progress=None) -> PipelineResult`

```text
references = find_references(cuisine, confirmed names, reference data, limit 6)
latest = None; problems = []; calls = 0; last_error = None
while calls < 3:
    calls += 1; on_progress(calls, 3)
    prompt = generation_prompt(request, references)            if calls == 1
             revision_prompt(request, latest, problems, format_error)  otherwise
    response = llm.text_json(prompt, GenerationSchema)
    if response.status == "unavailable": return unavailable(error_kind, calls)
    if response.status == "invalid_output": last_error = kind; format_error = True; continue
    plan = apply_totals(to_meal_plan(response.value))  -> plan, estimate problems
    problems = estimate problems + check_plan(plan, request, terms)
    latest = (plan, problems, response.value)
    if not problems: return ok / insufficient_ingredients (BR-B5)
if latest is None: return unavailable(last_error or "validation", calls)
if any blocking problem in latest: return no_safe_plan(problems, calls)    # no plan
return plan_b(latest plan with is_plan_b, changes, label; explanation BR-B4)
   (or insufficient_ingredients with is_plan_b when the model said so)
```

Every exit logs once (BR-G9). `problems_last_attempt` is always the latest problem list.

## 3. `check_plan(plan, request, terms) -> list[CheckProblem]`

Time (BR-K1), calories per dish (BR-K2), cuisine per dish (BR-K3), dish count (BR-K4), unconfirmed ingredients (BR-K5), dietary (`find_conflicts`, Section 4), `other_restriction_conflicts` (BR-T4). Order of problems: dish count, time, calories, cuisine, unconfirmed, dietary.

## 4. `find_conflicts(plan, dietary, terms) -> list[CheckProblem]`

For each selected option: resolve `includes`; for each text (ingredient names, dish names, steps): normalize, remove exception phrases, look for terms (BR-T1, BR-T2); for each ingredient: tags intersect options (BR-T3). One problem per conflicting text with a detail such as "Dish 1 ingredient 'peanut sauce' conflicts with Peanuts". Problem details never include free-text restrictions verbatim beyond the model's own conflict names.

## 5. Display (`plan_view.render(result)`)

| Status | Shown |
|---|---|
| `ok` | "Your plan", summary (BR-P4), dish cards (BR-P3), notices (BR-P5) |
| `plan_b` | Conflict explanation (warning), "Plan B" title, "Changes from your request" list, purchase label, summary, dish cards, the three-choices line (BR-B7), notices |
| `insufficient_ingredients` | Missing-ingredients message (BR-B5), purchase label, summary, dish cards (marked Plan B if `is_plan_b`), notices |
| `no_safe_plan` | BR-B6 message, allergen notice; no plan |
| `unavailable` | `notices.model_error(kind)`; "Try again" re-runs the same request |

## 6. Regenerate Offer (BR-P6)

If `preferences_changed()` and `current_result()` has a plan: info line + "Create a new plan" -> same flow as Section 1 with the stored recipe preferences and the new dietary copy.

## 7. Prototype Clean-Up (U3-D16)

Delete `src/receiptchef/kitchen.py` and `tests/test_prototype.py`; remove their entries from `pyproject.toml` (coverage omit, ruff exclude, mypy exclude) and the `PROTOTYPE` set in `tests/test_architecture.py`.
