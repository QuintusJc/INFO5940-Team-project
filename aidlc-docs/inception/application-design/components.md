# ReceiptChef - Components

**Sources**: `application-design-plan.md` answers (Q1 B, Q2 A, Q3 A, Q4 A, Q5 A, Q6 A, Q7 A, Q8 A, Q9 A, Q10 B, Q11 B, Q12 A), `requirements.md`, `stories.md`
**[R2] Revision 2 (2026-12-05)**: ingredient-photo recognition (requirements and stories Revision 2; CR-Q16: A). Component count unchanged (26 + 2 test support); C-08 renamed `IngredientExtractionService`. Changed text marked **[R2]**; new decisions D-7 to D-11 in Section 3.
**[R3] Revision 3 (2026-12-14)**: ingredient photos cut (R3-Q6 A); prototype treated as reference (team decision 2). C-08 is `ReceiptExtractionService` again; photo parts of C-03, C-06, C-07, C-12, C-13, C-15, C-23, C-26, T-01, T-02 removed. **Two Could components added**: C-27 ingredient icons and C-28 `SampleLLMClient` (26 + 2 Could + 2 test support). D-7 and D-8 reduced to receipts; D-9 and D-10 cut; D-11 updated; new D-12 to D-15. Changed text marked **[R3]**.

## 1. Package Layout (Q1: B - Layered)

```text
src/receiptchef/
+-- app.py                    # Entry point: uv run streamlit run src/receiptchef/app.py
+-- ui/                       # Layer 1: Streamlit only
|   +-- pages/
|   |   +-- onboarding.py
|   |   +-- generator.py
|   |   +-- planner.py
|   |   +-- settings.py
|   +-- widgets/
|   |   +-- ingredient_table.py
|   |   +-- preference_form.py
|   |   +-- plan_view.py
|   |   +-- followup_panel.py
|   |   +-- shopping_list_view.py
|   |   +-- notices.py
|   |   +-- ingredient_icon.py   # [R3] (Could) C-27
|   |   +-- banner.py            # [S4] app-shell banner (U1-D16)
|   |   +-- dietary_form.py      # [S4] shared by Onboarding and Settings (U1-D14)
|   |   +-- followup_section.py  # [S4] follow-up section shared by Generator and Planner (U5-D2)
|   +-- session.py            # SessionStore (Q3: A)
|   +-- plan_slot.py          # [S4] PlanSlot: separate Generator / Planner plan histories (U5-D1)
|   +-- navigation.py         # [S4] page switching (U5-D3, U5-D12)
|   +-- session_reset.py      # [S4] (Could) clears work when sample mode changes (S-D4)
+-- services/                 # Layer 2: orchestration, no Streamlit imports
|   +-- extraction_service.py # [R3] ReceiptExtractionService
|   +-- recipe_pipeline.py
|   +-- followup_service.py
|   +-- planner_service.py
|   +-- prompts.py            # Q4: A
|   +-- registry.py           # [S4] Services dataclass + make_services (U1-D13, U3-D22)
+-- domain/                   # Layer 3: models and pure functions, no I/O
|   +-- models.py
|   +-- results.py            # Result objects (Q11: B)
|   +-- requests.py           # [S4] PlanRequest (U3-D17)
|   +-- followup.py           # [S4] FollowUpContext, change sentences (U4-D1)
|   +-- ingredients.py        # merge, duplicate flags, source labels
|   +-- ingredient_art.py     # [R3] (Could) C-27 icon matching
|   +-- calories.py
|   +-- checks.py
|   +-- dietary.py
|   +-- reference_search.py
|   +-- shopping.py
+-- infra/                    # Layer 4: external I/O
    +-- config.py
    +-- llm_client.py         # LLMClient protocol + AnthropicLLMClient (Q12: A)
    +-- image_prep.py
    +-- preferences_store.py
    +-- data_loader.py
    +-- logging_setup.py
    +-- sample_llm_client.py  # [R3] (Could) C-28 SampleLLMClient
+-- assets/                   # [R3] static files restored from snapshot e797206 (D-15)
    +-- ingredient-catalog.json
    +-- ingredients/*.webp    # bundled ingredient icons (C-27)
    +-- bag.webp              # [S4] fallback icon and sample-mode placeholder image (C-27, S-D3)
    +-- kitchen.css, wordmark.woff2, kitchen-art.webp, OFL.txt   # app-shell banner (C-01, D-15)

.streamlit/
+-- config.toml               # [S4] light theme colors (U1 app shell)

data/
+-- reference_recipes.json    # about 30 dishes per cuisine
+-- dietary_terms.json        # Q8: A term list per restriction; [R3] AI-drafted, team-reviewed (R3-Q13 B)
+-- sample/journey_a.json     # [R3] (Could) recorded responses for sample mode (C-28)

tests/
+-- fakes/fake_llm_client.py  # FakeLLMClient with recorded responses
+-- strategies.py             # Hypothesis domain generators (PBT-07)
+-- test_*.py, test_uN_*.py   # [S4] flat test files, unit prefix u1-u5; integration checkpoints are here too (U2-D13, U3-D15)
+-- fixtures/receipts/ ...    # [S4] 3 Wegmans receipts + reviewed expected files (NFR-5.5 [B&T])
# [R3] fixtures/photos/ removed (NFR-5.9 cut); fixtures/receipts/ holds at least 3 receipts (NFR-5.5)

.receiptchef/preferences.json # Q10: B, created at runtime, listed in .gitignore
```

**Layer rule**: each layer may only import from layers below it. `domain/` imports nothing from the project except itself. Only `infra/llm_client.py` imports `anthropic`. Only `ui/` and `app.py` import `streamlit`.

---

## 2. Component Catalog

### Layer 1 - UI

| ID | Component | Purpose | Responsibilities | Interface | Stories |
|---|---|---|---|---|---|
| C-01 | App shell (`app.py`) | Entry point and navigation | Load settings; show setup message if API key missing (**[R3]** offering sample mode, Could); route to onboarding on first launch; register pages with `st.navigation` (Q2: A); build services once per session (**[R3]** with `SampleLLMClient` in sample mode); **[R3]** load icon catalog; banner adapted from the prototype with the dish-photo tagline removed (D-15) | Streamlit entry point | TRU-01, ONB-01, **[R3]** TRU-04 |
| C-02 | Onboarding page | First-launch explanation and dietary form | Show intro, checklist, free text (200 chars), "I have none", "Skip" | Page function | ONB-01 |
| C-03 | Generator page | Receipts to recipes | **[R3]** One upload area (Receipts, 1-3 images), extract with per-receipt progress, **(Could)** "Use the sample receipt" button and sample banner in sample mode, review table, confirm, preferences, show plan / Plan B, follow-up panel, handoff to Planner | Page function | UPL, REV, GEN, RES, PLB, FUP |
| C-04 | Planner page | Description-to-shopping-list flow | Description (500 chars), preferences, plan, follow-up panel, shopping list with "already have" | Page function | PLN, FUP |
| C-05 | Settings page | Manage preferences | View, edit, clear; notice when current plan used old preferences; **[R3] (Could)** sample-mode toggle | Page function | ONB-03, **[R3]** TRU-04 |
| C-06 | UI widgets | Reusable display and input pieces | Ingredient table (highlights, "On receipt" column, limits, Source column, raw receipt text; **[R3]** photo columns removed; review-table layout adapted from the prototype `st.data_editor`), preference form, plan view (cards, totals, labels), follow-up panel (buttons with structured inputs, chat; **[R3]** model-only actions disabled in sample mode), shopping list view (**[R3]** "To buy" / "Already have" columns adapted from the prototype grocery tickets), notices (**[R3]** framing reminder removed; sample banner added, Could), **[R3]** ingredient icon (C-27, Could) | Render functions taking domain objects | REV, GEN-01, RES, PLB, FUP, PLN, TRU-03 |
| C-07 | SessionStore | Typed access to session data (Q3: A) | Hold receipt images (in memory **[R3]**), extraction results, confirmed list, recipe preferences, current plan and plan history, conversation, planner state, **[R3]** sample-mode flag (Could); no raw `st.session_state` keys in pages | Class with typed getters / setters | UPL-03, FUP-06, FUP-08, ERR-01, **[R3]** TRU-04 |

### Layer 2 - Services

| ID | Component | Purpose | Responsibilities | Interface | Stories |
|---|---|---|---|---|---|
| C-08 | **[R3]** ReceiptExtractionService (R2 name IngredientExtractionService dropped) | Turn receipt images into one ingredient list | One vision call per receipt, sequentially (Q6: A), in upload order; receipt prompt; schema validation with one retry per image (FR-2.8); per-image status; progress callback; merge, source labels, and duplicate flags via domain | `extract(...) -> ExtractionResult` | UPL-02, UPL-03, REV-01, TRU-02 |
| C-09 | RecipePipeline | Shared generate-check-revise loop (Q5: A) | Reference lookup, prompt build, generate, calculate, check, revise (max 2), Plan B / no-safe-plan / insufficient outcomes | `run(PlanRequest) -> PipelineResult` | GEN-02, PLB-01 to 03, FUP-09, PLN-01 |
| C-10 | FollowUpService | Buttons and chat (Q7: A) | Route fixed buttons to explain-only or plan-change; chat call returns `answer` or `plan_change`; plan changes go through RecipePipeline; local computation for "what else to buy" | `handle_action(...)`, `handle_chat(...)` | FUP-01 to 09, PLB-03 |
| C-11 | PlannerService | Planner entry and handoff | Build Planner requests for RecipePipeline; build shopping list; Generator-to-Planner handoff without a new model call | `propose(...)`, `shopping_list(...)`, `from_generator(...)` | PLN-01 to 04 |
| C-12 | Prompts (`prompts.py`) | All prompt text in one place (Q4: A) | One function per prompt; user and receipt text placed in clearly delimited data sections (NFR-2.4); `receipt_extraction_prompt` (**[R3]** `photo_extraction_prompt` removed) | Pure functions returning prompt parts | GEN-02, FUP-08, TRU-03 |

### Layer 3 - Domain

| ID | Component | Purpose | Responsibilities | Interface | Stories |
|---|---|---|---|---|---|
| C-13 | Models (`models.py`) | All structured data (Pydantic v2) | Field limits (60 chars, 60 items, 200 / 500 chars) enforced by validators; **[R3]** `ExtractedItem` holds receipt fields only (D-12); **(Could)** `IconEntry`, `IconCatalog` | Pydantic classes | All |
| C-14 | Results (`results.py`) | Outcome objects (Q11: B) | `ExtractionResult`, `PipelineResult`, `FollowUpResult`, `LLMResponse`, `PreferencesLoadResult`, `PrepareResult` with status enums | Pydantic classes | ERR-01, PLB |
| C-15 | Ingredient merge (`ingredients.py`) | Combine receipts | Merge per-image items, drop non_food, flag duplicates (within and across receipts), set source labels, apply user edits, block confirmation over 60 rows (A-7). **[R3]** `resolve_unclear` removed | Pure functions | UPL-02, REV-02, REV-03 |
| C-16 | Calorie calculator (`calories.py`) | Arithmetic in Python | Per-dish and plan totals from per-ingredient estimates; reject impossible values; whole-number display | Pure functions | GEN-02, RES-01, RES-02 |
| C-17 | Constraint checker (`checks.py`) | Plan checks | Time, per-dish calories, cuisine, dish count, dietary (via C-18), unconfirmed ingredients; produce `CheckProblem` list and the "changes from request" list for Plan B | Pure functions | GEN-02, PLB-01, PLB-03 |
| C-18 | Dietary rules (`dietary.py`) | Dietary conflict detection (Q8: A) | Match ingredient names against `dietary_terms.json`; combine with model allergen tags; conflict from either source fails | Pure functions | ONB-02, PLB-03, PLN-01 |
| C-19 | Reference search (`reference_search.py`) | Pick reference dishes | Rank reference dishes by cuisine and ingredient overlap | Pure function | GEN-02 |
| C-20 | Shopping list builder (`shopping.py`) | Combined list | Combine quantities across dishes, attach model store-unit hints (Q9: A), auto-mark "already have" from confirmed list, manual marks | Pure functions | PLN-02, PLN-03, PLN-04 |
| C-27 **[R3]** | Ingredient icons (Could): `domain/ingredient_art.py` + `ui/widgets/ingredient_icon.py` | Decorative icons (FR-6.7, FR-9.11) | Pure `match_icon` (case-insensitive whole-word match on labels and aliases, longest wins, adapted from prototype `closest_name`); widget renders `<img alt="">` with the name always shown as text; generic bag icon when no match | Pure function + render function | RES-01, PLN-02 |

### Layer 4 - Infrastructure

| ID | Component | Purpose | Responsibilities | Interface | Stories |
|---|---|---|---|---|---|
| C-21 | Config (`config.py`) | Settings from environment | Load `.env`; `ANTHROPIC_API_KEY` (optional at load, reported missing), `RECEIPTCHEF_MODEL`, preferences path | `load_settings() -> Settings` | TRU-01 |
| C-22 | LLM client (`llm_client.py`) | Only place that calls Anthropic (NFR-1.4, Q12: A) | `LLMClient` protocol; `AnthropicLLMClient` with one automatic retry on API failure, 4,000 output-token cap, JSON parsing and Pydantic validation | Protocol + class | All model stories, ERR-01 |
| C-23 | Image preparation (`image_prep.py`) | Safe images | Validate type and size, resize to 1568 px, strip EXIF, keep in memory (**[R3]** adapted from prototype `prepare_image`, D-15) | `prepare_image(...) -> PrepareResult` | UPL-01, TRU-02 |
| C-24 | Preferences store (`preferences_store.py`) | Local JSON file (Q10: B) | Read / write / delete `.receiptchef/preferences.json` in the project folder; report missing or corrupt | Class | ONB-01 to 03 |
| C-25 | Data loader (`data_loader.py`) | Bundled data | Load and validate `reference_recipes.json` and `dietary_terms.json` once; **[R3] (Could)** icon catalog and sample responses | Functions | GEN-02, PLB-03 |
| C-26 | Logging setup (`logging_setup.py`) | Safe logging | Structured log events with allowed fields only (NFR-2.6; per-image item and unclear counts; never receipt text **[R3]**) | `log_event(...)` | TRU-02 |
| C-28 **[R3]** | `SampleLLMClient` (`sample_llm_client.py`, Could) | Sample mode without API calls (FR-10.5) | Implements `LLMClient`; returns recorded JSON validated into the requested schema; anything not recorded returns `unavailable`; never imports `anthropic` or test code | Class | TRU-04 |

### Test Support (outside `src/`)

| ID | Component | Purpose |
|---|---|---|
| T-01 | `FakeLLMClient` | Implements `LLMClient` with recorded responses; counts calls for "at most 3 generation calls" tests; **[R3]** receipt-extraction responses only |
| T-02 | Hypothesis strategies (`tests/strategies.py`) | Reusable domain generators (PBT-07); **[R3]** `extracted_items()` for receipt items only |

---

## 3. Design Decisions Made During This Stage

These follow from the answers but were not asked directly. Please review them.

| ID | Decision | Reason |
|---|---|---|
| D-1 | **Plan B stays within the 3-call cap.** The generation response schema lets the model return either a plan that meets the request or a best-effort plan with stated conflicts. If the plan still fails non-dietary checks after the last allowed call, the app shows that plan **as Plan B**, and the "Changes from your request" list comes from the checker's problem list, not from the model. If dietary or confirmed-ingredient checks still fail, no plan is shown (`no_safe_plan`). | Keeps FR-5.6 (max 3 calls) and FR-7.4 (never mislabeled): unmet conditions are computed by Python. Dietary problems can never become a "change" (US-PLB-03). |
| D-2 | Multipage navigation uses `st.navigation` with page files in `ui/pages/`, so the layered layout (Q1: B) works with Streamlit pages (Q2: A). | Streamlit's legacy `pages/` folder must sit next to the entry file; `st.navigation` removes that constraint. |
| D-3 | `prompts.py` sits in `services/`. | Prompts are part of orchestration, not pure domain logic. |
| D-4 | Free-text dietary restrictions ("Other restrictions") are checked by model tags only, because the term list covers checklist items only. The UI notes that free-text items are checked by AI. | Q8: A term list cannot cover arbitrary text. |
| D-5 | "What else do I need to buy?" (US-FUP-07) is computed from the current plan without a model call. | The plan already lists additional and pantry items; saves cost. |
| D-6 | The LLM client path changes from `src/receiptchef/llm_client.py` (NFR-1.4) to `src/receiptchef/infra/llm_client.py`. The single-client rule is unchanged. Added as C-13 in `technical-environment-proposed-changes.md`. | Follows Q1: B. |
| D-7 | **[R3] Reduced to receipts**: the schema's `image_kind` is `receipt` or `other`; `other` maps to `not_a_receipt` / `unreadable`; `wrong_area` and `no_food` removed. ~~**[R2]** Wrong-area and no-food detection: each extraction schema includes an `image_kind` field (`receipt`, `ingredient_photo`, or `other`) that the model fills. The service maps it to the image status: a receipt-area image classified as `ingredient_photo` (or a photo-area image classified as `receipt`) becomes `wrong_area`; a photo with no food items becomes `no_food`; `other` keeps the existing `not_a_receipt` / `unreadable` statuses.~~ | Implements FR-2.7 with no extra model call. |
| D-8 | **[R3]** `ReceiptExtractionService.extract` takes an optional `on_progress(position, total)` callback. The Generator page passes a callback that updates the progress text ("Reading receipt 2 of 3"). | FR-10.3 wording, without Streamlit imports in services. |
| D-9 | **[R3] CUT** (R3-Q6 A) ~~`ExtractedItem` keeps receipt-only fields (`raw_text`, `quantity`, `unit`) and photo-only fields (`seen_as`, `label_text`, `alternatives`) in one model, with validators that reject photo items carrying a quantity and photo items with status `non_food`. `IngredientRow` gains `source_index`, `seen_as`, `label_text`, `alternatives`, and `is_unknown_container`.~~ | ~~One merge path and one table for both sources (CR-Q16: A); FR-2.15, A-8.~~ |
| D-10 | **[R3] CUT** (R3-Q6 A) ~~`SessionStore` keeps receipt images and photos in two lists keyed by `SourceKind`, and `extract_one` takes the kind, so re-uploading "Photo 2" never replaces "Receipt 2".~~ | ~~US-UPL-03 Scenario 3 with two upload areas.~~ |
| D-11 | **[R3]** The source file stays `services/extraction_service.py`; the class is `ReceiptExtractionService` again (R3-Q6 A, U2 renamed Receipt Intake). ~~**[R2]** only the class is renamed.~~ Units file ownership is unchanged apart from the U2 rename (Units revision). | Smallest change; no file moves. |
| D-12 | **[R3]** Photo design removed (R3-Q6 A): `SourceKind`, photo fields on `ExtractedItem` and `IngredientRow`, statuses `wrong_area` / `no_food`, `photo_extraction_prompt`, `PhotoExtractionSchema`, `resolve_unclear`, `notices.photo_framing_reminder`, and kind-keyed image storage. `ExtractedItem` keeps its R2 name with receipt fields only. Unclear receipt rows are resolved in the table as in Revision 1. | Less code and fewer tests for the 2026-12-16 deadline; nothing in U3-U5 depended on the photo fields. |
| D-13 | **[R3]** Ingredient icons (C-27, Could): catalog `assets/ingredient-catalog.json` (`file`, `label`, `aliases`, as in the prototype) loaded once by the app shell and passed to widgets; `match_icon` is a pure domain function so it can be unit tested (NFR-5.4) and property tested (advisory); icons are `<img alt="">` because the ingredient name is always shown as text next to them. Owner U3 (first used in `plan_view`); U5 reuses it in `shopping_list_view`. | FR-6.7, FR-9.11; keeps `streamlit` out of domain; accessible without duplicate screen-reader text. |
| D-14 | **[R3]** Sample mode (C-28, Could): `SampleLLMClient` implements `LLMClient` and returns recorded JSON from `data/sample/journey_a.json` (the prototype's 13-item Wegmans receipt sample converted to `ReceiptExtractionSchema`, and a recorded `MealPlan` adapted from the prototype's beef and bok choy stir-fry). The real services, calorie totals, and checks run unchanged on these responses, so dietary preferences still apply (A-10). Requests with no recording return `unavailable`; the UI disables those actions in sample mode. The extraction call gets a small bundled placeholder image, so no real receipt image is bundled. `FakeLLMClient` stays test-only. | FR-10.5; reuses the normal code path so the demo shows real behavior; layering kept (infra validates against the schema type passed in, no service import). |
| D-15 | **[R3]** Prototype reference map (team decision 2, R3-Q9 A). **Adopted**: `prepare_image` -> C-23 (U2); `Receipt` / `ReceiptLine` schema -> `ReceiptExtractionSchema` starting point (U2); `st.data_editor` review table -> C-06 ingredient table (U2); "Already have / To buy" grocery tickets -> C-06 shopping list view (U5); `closest_name` -> `match_icon` (U3); ingredient icons, catalog, `bag.webp` -> `assets/` (U3); banner CSS, wordmark font (OFL), kitchen art -> app shell (U1, tagline without "dish photo"); `SAMPLE_RECEIPT` and `RECEIPT_RECIPE` -> sample data (U1 Could slot) and the Wegmans fixture's expected-ingredients JSON. **Not adopted**: `ask()` as a call path (bypasses C-22; NFR-1.4); prototype `Recipe` / `Ingredient` models (the approved `MealPlan` is richer). **Dropped**: `DishGuess`, `SAMPLE_GUESS`, `SAMPLE_PANTRY`, `SAMPLE_RECIPE`, the dish-photo tab, `prompts/dish-pixel-art.md` (out of scope, requirements Section 5). Assets come from snapshot `e797206` (branch `prototype/reference-snapshot`), because the 13 new icons are not on `main`. | Uses the useful prototype work while keeping the approved layered design and scope. |
