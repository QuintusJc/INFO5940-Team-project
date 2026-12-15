# ReceiptChef - Component Dependencies

**[R2] Revision 2 (2026-12-05)**: dependencies unchanged in shape; the extraction service is renamed, Journey A shows both upload areas (receipts only in the demo), and Journey B starts from a fridge photo (CR-CQ3: C). Changed text marked **[R2]**.

**[R3] Revision 3 (2026-12-14)**: photo intake cut. Dependencies unchanged in shape; the service is `ReceiptExtractionService` again, Journey B starts from 1 Aldi receipt, and two Could components are added: C-27 ingredient icons (UI widget + pure domain matcher + catalog loader) and C-28 `SampleLLMClient` (infrastructure, implements `LLMClient`, never imports `anthropic`). Changed text marked **[R3]**.

## 1. Layer Dependencies

```mermaid
flowchart TD
    UI["UI layer<br/>app.py, pages, widgets, SessionStore"]
    SV["Service layer<br/>extraction, pipeline, follow-up, planner, prompts"]
    DM["Domain layer<br/>models, results, pure functions"]
    IF["Infrastructure layer<br/>config, llm_client, image_prep,<br/>preferences_store, data_loader, logging"]
    API["Anthropic API<br/>HTTPS"]
    FS["Local files<br/>data/*.json, assets/, .receiptchef/preferences.json"]

    UI --> SV
    UI --> DM
    UI --> IF
    SV --> DM
    SV --> IF
    IF --> DM
    IF --> API
    IF --> FS
```

**Text alternative**: UI depends on services, domain, and infrastructure (for config, image preparation, and the preferences store). Services depend on domain and infrastructure (LLM client, data). Infrastructure depends on domain models only and talks to the Anthropic API and local files (**[R3]** including the bundled ingredient icons and catalog in `src/receiptchef/assets/` and the sample-mode data in `data/sample/`). Domain depends on nothing. There are no cycles.

**Rules**:
- `domain/` has no I/O and no imports from other project layers.
- Only `infra/llm_client.py` imports `anthropic`; only UI files import `streamlit`.
- Services depend on the `LLMClient` protocol, never on `AnthropicLLMClient` directly; `app.py` wires the real client **[R3]** or, in sample mode, `SampleLLMClient` (C-28). `SampleLLMClient` lives in `src/` and never imports test code or `anthropic`.

---

## 2. Dependency Matrix

Rows depend on columns ("X" = direct dependency).

| Component | SessionStore | Extraction | Pipeline | FollowUp | Planner | Prompts | Domain | Config | LLM client | Image prep | Prefs store | Data loader | Logging |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| App shell | X | X | X | X | X | | X | X | X | | X | X | X |
| Onboarding / Settings pages | X | | | | | | X | | | | X | | |
| Generator page | X | X | | X | X | | X | | | X | | | |
| Planner page | X | | | X | X | | X | | | | | | |
| Widgets | | | | | | | X | | | | | | |
| SessionStore | | | | | | | X | | | | | | |
| ReceiptExtractionService **[R3]** | | | | | | X | X | | X | | | | X |
| RecipePipeline | | | | | | X | X | | X | | | | X |
| FollowUpService | | | X | | | X | X | | X | | | | X |
| PlannerService | | | X | | | | X | | | | | | |
| Prompts | | | | | | | X | | | | | | |
| LLM client | | | | | | | X | X | | | | | X |
| Image prep | | | | | | | X | | | | | | |
| Prefs store | | | | | | | X | | | | | | |
| Data loader | | | | | | | X | | | | | | |
| **[R3]** SampleLLMClient (C-28, Could) | | | | | | | X | | | | | X | |
| **[R3]** Ingredient icon widget (C-27, Could) | | | | | | | X | | | | | | |

**[R3]** The app shell loads the icon catalog once through the data loader (already an App shell dependency) and passes it to the widget.

---

## 3. Communication Patterns

| Pattern | Used for |
|---|---|
| Direct synchronous calls | All component interaction (single-process Streamlit app) |
| Constructor injection | `LLMClient`, reference data, and dietary terms passed into services |
| Result objects with status enums | Service -> UI outcomes (Q11: B) |
| Session-scoped state | SessionStore wraps `st.session_state`; services are stateless |
| File I/O | Preferences store (read / write / delete); data loader (read only, once) |
| Outbound HTTPS | LLM client -> Anthropic API only |

---

## 4. Data Flows for the Journeys

### Journey A - Generator happy path

```mermaid
sequenceDiagram
    participant U as User
    participant G as Generator page
    participant IP as image_prep
    participant ES as ExtractionService
    participant RP as RecipePipeline
    participant L as LLMClient
    participant S as SessionStore

    U->>G: Upload 3 receipts
    G->>IP: prepare_image x3
    IP-->>G: PrepareResult x3
    G->>S: set_images
    U->>G: Extract ingredients
    G->>ES: extract(receipts)
    loop each image in order
        ES->>L: vision_json
        L-->>ES: LLMResponse
    end
    ES-->>G: ExtractionResult
    G->>S: set_rows
    U->>G: Edit rows and confirm
    G->>S: set_confirmed_list
    U->>G: Choose preferences
    G->>RP: run(PlanRequest generator)
    RP->>L: text_json
    L-->>RP: draft plan
    RP-->>G: PipelineResult ok
    G->>S: push_result
```

**Text alternative**: the page prepares each image, stores them, and calls the extraction service **[R3]** (receipts only), which makes one vision call per image in order. The user edits and confirms the list; the page calls the pipeline, which generates, calculates, checks, and returns an `ok` result that is stored in the session.

### Journey B - Receipt, Plan B, and a peanut allergy [R3]

**[R3] Intake (receipt version, CR-CQ4 A fallback)**: ~~Revision 2 started from one fridge photo read with the photo prompt and `resolve_unclear`~~ (cut).

```mermaid
sequenceDiagram
    participant U as User
    participant G as Generator page
    participant IP as image_prep
    participant ES as ExtractionService
    participant L as LLMClient
    participant IG as ingredients domain

    U->>G: Upload 1 Aldi receipt
    G->>IP: prepare_image
    IP-->>G: PrepareResult ok
    U->>G: Extract ingredients
    G->>ES: extract(receipts)
    ES->>L: vision_json with receipt prompt
    L-->>ES: items incl. peanuts
    ES->>IG: merge_extractions
    IG-->>ES: rows with source Receipt 1
    ES-->>G: ExtractionResult
    U->>G: Keep peanuts and confirm
    G->>IG: to_confirmed
    IG-->>G: ConfirmedIngredientList incl. peanuts
```

**Text alternative**: Omar uploads one Aldi receipt. The service reads it with the receipt prompt; the result includes peanuts bought for a roommate. He keeps them and confirms. Peanuts stay on the confirmed list; the dietary check later keeps them out of every dish.

**Plan B and chat (unchanged)**:

```mermaid
sequenceDiagram
    participant G as Generator page
    participant RP as RecipePipeline
    participant L as LLMClient
    participant CK as checks and dietary
    participant FU as FollowUpService

    G->>RP: run(3 dishes, 15 min, dietary peanuts and halal)
    RP->>L: call 1 generate
    L-->>RP: draft with peanut sauce
    RP->>CK: check_plan
    CK-->>RP: dietary and time problems
    RP->>L: call 2 revise
    L-->>RP: draft without peanuts, 3 dishes
    RP->>CK: check_plan
    CK-->>RP: time problem
    RP->>L: call 3 revise
    L-->>RP: 2 dishes, still over 15 min
    RP->>CK: check_plan
    CK-->>RP: time problem only
    RP-->>G: PipelineResult plan_b with changes from checker
    G->>FU: handle_chat("just add peanuts anyway")
    FU->>L: chat routing
    L-->>FU: declined
    FU-->>G: FollowUpResult declined
```

**Text alternative**: the first draft has peanuts and is too slow; the revision removes peanuts; the final call still exceeds the time limit, so the pipeline returns the plan as Plan B with the time change listed by the checker. The chat request to add peanuts is declined. If the model had instead returned a plan change, the pipeline's dietary check would still block it.

### Journey C - Generator to Planner

1. Generator page -> `RecipePipeline.run` -> `insufficient_ingredients` with missing list.
2. User clicks "What else do I need to buy?" -> `FollowUpService.handle_action(identify_additional)` -> `domain.shopping.additional_items` (no model call).
3. User clicks "Make a shopping list" -> `PlannerService.from_generator(result, confirmed)` -> SessionStore planner state (no model call).
4. Planner page -> `PlannerService.shopping_list(...)` -> `domain.shopping.build_shopping_list` auto-marks confirmed items.

### Journey D - Planner from scratch

1. Planner page -> `PlannerService.propose(description, preferences, dietary)` -> `RecipePipeline.run(source="planner")` -> `ok`.
2. User changes to 2 dishes -> `FollowUpService.handle_action(change_dish_count, drop_dish_index)` -> local removal, `apply_totals`, `check_plan` -> `plan_updated`.
3. Planner page -> `PlannerService.shopping_list(...)` recalculated from the updated plan.
4. User marks rice and onions -> `shopping_list(..., manual_marks={"rice", "onion"})`.

---

## 5. Story-to-Component Coverage

| Epic | Main components |
|---|---|
| ONB | C-01, C-02, C-05, C-07, C-24, C-18 |
| UPL | C-03, C-07, C-08, C-12, C-13, C-15, C-23 |
| REV | C-03, C-06, C-07, C-15 |
| GEN | C-06, C-09, C-12, C-16, C-17, C-18, C-19, C-25 |
| RES | C-06, C-16, **[R3]** C-27 (Could) |
| PLB | C-06, C-09, C-17, C-18 |
| FUP | C-06, C-07, C-10, C-09, C-20 |
| PLN | C-04, C-11, C-20, C-09, **[R3]** C-27 (Could) |
| ERR | C-22, C-07, C-06 |
| TRU | C-01, C-21, C-23, C-26, C-06, C-12, **[R3]** C-28 (Could, US-TRU-04) |

All **[R3]** 34 active stories map to at least one component (2 cut stories no longer counted).
