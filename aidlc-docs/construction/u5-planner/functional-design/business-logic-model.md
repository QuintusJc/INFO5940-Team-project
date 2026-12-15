# U5 Planner - Business Logic Model

**Stage**: CONSTRUCTION - Functional Design (minimal) | **Unit**: U5 Planner | **Date**: 2026-12-15
Rules: `business-rules.md`. Journeys: C steps 3-4, D steps 1-5 (`stories.md` Section 11).

## 1. Planner From Scratch (Journey D)

1. Description + preference form ("Suggest dishes", disabled while the description is empty).
2. `services.planner.propose(description, prefs, dietary, on_progress)` -> `PipelineResult` (BR-N2).
3. Planner slot: push result (explanations and notice cleared), set preferences, `accepted = False`.
4. Plan shown with `plan_view`; "Use these dishes" -> `accepted = True`.
5. Follow-up section with the Planner slot (BR-F1p, BR-F2p).
6. When accepted: `build_shopping_list(current plan, planner_confirmed, marks, unmarked)` -> `shopping_list_view` -> mark / unmark updates `planner_marks` / `planner_unmarked` and reruns.

## 2. Handoff (Journey C steps 3-4)

```text
Generator "Make a shopping list"
  -> state = planner.from_generator(current result, recipe preferences, confirmed)   # no call
  -> store: planner slot reset; push state.result; preferences; planner_confirmed;
            description None; marks / unmarked cleared; accepted = True
  -> navigation.go_to("planner") or show "Your shopping list is ready on the Planner page."
Planner page: plan + shopping list with confirmed items auto-marked (BR-L5)
```

## 3. `build_shopping_list(plan, confirmed, marks, unmarked)`

```text
lines = ordered dict key -> (name, [quantities], first hint)
for dish in plan, for ingredient in dish: key = shopping_key(name); append quantity; keep first hint
for each line:
    auto = confirmed and any names_match(name, c) and key not in unmarked
    have = auto or key in marks
    item = ShoppingListItem(name, combine_quantities(q), hint, already_have=have, auto_marked=auto)
to_buy = items not have; already_have = items have (plan order)
```

## 4. `combine_quantities(quantities)`

```text
groups = ordered dict unit -> total; others = []
for q: parsed = parse_quantity(q); if parsed: groups[unit] += number (unit text from the largest amount)
       else: others.append(q.strip())
return " + ".join(format(total, unit) for each group + others)     # [Q1] no conversion
```
