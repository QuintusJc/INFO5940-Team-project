# U3 Recipe Engine - Frontend Components

**Stage**: CONSTRUCTION - Functional Design (minimal) | **Unit**: U3 Recipe Engine | **Date**: 2026-12-15

## 1. Generator Page Sections Added by U3 (shared-file rule: new sections after U2's)

```text
Generator page (ui/pages/generator.py)
+-- 1-3 upload / review / confirm (U2)
+-- 4. Recipe preferences   (only with a confirmed list)
|   +-- preference_form (ui/widgets/preference_form.py)   keys: pref_dishes, pref_minutes,
|   |                                                      pref_calories, pref_cuisine,
|   |                                                      suggest_recipes_button
|   +-- regenerate offer (BR-P6)                           key: regenerate_button
+-- 5. Your plan
|   +-- plan_view (ui/widgets/plan_view.py)
|   +-- Try again (unavailable)                            key: plan_retry
+-- (U4 adds the follow-up panel below the plan)
```

## 2. `preference_form.render(current: RecipePreferences | None) -> RecipePreferences | None`

`st.form` with four radios (horizontal) and help texts (BR-F2); returns the choices when "Suggest recipes" is clicked, else `None`. Labels map to enums: "Below 400" -> `below_400`, "400-below 600" -> `from_400_to_600`, "600-800 kcal" -> `from_600_to_800`.

## 3. `plan_view.render(result: PipelineResult, dietary: DietaryPreferences | None, catalog: IconCatalog | None = None) -> None`

Renders Section 5 of the business logic model. Uses `st.container(border=True)` per dish, `st.markdown` for the groups, a numbered list for steps, `display_kcal` for numbers, and `notices.allergen_notice()` / `notices.calorie_notice()`. With Halal selected it adds "Use halal-certified meat." (BR-T6). With a catalog (Could, Q2) each ingredient line gets `ingredient_icon.icon_html(name, catalog)` before the text.

## 4. `ingredient_icon.icon_html(name, catalog) -> str` (Could)

`<img src="data:image/webp;base64,..." alt="" width="24" height="24">` for the matched file or `bag.webp`; images are read once and cached. The ingredient text is rendered separately.

## 5. Texts

| Situation | Text |
|---|---|
| Progress, call 1 | "Creating your plan..." |
| Progress, calls 2-3 | "Checking and improving the plan (try N of 3)" |
| Plan B choices | "You can use this Plan B, change your preferences above and create a new plan, or ask for a change below." |
| Insufficient | "Your list doesn't have enough for a full meal. You'll also need: A, B, C." |
| No safe plan | BR-B6 |
| Halal note | "Use halal-certified meat." |
| Free-text note | "Other restrictions you typed are checked by AI only." |

## 6. Tests

`AppTest` with `FakeLLMClient` and hand-made term and reference data injected through `make_services`: Journey A steps 6-7 (ok plan with totals and groups), Journey B steps 4-6 and 8 (peanut draft flagged, revisions, Plan B with 2 dishes, explanation keeps the allergy, notice), Journey C step 1 (insufficient), no safe plan, unavailable then Try again, regenerate offer.
