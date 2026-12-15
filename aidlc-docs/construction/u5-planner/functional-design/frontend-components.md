# U5 Planner - Frontend Components

**Stage**: CONSTRUCTION - Functional Design (minimal) | **Unit**: U5 Planner | **Date**: 2026-12-15

## 1. Planner Page (`ui/pages/planner.py`, replaces the U1 placeholder)

```text
Planner
+-- (after a handoff) info: "These dishes come from your Generator plan."
+-- 1. Describe what you want    text area key planner_description_input (max 500, counter)
|   +-- preference_form(key_prefix="planner_pref", submit_label="Suggest dishes",
|                       disabled=description empty)         submit key planner_pref_submit
+-- 2. Your dishes               plan_view (Planner slot explanations, icons)
|   +-- Try again (unavailable)                               key planner_retry
|   +-- "Use these dishes" (plan shown, not accepted)        key planner_accept
+-- 3. Change or ask about your dishes   followup_section (Planner slot, keys prefixed planner_fup_)
+-- 4. Shopping list (accepted)  shopping_list_view
```

## 2. `shopping_list_view.render(sl, catalog) -> tuple[set[str], set[str]]`

Two columns "To buy" / "Already have". Each line: icon (Q2), text, a checkbox "I have it" (to buy, key `shop_have_<key>`) or "Undo" (already have, key `shop_undo_<key>`), and the note "From your confirmed ingredient list" for auto-marked lines. Returns the keys newly marked and newly unmarked in this run. Caption: "Store units are approximate."

## 3. Generator Additions

- Section 5: "Make a shopping list" button (key `make_shopping_list`) under any result with a plan (BR-O1).
- U4 additional list: "Make a shopping list" (key `make_shopping_list_extra`) (US-FUP-07 Scenario 2).
- Section 6 now rendered by `followup_section.render(...)` with the Generator slot (keys unchanged: `fup_*`).

## 4. `followup_section.render(slot, services, confirmed, description, source, key_prefix, handoff)`

U4's section 6 logic moved out of `generator.py` (U5-D2); `key_prefix` is `fup` (Generator, unchanged) or `planner_fup`; `handoff` is an optional callback that adds the "Make a shopping list" button to the additional list (Generator only).

## 5. Tests

`AppTest`: Journey D (describe, suggest disabled until text, vegetarian applied through the pipeline checks, change to 2 dishes, accept, combined list, mark rice and onions), Journey C steps 3-4 (handoff with no model call, confirmed items auto-marked, to-buy only additional and unconfirmed pantry items, undo an auto mark), US-FUP-09 Scenario 2 (follow-up on the Planner updates the list), unavailable + Try again, icons on lines; U4 Generator tests unchanged.
