# Proposed Changes to technical-environment.md

**Status**: **Approved by the team (C-1 to C-13) and applied to `technical-environment.md` on 2026-11-24.** Originally a proposal for team review (Q6: C).

**Naming reconciliation when applied**: C-4, C-6, and C-12 were written before Application Design. Where they named models or functions that Application Design (approved later) renamed, the applied text uses the approved Application Design names: `ConfirmedIngredient` -> `ConfirmedIngredientList` (plus `IngredientRow`); `Recipe` -> `Dish` (plus `RecipeIngredient`); `FollowUpRequest` -> `FollowUpAction` (plus `ChatTurn`); `search_reference_recipes` -> `find_references`; `calculate_calories` -> `apply_totals`; `check_recipe_constraints` -> `check_plan` (plus `find_conflicts` for dietary checks); `run_recipe_pipeline` -> `RecipePipeline.run`. The coverage exclusion "the Streamlit UI file" became "`app.py` and `ui/`" to follow C-13.
**Basis**: `aidlc-docs/inception/requirements/requirements.md`

Each change lists the current text, the proposed text, and the requirement it comes from.

---

## C-1 Intro paragraph

- **Current**: "The user uploads one photo ... chooses servings, maximum total time, a calorie range per serving ... A recipe agent then suggests up to three recipes ... approximate calories per serving"
- **Proposed**: "The user completes a short onboarding for dietary preferences, then either (Generator) uploads one to three receipt photos, confirms a combined ingredient list, and chooses the number of dishes (1-3), a maximum total time for the whole set (15/30/45/60 min), a per-dish calorie range, and a cuisine; or (Planner) describes what they want to eat and gets recipes plus a combined shopping list. An app-coordinated pipeline generates the dishes, checks them, and asks the model to revise when needed. Users can refine the plan with action buttons or a chat box."
- **Source**: FR-1, FR-2.1, FR-4, FR-5, FR-8, FR-9

## C-2 Frameworks: Streamlit bullets

- **Add**: onboarding / preferences screen; read-only "on receipt" quantity column and highlighted unclear rows in `st.data_editor`; preference form with dish count (1-3), time (15/30/45/60), calorie range (4 options), cuisine; follow-up action buttons and `st.chat_input`; Planner page with shopping list.
- **Remove**: "preference form (servings, max time, calorie range, cuisine)".
- **Source**: FR-1, FR-3, FR-4, FR-8, FR-9

## C-3 Anthropic SDK bullet

- **Current**: "... and **tool use** (the recipe agent)"
- **Proposed**: "... **vision** (receipts), and **structured JSON output** (ingredient list, recipe plans, follow-up responses). Tool use is not required."
- **Source**: FR-5.1 (Q5: B)

## C-4 Pydantic model names

- **Proposed list**: `ReceiptItem` (add `explanation`, keep `quantity`/`unit` as on-receipt info), `ConfirmedIngredient`, `DietaryPreferences`, `RecipePreferences` (dish_count, max_total_minutes, calorie_range, cuisine), `Recipe`, `MealPlan` (replaces `RecipeSet`; includes total time, total calories, assumptions, Plan B flags), `ShoppingListItem`, `FollowUpRequest`.
- **Source**: FR-1, FR-2.4, FR-4, FR-6, FR-7, FR-9

## C-5 Stage 1: Receipt interpretation

- **Current**: "Input: one receipt photo." / "one vision call"
- **Proposed**: "Input: one to three receipt photos (one vision call per image, results merged into one list). Each item also includes a short plain-language `explanation` for unclear or unfamiliar products. Repeated items are flagged for review. Quantity and unit are shown read-only as 'on receipt' and never treated as the amount available. If one image is unreadable, the app asks for a clearer copy of that image only."
- **Source**: FR-2.1, FR-2.4, FR-2.6, FR-2.7, FR-3.4

## C-6 Stage 2: replace "Recipe agent (tool-using agent)" with "Recipe pipeline (app-coordinated)"

- **Proposed text**:
  - **Input**: confirmed ingredients, `RecipePreferences` (dish count 1-3; max total time 15/30/45/60 for all dishes; per-dish calorie range Below 400 / 400-below 600 / 600-800 / No preference; cuisine), and `DietaryPreferences`.
  - **Output**: a `MealPlan` with exactly the requested number of dishes, or a conflict explanation plus Plan B.
  - **Pipeline** (fixed order, run by the app):
    1. `search_reference_recipes` - app looks up matching reference dishes and adds them to the prompt.
    2. Model generates the plan with per-ingredient calorie estimates.
    3. `calculate_calories` - Python totals per dish and for the plan (no servings division).
    4. `check_recipe_constraints` - total time, per-dish calorie range, cuisine, dish count, dietary preferences, unconfirmed ingredients.
    5. If checks fail, the app sends the problems back and asks for a revision: **at most 2 revisions (3 generation calls)**. Still failing -> explain the conflict and offer Plan B.
- **Remove**: "Claude decides which tools to call", "The loop stops after 10 tool calls", servings 1-6, 10-120 slider, min/max kcal per serving.
- **Tool table**: rename column "Tool" to "Pipeline function"; `calculate_calories` returns per-dish and plan totals (no servings); `check_recipe_constraints` adds dish count and dietary checks.
- **Source**: FR-4, FR-5, FR-7 (Q5: B, CQ2: A, CQ3: A)

## C-7 New sections to add

- **Plan B**: conflict explanation first; changes clearly identified; labeled "uses confirmed ingredients" or "requires additional purchases"; dietary rules still apply. (FR-7)
- **Follow-up**: action buttons with structured inputs plus a chat box (500 char limit); changes re-run steps 3-5 of the pipeline. (FR-8)
- **Planner**: free-text description (500 chars), same pipeline, combined shopping list with recipe units plus suggested store unit, auto "already have" from Generator list (undoable). (FR-9)

## C-8 Session data

- **Current**: "No database ... live in Streamlit `st.session_state` for the current session only."
- **Proposed**: "No database or accounts. Ingredient list, plans, receipt images (in memory), and conversation live in `st.session_state` for the session only. **Exception**: dietary preferences are saved to a local, git-ignored JSON file until the user clicks 'Clear preferences'."
- **Source**: FR-1.4, FR-1.6, FR-2.10, NFR-1.7

## C-9 Testing

- **Add**: Hypothesis for property-based testing (pure functions and round-trips; seed logging). Receipt fixtures cover Wegmans, Tops, Aldi, Walmart / Target, and an Asian grocery store. Live test reports the percentage found with no pass/fail threshold.
- **Update example test**: replace `test_calories_divided_by_servings` and the `servings` arguments with per-dish / plan-total examples; replace `test_agent_returns_at_most_three_recipes` with a pipeline test asserting at most 3 generation calls.
- **Source**: NFR-5.5, NFR-5.6, NFR-6 (Q7, Q21, Q25)

## C-10 Do NOT Use table

- **Update reason** for LangChain row: "one vision call and an app-coordinated pipeline" instead of "one agent with three tools".
- **Update** database row "Use Instead": "`st.session_state`; local JSON file for dietary preferences only".

## C-11 Security Basics

- **Uploads**: "one to three images per request" instead of "one image at a time".
- **Prompt injection**: add chat messages and Planner descriptions (500 chars) and dietary free text (200 chars) as data-not-instructions inputs.
- **Limits**: replace "10 tool calls" with "at most 3 generation calls (2 revisions)"; keep 4,000 output tokens per call.
- **Logging**: also never log dietary preferences.
- **API failures**: one automatic retry, then friendly error with "Try again"; user data kept.
- **Source**: FR-2.1, FR-5.6, FR-10, NFR-2

## C-12 Example code patterns

- Update the Streamlit example to use dish count, 15/30/45/60 time options, calorie-range radio, and `run_recipe_pipeline` instead of `run_recipe_agent`.
- Update `calculate_calories` example to return per-dish totals with no `servings` parameter.

## C-13 Package layout (added during Application Design)

- **Current**: "Application code lives in `src/receiptchef/`" and "all model calls go through `src/receiptchef/llm_client.py`"
- **Proposed**: Layered package: `src/receiptchef/ui/`, `services/`, `domain/`, `infra/`. The single LLM client moves to `src/receiptchef/infra/llm_client.py` (rule unchanged: the only module that imports `anthropic`). Add `data/dietary_terms.json` next to `data/reference_recipes.json`. Preferences file at `.receiptchef/preferences.json` (add `.receiptchef/` to `.gitignore`). Tests use `tests/fakes/fake_llm_client.py` implementing the `LLMClient` protocol.
- **Source**: Application Design Q1 B, Q8 A, Q10 B, Q12 A; `aidlc-docs/inception/application-design/components.md`

---

# [R2] Proposed Changes C-14 to C-22: Ingredient-Photo Recognition (2026-12-05)

**Status**: **[R3] WITHDRAWN 2026-12-14** (ingredient photos cut, team decision 1). C-14 to C-22 were never applied and are kept below for traceability only; do not apply them. ~~Proposed for team review (CR-Q12: A). Not applied.~~
**Basis**: `requirements.md` Revision 2 (FR-2.1, FR-2.6 to FR-2.17, FR-3.2, FR-3.4, FR-3.8, FR-3.9, FR-10.3, NFR-1.6, NFR-2.3, NFR-2.4, NFR-2.6, NFR-3.2, NFR-5.8 to NFR-5.10). Model and service names follow CR-Q16 and will be confirmed in the Application Design revision.

## C-14 Intro paragraph (Generator bullet)

- **Current**: "**Generator:** uploads one to three English-language grocery receipt photos, reviews and confirms a combined ingredient list, ..."
- **Proposed**: "**Generator:** uploads up to three English-language grocery receipt images, up to three ingredient photos (a fridge shelf, a pantry shelf, or groceries on a counter), or both; reviews and confirms a combined ingredient list that shows where each item came from, ..."
- **Source**: FR-2.1, FR-3.8

## C-15 Frameworks: Streamlit bullets

- **Current**: "receipt upload (`st.file_uploader`, up to three images)"
- **Proposed**: "two upload areas (`st.file_uploader`): receipts (up to three images) and ingredient photos (up to three images, with a reminder to frame only food)"
- **Current**: "unclear rows are highlighted with the raw receipt text and a plain-language explanation"
- **Proposed**: "unclear rows are highlighted with the original text (raw receipt line, or for photos a 'seen as' description with location and any label text), a plain-language explanation, and for photo items up to three alternative names to pick from; a 'Source' column shows Receipt 1-3, Photo 1-3, or Added by you"
- **Source**: FR-2.1, FR-2.11, FR-3.2, FR-3.8, FR-3.9

## C-16 Anthropic SDK and Pydantic bullets

- **Current**: "using **vision** (receipts)"
- **Proposed**: "using **vision** (receipts and ingredient photos)"
- **Current**: "`ReceiptItem` (raw text, ingredient name, on-receipt quantity and unit, status, plain-language `explanation`)"
- **Proposed**: "`ExtractedItem` (`source_kind` receipt or photo; ingredient name; for receipts raw text and on-receipt quantity and unit; for photos a 'seen as' description, label text, and up to three alternative names; status; plain-language `explanation`)"
- **Source**: FR-2.3, FR-2.12, FR-2.13; CR-Q16

## C-17 LLM workflow: Stage 1

- **Current heading**: "Stage 1: Receipt interpretation (one vision call per image)"
- **Proposed heading**: "Stage 1: Ingredient extraction from receipts and photos (one vision call per image)"
- **Current**: "The product works in model stages run by the app, with a required user confirmation step between receipt interpretation and recipe generation."
- **Proposed**: "... between ingredient extraction and recipe generation."
- **Add** after the receipt output list, a "Photo output" list: one vision call per photo with a photo-specific prompt; for each visible food item: `ingredient_name`, `seen_as` (short description with location), `label_text` (readable label text in its original language, if any), `status` (`"food"` or `"unclear"`), `explanation` and up to three `alternatives` for unclear items. Opaque or unlabeled containers are returned as unclear "Unknown container" items. No quantity is ever returned for photos. Non-food objects are left out; people and personal items (mail, ID cards, medication labels, screens) are ignored and their text is never returned. Every unsure item is marked; there is no per-photo limit.
- **Update**: "Input: up to three receipt images and up to three ingredient photos (at least one image). Receipts are processed first, then photos, one vision call per image, and the results are merged into one list with source labels."
- **Update**: duplicate flags apply across receipts and photos. An image in the wrong upload area fails for that area and the user is asked to move it. A photo with no recognizable food gets a "clearer photo" message.
- **Source**: FR-2.1, FR-2.6, FR-2.7, FR-2.12 to FR-2.17

## C-18 Session data and Cloud and Deployment

- **Current**: "The ingredient list, receipt images (in memory only), plans, and conversation ..."
- **Proposed**: "The ingredient list, receipt images and ingredient photos (in memory only), plans, and conversation ..."
- **Current**: "Receipt photos and results are not stored after the session ends."
- **Proposed**: "Receipt images, ingredient photos, and results are not stored after the session ends."
- **Source**: FR-2.10 (CR-Q9)

## C-19 Testing

- **Add** photo fixtures: 6 photos from team members' own kitchens in `tests/fixtures/photos/` (2 fridge, 2 pantry, 2 counter; at least one with non-English packaging and one with look-alike produce; no people or personal documents in frame), each paired with an expected-ingredients JSON file.
- **Update** the live test: also runs on photo fixtures and reports, per photo and overall, the percentage of expected ingredients found, the count of wrongly named items, and the number of confirmations; no pass/fail threshold.
- **Update** test folder name `tests/u2_receipt_intake/` to `tests/u2_ingredient_intake/` if the Units revision renames U2 (CR-Q17).
- **Source**: NFR-5.8, NFR-5.9, NFR-5.10

## C-20 Do NOT Use

- **Add row**: "Separate image-recognition models or services (YOLO, Google Cloud Vision, AWS Rekognition) | A second model to train, host, or pay for; Claude vision already reads photos | Claude vision with a photo-specific prompt and Pydantic validation"
- **Update** LangChain row reason: "one vision call per image" instead of "one vision call per receipt".
- **Update** image-generation row reason: "Generated images of dishes are out of scope" instead of "Food photos are out of scope" (ingredient photos are now in scope as **input**).
- **Source**: NFR-1.6, Section 5

## C-21 Security Basics

- **Uploads**: "up to three receipt images and up to three ingredient photos per request" instead of "one to three images per request".
- **Privacy**: add "The photo prompt tells the model to ignore people and non-food personal items (mail, ID cards, medication labels, screens) and never return their text; the photo upload area reminds users to frame only food."
- **Prompt injection**: add "text visible in photos (package labels)" to the data-not-instructions inputs.
- **Limits**: add "one vision call per image, at most 6 extraction calls per request, each with at most one validation retry".
- **Logging**: also allow per-image item and unclear-item counts; never log extracted label text.
- **Source**: FR-2.16, NFR-2.3, NFR-2.4, NFR-2.6, NFR-3.2

## C-22 Priority note

- **Add** under the intro or LLM workflow: "Ingredient photos are **Should** priority: built right after the receipt flow works, and cut first if time runs short."
- **Source**: requirements.md Section 6 (CR-CQ4: A)

---

# [R3] Proposed Changes C-23 to C-27: Photo Cut and Prototype Features (2026-12-14)

**Status**: **[S4] Applied to `technical-environment.md` on 2026-12-16** (Step 4, team request), in their final as-built form: C-25 uses the delivered 3 Wegmans receipts (NFR-5.5 [B&T]); C-26 also covers the AI-drafted, team-reviewed `reference_recipes.json`; C-23 places `SampleLLMClient` in `infra/sample_llm_client.py`, beside `infra/llm_client.py`. ~~Proposed for team review. Not applied. `technical-environment.md` has not been edited (same rule as CR-Q12: A).~~
**Basis**: `requirements.md` Revision 3 (FR-6.7, FR-9.11, FR-10.5, NFR-1.6, NFR-5.1, NFR-5.5, NFR-5.11), `components.md` D-13 to D-15.

## C-23 Single client module

- **Current**: "all model calls go through `src/receiptchef/llm_client.py`, the only module that imports `anthropic`"
- **Proposed** (in addition to C-13's path change): add "In sample mode (Could), the app uses `SampleLLMClient` (`infra/sample_llm_client.py`), which implements the same `LLMClient` protocol, returns bundled recorded responses, and never imports `anthropic` or calls the network."
- **Source**: FR-10.5, D-14

## C-24 Do NOT Use: image generation

- **Add** to the image-generation row: "The app never generates images. Bundled static ingredient icons (`src/receiptchef/assets/ingredients/`) are allowed; the prototype's dish pixel-art prompt is dropped."
- **Source**: NFR-1.6, FR-6.7, team decision 2

## C-25 Testing: receipt fixtures and coverage

- **Current**: 5-10 receipts covering the five store types; at least 80% line coverage
- **Proposed**: at least 3 receipts (the Wegmans receipt from the prototype sample plus at least 2 more, other stores preferred) by 2026-12-15 noon; 80% coverage target, which the team may lower at Build and Test if the schedule slips, while dietary-safety tests, calorie-total tests, and the blocking PBT rules are always kept
- **Source**: NFR-5.1, NFR-5.5 (R3-Q5 A, R3-Q12 B)

## C-26 Bundled data

- **Current**: `data/reference_recipes.json` (AI-drafted, team-reviewed); `dietary_terms.json` hand-written by the team (C-13 / Follow-Up 2 A)
- **Proposed**: `dietary_terms.json` is drafted by AI in the format from U3 Functional Design and reviewed and corrected by the team before the dietary-check code is generated; add `data/sample/journey_a.json` (Could, sample mode) and `src/receiptchef/assets/` (ingredient icons, catalog, banner files)
- **Source**: R3-Q13 B, D-13, D-14

## C-27 Intro and scope wording

- **Proposed**: state that ingredient photos were planned (Revision 2) and cut on 2026-12-14; Generator starts from 1-3 receipts, and items bought without a receipt are added by hand in the review table
- **Source**: requirements Section 5, FR-2 (Revision 3)
