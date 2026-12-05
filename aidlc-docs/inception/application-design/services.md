# ReceiptChef - Services and Orchestration

**[R2] Revision 2 (2026-12-05)**: S-1 renamed and extended for ingredient photos; changed text marked **[R2]**.

Services live in `src/receiptchef/services/`. They contain no Streamlit code, receive their dependencies through the constructor (Q12: A), and return result objects (Q11: B). The UI decides how to display each result status.

---

## S-1 IngredientExtractionService [R2] (was ReceiptExtractionService)

**Responsibility**: Turn 0-3 prepared receipt images and 0-3 prepared ingredient photos (at least 1 image in total) into one reviewable ingredient list (CR-Q16: A).

**Orchestration** (Q6: A, sequential; **[R2]** receipts first, then photos, A-9):
1. For each image, in order (receipts 1-3, then photos 1-3):
   1. Call `on_progress(kind, position, total)` if given (D-8).
   2. Build `receipt_extraction_prompt()` for receipts or **[R2]** `photo_extraction_prompt()` for photos.
   3. Call `llm.vision_json(prompt, image, ReceiptExtractionSchema)` or **[R2]** `PhotoExtractionSchema`.
   4. If `status="invalid_output"`, retry once (FR-2.8). If still invalid, mark that image `invalid_output`.
   5. If `status="unavailable"` (after the client's own retry), mark the image `unavailable` and stop processing remaining images; the UI shows the "Try again" error (US-ERR-01).
   6. **[R2]** Map `image_kind` to the image status (D-7): wrong kind for the area -> `wrong_area`; receipt area `other` -> `not_a_receipt` or `unreadable`; photo with no food items -> `no_food`. These images contribute no items.
   7. Convert schema items to `ExtractedItem` (validators drop any quantity on photo items and reject `non_food` photo items).
   8. Log `item_count` and `unclear_count` for the image (never label text).
2. `domain.ingredients.merge_extractions(per_image)` drops non_food items, combines items, sets source labels, and flags duplicates within and **[R2]** across receipts and photos (CR-Q7).
3. Return `ExtractionResult` with per-image status and merged rows.

**Re-upload one image** (US-UPL-03): `extract_one(image, kind, index)` then `merge_into(existing_rows, new)` keeps the user's edits.

**Never**: writes images to disk, logs image content or label text, returns payment or loyalty data, **[R2]** returns text or descriptions of people or personal items in photos, or returns a quantity for a photo item (instructed in prompts; quantities also blocked by validators).

---

## S-2 RecipePipeline (shared, Q5: A)

**Responsibility**: The only path that creates or changes a meal plan. Used by Generator, Planner, and plan-changing follow-ups.

**Orchestration**:

```mermaid
flowchart TD
    A["PlanRequest"] --> B["Reference lookup<br/>find_references"]
    B --> C["Build generation prompt"]
    C --> D["LLM text_json<br/>call 1 of max 3"]
    D --> E{"LLM status ok?"}
    E -- "unavailable" --> X["PipelineResult unavailable"]
    E -- "ok" --> I{"Model says<br/>insufficient ingredients?"}
    I -- "yes" --> Y["PipelineResult insufficient_ingredients<br/>with missing list"]
    I -- "no" --> F["apply_totals<br/>Python calorie sums"]
    F --> G["check_plan"]
    G --> H{"Any problems?"}
    H -- "no" --> OK["PipelineResult ok"]
    H -- "yes" --> J{"Calls used < 3?"}
    J -- "yes" --> K["Build revision prompt<br/>with problems"]
    K --> D
    J -- "no" --> L{"Only time, calories,<br/>cuisine, or dish count problems?"}
    L -- "yes" --> PB["PipelineResult plan_b<br/>changes from checker"]
    L -- "no: dietary or<br/>unconfirmed problems" --> NS["PipelineResult no_safe_plan"]
```

**Text alternative**: lookup references -> generate (call 1) -> if the API is unavailable, return `unavailable`; if the model says ingredients are insufficient, return `insufficient_ingredients` with the missing list -> compute calories in Python -> check -> if no problems, return `ok` -> otherwise revise with the problem list (up to 2 revisions, 3 calls total) -> after the last call, if only time / calories / cuisine / dish-count problems remain, return the plan as `plan_b` with the change list computed by the checker; if dietary or unconfirmed-ingredient problems remain, return `no_safe_plan`.

**Key rules** (detailed in Functional Design):
- Plan B never costs an extra call (design decision D-1 in `components.md`).
- Dietary problems are never converted into "changes from your request" (US-PLB-03).
- `invalid_output` from a generation call counts as a used call and is treated like a failed check with a "fix the format" problem.
- The model never supplies totals; `apply_totals` overwrites them.
- `generation_calls` is recorded in the result and logged.

**Request sources**:

| Source | `confirmed` | `description` | `current_plan` / `change` |
|---|---|---|---|
| Generator | Confirmed list | None | None |
| Planner | Generator list if present (for context only) or None | Planner text | None |
| Follow-up | Current list | Planner text if in Planner | Current plan + button action or chat change text |

---

## S-3 FollowUpService (Q7: A)

**Responsibility**: Handle follow-up buttons and chat for both Generator and Planner.

**Button routing (fixed)**:

| Button | Type | Handling |
|---|---|---|
| Replace an ingredient | Plan change | `pipeline.run(change=action)` |
| Suggest a different dish | Plan change | `pipeline.run(change=action)` |
| Change the number of dishes | Plan change | Dropping a dish: local removal then `apply_totals` + `check_plan` (no model call); adding: `pipeline.run` |
| Adjust time or calorie preference | Plan change | `pipeline.run(preferences=new)` |
| Suggest other meals | Plan change | `pipeline.run` with no current plan; UI keeps the previous result (US-FUP-06) |
| Explain a cooking step | Explain only | `llm.text_json(explain_prompt)` -> `FollowUpResult(kind="explanation")` |
| What else do I need to buy? | Explain only | `domain.shopping.additional_items(plan)`; no model call (D-5) |

**Chat routing**:
1. `llm.text_json(chat_prompt(context, text), ChatReplySchema)`; the reply type is `answer`, `plan_change`, or `declined`.
2. `answer` -> show text. `declined` (off topic, attempt to override rules or drop an allergy) -> show the short explanation (US-FUP-08, US-PLB-03).
3. `plan_change` -> `pipeline.run(change=<model's restated change>)`; the result goes through the same checks, so a chat request like "add peanuts anyway" cannot produce a peanut plan even if the model misroutes it.

**Every follow-up** receives the current plan, ingredient list (or Planner "already have" list), recipe preferences, and saved dietary preferences (FR-8.4).

---

## S-4 PlannerService

**Responsibility**: Planner entry, Generator-to-Planner handoff, and shopping list.

| Operation | Orchestration |
|---|---|
| `propose` | Build `PlanRequest(source="planner")` -> `pipeline.run` |
| `from_generator` | Copy current plan, preferences, and confirmed list into `PlannerState`; no model call (US-PLN-04) |
| `shopping_list` | `domain.shopping.build_shopping_list(plan, confirmed, manual_marks, unmarked)`; recalculated every time the plan changes (FR-9.9) |

Store-unit hints come from each `RecipeIngredient.store_unit_hint` produced during generation (Q9: A). When the same ingredient has different hints across dishes, the builder chooses one by a rule set in Functional Design.

---

## S-5 Cross-Cutting Patterns

| Concern | Pattern | Where |
|---|---|---|
| API failure | One automatic retry inside `AnthropicLLMClient`; then `status="unavailable"` result; UI shows "Try again"; SessionStore keeps all data | C-22, C-07, US-ERR-01 |
| Invalid model output | `status="invalid_output"`; extraction retries once per image; pipeline counts it as a used call | C-08, C-09 |
| Prompt injection | Prompts put receipt text, ingredient names, descriptions, and chat inside delimited data blocks; **[R2]** the photo prompt states that any text visible in a photo is data; all outputs validated; all plans checked in Python | C-12, C-17, C-18 |
| Input limits | Pydantic validators on models; UI widgets enforce the same limits | C-13, C-06 |
| Cost limits | Max 3 generation calls per pipeline run; 4,000 output tokens per call; **[R2]** one extraction call per image, max 6 per request (NFR-3.2) | C-08, C-09, C-22 |
| Logging | `log_event` with allowed fields only; never prompts, images, keys, or dietary data | C-26 |
| Privacy | EXIF stripped before any call; images (**[R2]** receipts and photos) held only in SessionStore; only the preferences file is written; **[R2]** photo prompt ignores people and personal items; framing reminder in the UI | C-23, C-07, C-24, C-12, C-06 |
| Testability | Services receive `LLMClient`; tests inject `FakeLLMClient`; domain functions are pure for PBT | T-01, T-02 |
