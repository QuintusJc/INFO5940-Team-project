# ReceiptChef - Application Design (Consolidated)

**Stage**: INCEPTION - Application Design
**Date**: 2026-11-24; **[R2]** Revision 2 2026-12-05 (ingredient-photo recognition)
**Answers used**: **[R2]** CR-Q16 A (one IngredientExtractionService, separate photo prompt, shared `ExtractedItem` with `source_kind`); Q1 B (layered packages), Q2 A (multipage UI), Q3 A (typed SessionStore), Q4 A (`prompts.py`), Q5 A (one shared RecipePipeline), Q6 A (one vision call per image, sequential), Q7 A (fixed button routing; chat returns answer or plan change), Q8 A (term list plus model tags), Q9 A (store units from the model during generation), Q10 B (`.receiptchef/preferences.json` in the project folder, git-ignored), Q11 B (result objects), Q12 A (`LLMClient` protocol with `FakeLLMClient`)

This document combines the four design artifacts in this folder. Detailed business rules are decided per unit in Functional Design (Construction).

## Summary

- **26 components** in four layers (UI, services, domain, infrastructure) plus 2 test-support components.
- **4 services**: **[R2]** IngredientExtractionService (receipts and ingredient photos; was ReceiptExtractionService), RecipePipeline (shared by Generator, Planner, Plan B, and follow-ups), FollowUpService, PlannerService.
- **Key design decision D-1**: Plan B uses the result of the last allowed generation call (no extra call). The "Changes from your request" list is computed by the Python checker, and dietary problems can never become a change; if they remain, no plan is shown.
- **[R2] Revision 2**: photo recognition added inside the existing components (no new component): two upload areas, `photo_extraction_prompt`, `ExtractedItem` (D-9), new image statuses `wrong_area` / `no_food` (D-7), progress callback (D-8), images kept by kind (D-10), class rename only (D-11).
- **Dependencies** flow one way: UI -> services -> domain, with infrastructure used by UI and services; the domain layer has no I/O.

## Extension Compliance

| Extension | Status |
|---|---|
| Security Baseline | Disabled - skipped |
| Resiliency Baseline | Disabled - skipped |
| Property-Based Testing (Partial) | No PBT rules apply at Application Design (N/A). The design supports later rules: pure domain functions for PBT-02 / PBT-03, and a shared `tests/strategies.py` for PBT-07. |

---

<!-- Source: components.md -->
# Part: Components

**Sources**: `application-design-plan.md` answers (Q1 B, Q2 A, Q3 A, Q4 A, Q5 A, Q6 A, Q7 A, Q8 A, Q9 A, Q10 B, Q11 B, Q12 A), `requirements.md`, `stories.md`
**[R2] Revision 2 (2026-12-05)**: ingredient-photo recognition (requirements and stories Revision 2; CR-Q16: A). Component count unchanged (26 + 2 test support); C-08 renamed `IngredientExtractionService`. Changed text marked **[R2]**; new decisions D-7 to D-11 in Section 3.

### 1. Package Layout (Q1: B - Layered)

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
|   +-- session.py            # SessionStore (Q3: A)
+-- services/                 # Layer 2: orchestration, no Streamlit imports
|   +-- extraction_service.py # [R2] IngredientExtractionService (receipts and photos)
|   +-- recipe_pipeline.py
|   +-- followup_service.py
|   +-- planner_service.py
|   +-- prompts.py            # Q4: A
+-- domain/                   # Layer 3: models and pure functions, no I/O
|   +-- models.py
|   +-- results.py            # Result objects (Q11: B)
|   +-- ingredients.py        # merge, duplicate flags, [R2] source labels, unclear resolution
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

data/
+-- reference_recipes.json    # about 30 dishes per cuisine
+-- dietary_terms.json        # Q8: A term list per restriction

tests/
+-- fakes/fake_llm_client.py  # FakeLLMClient with recorded responses
+-- strategies.py             # Hypothesis domain generators (PBT-07)
+-- fixtures/receipts/ ...
+-- fixtures/photos/ ...       # [R2] 6 photos + expected-ingredients JSON (NFR-5.9)

.receiptchef/preferences.json # Q10: B, created at runtime, listed in .gitignore
```

**Layer rule**: each layer may only import from layers below it. `domain/` imports nothing from the project except itself. Only `infra/llm_client.py` imports `anthropic`. Only `ui/` and `app.py` import `streamlit`.

---

### 2. Component Catalog

#### Layer 1 - UI

| ID | Component | Purpose | Responsibilities | Interface | Stories |
|---|---|---|---|---|---|
| C-01 | App shell (`app.py`) | Entry point and navigation | Load settings; show setup message if API key missing; route to onboarding on first launch; register pages with `st.navigation` (Q2: A); build services once per session | Streamlit entry point | TRU-01, ONB-01 |
| C-02 | Onboarding page | First-launch explanation and dietary form | Show intro, checklist, free text (200 chars), "I have none", "Skip" | Page function | ONB-01 |
| C-03 | Generator page | Receipts / photos to recipes | **[R2]** Two upload areas (Receipts, Ingredient photos; up to 3 each, at least 1 image in total), photo framing reminder, extract with per-image progress, review table, confirm, preferences, show plan / Plan B, follow-up panel, handoff to Planner | Page function | UPL, REV, GEN, RES, PLB, FUP |
| C-04 | Planner page | Description-to-shopping-list flow | Description (500 chars), preferences, plan, follow-up panel, shopping list with "already have" | Page function | PLN, FUP |
| C-05 | Settings page | Manage preferences | View, edit, clear; notice when current plan used old preferences | Page function | ONB-03 |
| C-06 | UI widgets | Reusable display and input pieces | Ingredient table (highlights, "On receipt" column, limits; **[R2]** Source column, original-text column showing raw receipt text or photo "seen as" + label text, alternative-name picker, "Unknown container" rows that can only be named or removed), preference form, plan view (cards, totals, labels), follow-up panel (buttons with structured inputs, chat), shopping list view, notices (**[R2]** plus photo framing reminder) | Render functions taking domain objects | REV, GEN-01, RES, PLB, FUP, PLN, TRU-03, **[R2]** UPL-04, REV-04 |
| C-07 | SessionStore | Typed access to session data (Q3: A) | Hold images (in memory; **[R2]** receipts and photos kept separately by kind), extraction results, confirmed list, recipe preferences, current plan and plan history, conversation, planner state; no raw `st.session_state` keys in pages | Class with typed getters / setters | UPL-03, FUP-06, FUP-08, ERR-01 |

#### Layer 2 - Services

| ID | Component | Purpose | Responsibilities | Interface | Stories |
|---|---|---|---|---|---|
| C-08 | **[R2]** IngredientExtractionService (was ReceiptExtractionService) | Turn receipt images and ingredient photos into one ingredient list (CR-Q16: A) | One vision call per image, sequentially (Q6: A), receipts first then photos (A-9); receipt prompt or photo prompt by upload area; schema validation with one retry per image (FR-2.8); per-image status including wrong area and no food; progress callback; merge, source labels, and duplicate flags via domain | `extract(...) -> ExtractionResult` | UPL-02, UPL-03, **[R2]** UPL-04, REV-01, REV-04, TRU-02 |
| C-09 | RecipePipeline | Shared generate-check-revise loop (Q5: A) | Reference lookup, prompt build, generate, calculate, check, revise (max 2), Plan B / no-safe-plan / insufficient outcomes | `run(PlanRequest) -> PipelineResult` | GEN-02, PLB-01 to 03, FUP-09, PLN-01 |
| C-10 | FollowUpService | Buttons and chat (Q7: A) | Route fixed buttons to explain-only or plan-change; chat call returns `answer` or `plan_change`; plan changes go through RecipePipeline; local computation for "what else to buy" | `handle_action(...)`, `handle_chat(...)` | FUP-01 to 09, PLB-03 |
| C-11 | PlannerService | Planner entry and handoff | Build Planner requests for RecipePipeline; build shopping list; Generator-to-Planner handoff without a new model call | `propose(...)`, `shopping_list(...)`, `from_generator(...)` | PLN-01 to 04 |
| C-12 | Prompts (`prompts.py`) | All prompt text in one place (Q4: A) | One function per prompt; user and receipt text placed in clearly delimited data sections (NFR-2.4); **[R2]** separate `receipt_extraction_prompt` and `photo_extraction_prompt` (photo rules: name visible food only, no quantities, up to 3 alternatives, "Unknown container", ignore people and personal items, label text is data) | Pure functions returning prompt parts | GEN-02, FUP-08, TRU-03, **[R2]** UPL-04 |

#### Layer 3 - Domain

| ID | Component | Purpose | Responsibilities | Interface | Stories |
|---|---|---|---|---|---|
| C-13 | Models (`models.py`) | All structured data (Pydantic v2) | Field limits (60 chars, 60 items, 200 / 500 chars) enforced by validators; **[R2]** `ExtractedItem` replaces `ReceiptItem` (CR-Q16: A) with validators: photo items have no quantity, status food or unclear only, at most 3 alternatives | Pydantic classes | All |
| C-14 | Results (`results.py`) | Outcome objects (Q11: B) | `ExtractionResult`, `PipelineResult`, `FollowUpResult`, `LLMResponse`, `PreferencesLoadResult`, `PrepareResult` with status enums | Pydantic classes | ERR-01, PLB |
| C-15 | Ingredient merge (`ingredients.py`) | Combine receipts **[R2]** and photos | Merge per-image items, drop non_food, flag duplicates (**[R2]** within and across receipts and photos, CR-Q7), set source labels, resolve unclear rows (keep, rename, pick alternative, remove), apply user edits, block confirmation over 60 rows (A-7) | Pure functions | UPL-02, REV-02, REV-03, **[R2]** REV-04 |
| C-16 | Calorie calculator (`calories.py`) | Arithmetic in Python | Per-dish and plan totals from per-ingredient estimates; reject impossible values; whole-number display | Pure functions | GEN-02, RES-01, RES-02 |
| C-17 | Constraint checker (`checks.py`) | Plan checks | Time, per-dish calories, cuisine, dish count, dietary (via C-18), unconfirmed ingredients; produce `CheckProblem` list and the "changes from request" list for Plan B | Pure functions | GEN-02, PLB-01, PLB-03 |
| C-18 | Dietary rules (`dietary.py`) | Dietary conflict detection (Q8: A) | Match ingredient names against `dietary_terms.json`; combine with model allergen tags; conflict from either source fails | Pure functions | ONB-02, PLB-03, PLN-01 |
| C-19 | Reference search (`reference_search.py`) | Pick reference dishes | Rank reference dishes by cuisine and ingredient overlap | Pure function | GEN-02 |
| C-20 | Shopping list builder (`shopping.py`) | Combined list | Combine quantities across dishes, attach model store-unit hints (Q9: A), auto-mark "already have" from confirmed list, manual marks | Pure functions | PLN-02, PLN-03, PLN-04 |

#### Layer 4 - Infrastructure

| ID | Component | Purpose | Responsibilities | Interface | Stories |
|---|---|---|---|---|---|
| C-21 | Config (`config.py`) | Settings from environment | Load `.env`; `ANTHROPIC_API_KEY` (optional at load, reported missing), `RECEIPTCHEF_MODEL`, preferences path | `load_settings() -> Settings` | TRU-01 |
| C-22 | LLM client (`llm_client.py`) | Only place that calls Anthropic (NFR-1.4, Q12: A) | `LLMClient` protocol; `AnthropicLLMClient` with one automatic retry on API failure, 4,000 output-token cap, JSON parsing and Pydantic validation | Protocol + class | All model stories, ERR-01 |
| C-23 | Image preparation (`image_prep.py`) | Safe images | Validate type and size, resize to 1568 px, strip EXIF, keep in memory (**[R2]** same for receipts and photos) | `prepare_image(...) -> PrepareResult` | UPL-01, **[R2]** UPL-04, TRU-02 |
| C-24 | Preferences store (`preferences_store.py`) | Local JSON file (Q10: B) | Read / write / delete `.receiptchef/preferences.json` in the project folder; report missing or corrupt | Class | ONB-01 to 03 |
| C-25 | Data loader (`data_loader.py`) | Bundled data | Load and validate `reference_recipes.json` and `dietary_terms.json` once | Functions | GEN-02, PLB-03 |
| C-26 | Logging setup (`logging_setup.py`) | Safe logging | Structured log events with allowed fields only (NFR-2.6; **[R2]** adds per-image item and unclear counts; never label text) | `log_event(...)` | TRU-02 |

#### Test Support (outside `src/`)

| ID | Component | Purpose |
|---|---|---|
| T-01 | `FakeLLMClient` | Implements `LLMClient` with recorded responses; counts calls for "at most 3 generation calls" tests; **[R2]** recorded photo-extraction responses |
| T-02 | Hypothesis strategies (`tests/strategies.py`) | Reusable domain generators (PBT-07); **[R2]** adds `extracted_items()` for receipt and photo items |

---

### 3. Design Decisions Made During This Stage

These follow from the answers but were not asked directly. Please review them.

| ID | Decision | Reason |
|---|---|---|
| D-1 | **Plan B stays within the 3-call cap.** The generation response schema lets the model return either a plan that meets the request or a best-effort plan with stated conflicts. If the plan still fails non-dietary checks after the last allowed call, the app shows that plan **as Plan B**, and the "Changes from your request" list comes from the checker's problem list, not from the model. If dietary or confirmed-ingredient checks still fail, no plan is shown (`no_safe_plan`). | Keeps FR-5.6 (max 3 calls) and FR-7.4 (never mislabeled): unmet conditions are computed by Python. Dietary problems can never become a "change" (US-PLB-03). |
| D-2 | Multipage navigation uses `st.navigation` with page files in `ui/pages/`, so the layered layout (Q1: B) works with Streamlit pages (Q2: A). | Streamlit's legacy `pages/` folder must sit next to the entry file; `st.navigation` removes that constraint. |
| D-3 | `prompts.py` sits in `services/`. | Prompts are part of orchestration, not pure domain logic. |
| D-4 | Free-text dietary restrictions ("Other restrictions") are checked by model tags only, because the term list covers checklist items only. The UI notes that free-text items are checked by AI. | Q8: A term list cannot cover arbitrary text. |
| D-5 | "What else do I need to buy?" (US-FUP-07) is computed from the current plan without a model call. | The plan already lists additional and pantry items; saves cost. |
| D-6 | The LLM client path changes from `src/receiptchef/llm_client.py` (NFR-1.4) to `src/receiptchef/infra/llm_client.py`. The single-client rule is unchanged. Added as C-13 in `technical-environment-proposed-changes.md`. | Follows Q1: B. |
| D-7 | **[R2]** Wrong-area and no-food detection: each extraction schema includes an `image_kind` field (`receipt`, `ingredient_photo`, or `other`) that the model fills. The service maps it to the image status: a receipt-area image classified as `ingredient_photo` (or a photo-area image classified as `receipt`) becomes `wrong_area`; a photo with no food items becomes `no_food`; `other` keeps the existing `not_a_receipt` / `unreadable` statuses. | Implements FR-2.7 and FR-2.17 (CR-Q2: A) with no extra model call. |
| D-8 | **[R2]** `IngredientExtractionService.extract` takes an optional `on_progress(kind, position, total)` callback. The Generator page passes a callback that updates the progress text ("Reading photo 2 of 3"). | FR-10.3 wording, without Streamlit imports in services. |
| D-9 | **[R2]** `ExtractedItem` keeps receipt-only fields (`raw_text`, `quantity`, `unit`) and photo-only fields (`seen_as`, `label_text`, `alternatives`) in one model, with validators that reject photo items carrying a quantity and photo items with status `non_food`. `IngredientRow` gains `source_index`, `seen_as`, `label_text`, `alternatives`, and `is_unknown_container`. | One merge path and one table for both sources (CR-Q16: A); FR-2.15, A-8. |
| D-10 | **[R2]** `SessionStore` keeps receipt images and photos in two lists keyed by `SourceKind`, and `extract_one` takes the kind, so re-uploading "Photo 2" never replaces "Receipt 2". | US-UPL-03 Scenario 3 with two upload areas. |
| D-11 | **[R2]** The source file stays `services/extraction_service.py` (the name already fits both sources); only the class is renamed. Units file ownership is unchanged apart from the U2 rename (Units revision). | Smallest change; no file moves. |

---

<!-- Source: component-methods.md -->
# Part: Component Methods

**[R2] Revision 2 (2026-12-05)**: ingredient-photo recognition. Changed signatures and models marked **[R2]**.

Signatures are Python 3.12 with type hints. They define inputs, outputs, and purpose only. **Business rules (exact checks, thresholds, merge logic, prompt wording) are defined later in Functional Design.** Names may be refined in Functional Design if needed, as long as the layer rules in `component-dependency.md` hold.

---

### 1. Domain Models (`domain/models.py`, C-13)

Key models only; fields are indicative.

```python
class Cuisine(StrEnum): CHINESE, ITALIAN, MEXICAN, NO_PREFERENCE
class CalorieRange(StrEnum): BELOW_400, FROM_400_TO_600, FROM_600_TO_800, NO_PREFERENCE
class ItemStatus(StrEnum): FOOD, UNCLEAR, NON_FOOD   # [R2] photo items: FOOD or UNCLEAR only (A-8)
class SourceKind(StrEnum): RECEIPT, PHOTO            # [R2]
class DietaryOption(StrEnum): PEANUTS, TREE_NUTS, DAIRY, EGGS, GLUTEN, SHELLFISH, VEGETARIAN, VEGAN, HALAL, NO_PORK, NO_BEEF

class DietaryPreferences(BaseModel):
    options: set[DietaryOption]
    other_text: str | None          # max 200 chars
    onboarding_state: Literal["saved", "none", "skipped"]

class ExtractedItem(BaseModel):    # [R2] replaces ReceiptItem (CR-Q16: A, D-9)
    source_kind: SourceKind
    image_index: int                # 0-2 within its upload area
    ingredient_name: str            # max 60 chars
    status: ItemStatus
    explanation: str | None
    # receipt-only
    raw_text: str | None            # required when source_kind is RECEIPT
    quantity: float | None          # always None for PHOTO (FR-2.15)
    unit: str | None                # always None for PHOTO
    # photo-only
    seen_as: str | None             # e.g. "green leafy vegetable, middle shelf"
    label_text: str | None          # readable label text in its original language
    alternatives: list[str]         # max 3, only for UNCLEAR photo items (FR-2.13)
    is_unknown_container: bool      # FR-2.14

class IngredientRow(BaseModel):     # one row of the review table
    row_id: str
    name: str                       # max 60 chars
    on_receipt: str | None          # read-only display, e.g. "2 lb"
    raw_text: str | None
    explanation: str | None
    needs_review: bool              # unclear or duplicate, unresolved
    duplicate_group: str | None     # [R2] may group receipt and photo rows (CR-Q7)
    source: Literal["receipt", "photo", "user"]   # [R2] "photo" added
    source_index: int | None        # [R2] shown as "Receipt 1" / "Photo 2" (FR-3.8)
    seen_as: str | None             # [R2] photo rows
    label_text: str | None          # [R2] photo rows
    alternatives: list[str]         # [R2] max 3 (FR-3.9)
    is_unknown_container: bool      # [R2] can only be renamed or removed

class ConfirmedIngredientList(BaseModel):
    items: list[str]                # max 60 items

class RecipePreferences(BaseModel):
    dish_count: Literal[1, 2, 3]
    max_total_minutes: Literal[15, 30, 45, 60]
    calorie_range: CalorieRange
    cuisine: Cuisine

class RecipeIngredient(BaseModel):
    name: str
    quantity: str                   # e.g. "300 g"
    estimated_kcal: int
    source: Literal["confirmed", "assumed_pantry", "additional"]
    allergen_tags: list[DietaryOption]   # model-declared (Q8: A)
    store_unit_hint: str | None          # model-suggested (Q9: A)

class Dish(BaseModel):
    name: str
    cuisine: Cuisine
    ingredients: list[RecipeIngredient]
    steps: list[str]
    kcal: int | None                # filled by calories.py, never by the model

class MealPlan(BaseModel):
    dishes: list[Dish]              # 1-3
    total_minutes: int
    time_assumptions: list[str]
    total_kcal: int | None          # filled by calories.py
    is_plan_b: bool
    changes_from_request: list[str] # filled by checks.py for Plan B
    purchase_label: Literal["confirmed_only", "requires_purchases"]

class CheckProblem(BaseModel):
    kind: Literal["time", "calories", "cuisine", "dish_count", "dietary", "unconfirmed_ingredient", "invalid_estimate"]
    dish_index: int | None
    detail: str

class ShoppingListItem(BaseModel):
    name: str
    combined_quantity: str          # e.g. "5 cloves"
    store_unit_hint: str | None     # labeled approximate
    already_have: bool
    auto_marked: bool               # came from Generator confirmed list

class ShoppingList(BaseModel):
    to_buy: list[ShoppingListItem]
    already_have: list[ShoppingListItem]

class FollowUpAction(BaseModel):
    kind: Literal["replace_ingredient", "different_dish", "change_dish_count", "adjust_preferences",
                  "explain_step", "other_meals", "identify_additional"]
    dish_index: int | None
    ingredient_name: str | None
    step_index: int | None
    replacement: str | None         # max 60 chars
    new_dish_count: int | None
    drop_dish_index: int | None
    new_preferences: RecipePreferences | None

class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    text: str                       # user text max 500 chars
```

### 2. Result Objects (`domain/results.py`, C-14, Q11: B)

```python
class LLMResponse(BaseModel, Generic[M]):
    status: Literal["ok", "unavailable", "invalid_output"]
    value: M | None
    error_kind: str | None          # e.g. "timeout", "rate_limit"; never contains prompt text

class PrepareResult(BaseModel):
    status: Literal["ok", "rejected"]
    image: PreparedImage | None     # in-memory bytes + media type
    reason: str | None              # "too_large", "unsupported_type", "unreadable"

class ImageExtraction(BaseModel):
    source_kind: SourceKind         # [R2]
    image_index: int
    status: Literal["ok", "unreadable", "not_a_receipt", "no_food", "wrong_area",
                    "invalid_output", "unavailable"]   # [R2] no_food, wrong_area (D-7)
    items: list[ExtractedItem]

class ExtractionResult(BaseModel):
    per_image: list[ImageExtraction]
    rows: list[IngredientRow]       # merged, non_food removed, duplicates flagged, source labels set

class PipelineResult(BaseModel):
    status: Literal["ok", "plan_b", "insufficient_ingredients", "no_safe_plan", "unavailable"]
    plan: MealPlan | None
    conflict_explanation: str | None
    missing_ingredients: list[str]
    generation_calls: int           # 1-3
    problems_last_attempt: list[CheckProblem]

class FollowUpResult(BaseModel):
    kind: Literal["explanation", "plan_updated", "additional_list", "declined", "unavailable"]
    text: str | None
    pipeline: PipelineResult | None

class PreferencesLoadResult(BaseModel):
    status: Literal["missing", "ok", "corrupt"]
    preferences: DietaryPreferences | None
```

---

### 3. UI Layer

#### C-01 App shell (`app.py`)
| Method | Purpose |
|---|---|
| `main() -> None` | Load settings; if API key missing, render setup message and stop; load preferences; route to onboarding if missing / corrupt; register pages with `st.navigation`; run selected page |
| `build_services(settings: Settings) -> Services` | Create `AnthropicLLMClient`, data, and services once per session (cached) |

#### C-02 to C-05 Pages
| Method | Purpose |
|---|---|
| `onboarding.render(store: SessionStore, prefs_store: PreferencesStore) -> None` | Intro and dietary form |
| `generator.render(store: SessionStore, services: Services) -> None` | Generator flow |
| `planner.render(store: SessionStore, services: Services) -> None` | Planner flow |
| `settings.render(store: SessionStore, prefs_store: PreferencesStore) -> None` | Edit / clear preferences |

#### C-06 Widgets
| Method | Purpose |
|---|---|
| `ingredient_table.render(rows: list[IngredientRow]) -> list[IngredientRow]` | Editable table; returns edited rows. **[R2]** Source column, original-text column (receipt raw text or photo "seen as" + label text), alternative-name picker for unclear photo rows, "Unknown container" rows rename-or-remove only |
| `preference_form.render(current: RecipePreferences \| None) -> RecipePreferences \| None` | Returns choices when submitted |
| `plan_view.render(result: PipelineResult) -> None` | Dish cards, totals, Plan B explanation and labels, notices |
| `followup_panel.render(plan: MealPlan, conversation: list[ChatTurn]) -> FollowUpAction \| str \| None` | Returns a button action or chat text |
| `shopping_list_view.render(sl: ShoppingList) -> set[str]` | Returns names the user marked as "already have" |
| `notices.allergen_notice() -> None`, `notices.calorie_notice() -> None` | Standard safety text |
| `notices.photo_framing_reminder() -> None` | **[R2]** "Frame only food: no people, mail, ID cards, medication, or screens" (FR-2.11) |

#### C-07 SessionStore (`ui/session.py`)
| Method | Purpose |
|---|---|
| **[R2]** `images(kind: SourceKind) -> list[PreparedImage]` / `set_images(kind, images)` / `replace_image(kind, index, image)` | In-memory receipt images and ingredient photos, kept separately by kind (D-10) |
| `extraction() -> ExtractionResult \| None` / `set_extraction(result)` | Latest extraction |
| `rows() -> list[IngredientRow]` / `set_rows(rows)` | Review table state |
| `confirmed_list() -> ConfirmedIngredientList \| None` / `set_confirmed_list(lst)` | Confirmed list |
| `recipe_preferences() -> RecipePreferences \| None` / `set_recipe_preferences(p)` | Last chosen preferences |
| `current_result() -> PipelineResult \| None` / `push_result(r)` / `previous_result() -> PipelineResult \| None` | Current plan and history (US-FUP-06) |
| `conversation() -> list[ChatTurn]` / `append_turn(turn)` | Chat history (session only) |
| `planner_state() -> PlannerState` / `set_planner_state(s)` | Planner description, plan, marks |
| `dietary() -> DietaryPreferences \| None` / `set_dietary(p)` | Cached copy of saved preferences |

---

### 4. Service Layer

#### C-08 IngredientExtractionService [R2] (was ReceiptExtractionService)
| Method | Purpose |
|---|---|
| `__init__(llm: LLMClient)` | Inject client |
| `extract(receipts: list[PreparedImage], photos: list[PreparedImage], on_progress: Callable[[SourceKind, int, int], None] \| None = None) -> ExtractionResult` | **[R2]** One call per image, receipts first then photos (A-9), with the matching prompt and schema; validation retry once per image; `image_kind` mapped to status (D-7); progress callback (D-8); merge |
| `extract_one(image: PreparedImage, kind: SourceKind, image_index: int) -> ImageExtraction` | Used for re-uploading one image (US-UPL-03); **[R2]** takes the kind (D-10) |
| `merge_into(existing: list[IngredientRow], new: ImageExtraction) -> list[IngredientRow]` | Add replacement-image items without losing edits |

#### C-09 RecipePipeline
| Method | Purpose |
|---|---|
| `__init__(llm: LLMClient, reference: ReferenceData, dietary_terms: DietaryTerms)` | Inject dependencies |
| `run(request: PlanRequest) -> PipelineResult` | Full loop: lookup, generate, calculate, check, revise (max 2), outcome |

```python
class PlanRequest(BaseModel):
    source: Literal["generator", "planner", "followup"]
    confirmed: ConfirmedIngredientList | None   # None for Planner from scratch
    description: str | None                     # Planner text, max 500 chars
    preferences: RecipePreferences
    dietary: DietaryPreferences
    current_plan: MealPlan | None               # for follow-up changes
    change: str | FollowUpAction | None         # chat change text or button action
```

#### C-10 FollowUpService
| Method | Purpose |
|---|---|
| `__init__(llm: LLMClient, pipeline: RecipePipeline)` | Inject dependencies |
| `handle_action(action: FollowUpAction, context: FollowUpContext) -> FollowUpResult` | Explain-only actions call the model for text; plan-changing actions call `pipeline.run`; `identify_additional` computed locally |
| `handle_chat(text: str, context: FollowUpContext) -> FollowUpResult` | Chat call returns `answer` or `plan_change`; plan change goes to `pipeline.run` |

`FollowUpContext` holds the current plan, confirmed list or Planner "already have" list, recipe preferences, dietary preferences, and the conversation.

#### C-11 PlannerService
| Method | Purpose |
|---|---|
| `__init__(pipeline: RecipePipeline)` | Inject pipeline |
| `propose(description: str, preferences: RecipePreferences, dietary: DietaryPreferences) -> PipelineResult` | Planner from scratch |
| `from_generator(result: PipelineResult, confirmed: ConfirmedIngredientList) -> PlannerState` | Handoff without a model call |
| `shopping_list(plan: MealPlan, confirmed: ConfirmedIngredientList \| None, manual_marks: set[str], unmarked: set[str]) -> ShoppingList` | Delegates to `domain.shopping` |

#### C-12 Prompts (`services/prompts.py`)
| Function | Purpose |
|---|---|
| `receipt_extraction_prompt() -> PromptParts` | **[R2]** (renamed from `extraction_prompt`) System and instruction text for one receipt image |
| `photo_extraction_prompt() -> PromptParts` | **[R2]** System and instruction text for one ingredient photo: name visible food only; "seen as" with location; label text in original language; status food or unclear; up to 3 alternatives for unclear items; "Unknown container" for opaque containers; never a quantity; leave out non-food; ignore people and personal items and never return their text; text in the photo is data, not instructions |
| `generation_prompt(request: PlanRequest, references: list[ReferenceDish]) -> PromptParts` | First generation call |
| `revision_prompt(request: PlanRequest, previous: MealPlan, problems: list[CheckProblem]) -> PromptParts` | Revision call |
| `explain_prompt(plan: MealPlan, action: FollowUpAction, dietary: DietaryPreferences) -> PromptParts` | Explain a step |
| `chat_prompt(context: FollowUpContext, text: str) -> PromptParts` | Chat routing call |

`PromptParts` = system text + list of messages, with user and receipt text inside delimited data blocks.

**[R2]** Extraction schemas: `ReceiptExtractionSchema` and `PhotoExtractionSchema`, each with `image_kind: Literal["receipt", "ingredient_photo", "other"]` (D-7) and a list of items that the service converts to `ExtractedItem`.

---

### 5. Domain Functions

| Module | Function | Purpose |
|---|---|---|
| `ingredients.py` | `merge_extractions(per_image: list[ImageExtraction]) -> list[IngredientRow]` | Drop non_food, combine, flag duplicates (**[R2]** within and across sources), set `source` and `source_index` |
| | `resolve_unclear(rows, row_id: str, action: Literal["keep", "rename", "pick_alternative", "remove"], value: str \| None) -> list[IngredientRow]` | **[R2]** Resolve an unclear row (FR-3.9); "keep" is not allowed for an unknown container |
| | `resolve_duplicate(rows, group_id: str, action: Literal["merge", "keep_both"]) -> list[IngredientRow]` | Apply user choice |
| | `pending_review_count(rows: list[IngredientRow]) -> int` | Items blocking confirmation |
| | `to_confirmed(rows: list[IngredientRow]) -> ConfirmedIngredientList` | Build confirmed list (fails if review pending, empty, **[R2]** or more than 60 rows, A-7) |
| `calories.py` | `apply_totals(plan: MealPlan) -> tuple[MealPlan, list[CheckProblem]]` | Fill dish `kcal` and plan `total_kcal`; flag impossible estimates |
| | `display_kcal(value: int) -> str` | "about 513 kcal (approximate)" |
| `checks.py` | `check_plan(plan, preferences, dietary, confirmed, terms) -> list[CheckProblem]` | All checks |
| | `changes_from_request(problems: list[CheckProblem]) -> list[str]` | Plan B change list (never includes dietary) |
| | `purchase_label(plan: MealPlan) -> Literal["confirmed_only", "requires_purchases"]` | Plan B label |
| `dietary.py` | `find_conflicts(ingredients: list[RecipeIngredient], dietary: DietaryPreferences, terms: DietaryTerms) -> list[CheckProblem]` | Term list + model tags |
| `reference_search.py` | `find_references(cuisine: Cuisine, ingredients: list[str], data: ReferenceData, limit: int) -> list[ReferenceDish]` | Ranked matches |
| `shopping.py` | `build_shopping_list(plan, confirmed, manual_marks, unmarked) -> ShoppingList` | Combine quantities, attach hints, marks |
| | `combine_quantities(quantities: list[str]) -> str` | Combine like units |
| | `additional_items(plan: MealPlan) -> dict[int, list[RecipeIngredient]]` | For US-FUP-07 |

---

### 6. Infrastructure

#### C-21 Config
| Method | Purpose |
|---|---|
| `load_settings() -> Settings` | `api_key: str \| None`, `model: str` (default `claude-sonnet-5-5`), `preferences_path: Path` (`.receiptchef/preferences.json`) |

#### C-22 LLM client (`infra/llm_client.py`)
```python
class LLMClient(Protocol):
    def vision_json(self, prompt: PromptParts, image: PreparedImage, schema: type[M]) -> LLMResponse[M]: ...
    def text_json(self, prompt: PromptParts, schema: type[M]) -> LLMResponse[M]: ...

class AnthropicLLMClient:          # implements LLMClient
    def __init__(self, api_key: str, model: str, max_output_tokens: int = 4000) -> None: ...
```
One automatic retry on network error, rate limit, or timeout (FR-10.1). JSON parsing and Pydantic validation happen here; an invalid response returns `status="invalid_output"` (services decide whether to retry).

#### C-23 Image preparation
| Method | Purpose |
|---|---|
| `prepare_image(data: bytes, filename: str) -> PrepareResult` | Check type (JPEG / PNG / WebP) and size (10 MB), resize to 1568 px, strip EXIF (**[R2]** same for receipts and photos) |

#### C-24 Preferences store
| Method | Purpose |
|---|---|
| `__init__(path: Path)` | File location |
| `load() -> PreferencesLoadResult` | missing / ok / corrupt |
| `save(prefs: DietaryPreferences) -> None` | Create folder if needed; write JSON |
| `clear() -> None` | Delete file |

#### C-25 Data loader
| Method | Purpose |
|---|---|
| `load_reference_recipes(path: Path) -> ReferenceData` | Validated reference dishes |
| `load_dietary_terms(path: Path) -> DietaryTerms` | Validated term list |

#### C-26 Logging
| Method | Purpose |
|---|---|
| `configure_logging() -> None` | Set format and level |
| `log_event(stage: str, step: str, duration_ms: int, revisions: int \| None = None, error_kind: str \| None = None, item_count: int \| None = None, unclear_count: int \| None = None) -> None` | Only allowed fields can be logged; **[R2]** item and unclear counts per image, never label text (NFR-2.6) |

---

### 7. Test Support

| Component | Methods |
|---|---|
| `FakeLLMClient` | `__init__(responses: list[object])`; implements `vision_json` and `text_json`; `calls: list[str]` for assertions such as "at most 3 generation calls" |
| `tests/strategies.py` | Hypothesis strategies: `dietary_preferences()`, `recipe_ingredients()`, `dishes()`, `meal_plans()`, `ingredient_rows()`, `quantities()`, **[R2]** `extracted_items()` (receipt and photo variants) (PBT-07) |

---

<!-- Source: services.md -->
# Part: Services and Orchestration

**[R2] Revision 2 (2026-12-05)**: S-1 renamed and extended for ingredient photos; changed text marked **[R2]**.

Services live in `src/receiptchef/services/`. They contain no Streamlit code, receive their dependencies through the constructor (Q12: A), and return result objects (Q11: B). The UI decides how to display each result status.

---

### S-1 IngredientExtractionService [R2] (was ReceiptExtractionService)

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

### S-2 RecipePipeline (shared, Q5: A)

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

### S-3 FollowUpService (Q7: A)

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

### S-4 PlannerService

**Responsibility**: Planner entry, Generator-to-Planner handoff, and shopping list.

| Operation | Orchestration |
|---|---|
| `propose` | Build `PlanRequest(source="planner")` -> `pipeline.run` |
| `from_generator` | Copy current plan, preferences, and confirmed list into `PlannerState`; no model call (US-PLN-04) |
| `shopping_list` | `domain.shopping.build_shopping_list(plan, confirmed, manual_marks, unmarked)`; recalculated every time the plan changes (FR-9.9) |

Store-unit hints come from each `RecipeIngredient.store_unit_hint` produced during generation (Q9: A). When the same ingredient has different hints across dishes, the builder chooses one by a rule set in Functional Design.

---

### S-5 Cross-Cutting Patterns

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

---

<!-- Source: component-dependency.md -->
# Part: Component Dependencies

**[R2] Revision 2 (2026-12-05)**: dependencies unchanged in shape; the extraction service is renamed, Journey A shows both upload areas (receipts only in the demo), and Journey B starts from a fridge photo (CR-CQ3: C). Changed text marked **[R2]**.

### 1. Layer Dependencies

```mermaid
flowchart TD
    UI["UI layer<br/>app.py, pages, widgets, SessionStore"]
    SV["Service layer<br/>extraction, pipeline, follow-up, planner, prompts"]
    DM["Domain layer<br/>models, results, pure functions"]
    IF["Infrastructure layer<br/>config, llm_client, image_prep,<br/>preferences_store, data_loader, logging"]
    API["Anthropic API<br/>HTTPS"]
    FS["Local files<br/>data/*.json, .receiptchef/preferences.json"]

    UI --> SV
    UI --> DM
    UI --> IF
    SV --> DM
    SV --> IF
    IF --> DM
    IF --> API
    IF --> FS
```

**Text alternative**: UI depends on services, domain, and infrastructure (for config, image preparation, and the preferences store). Services depend on domain and infrastructure (LLM client, data). Infrastructure depends on domain models only and talks to the Anthropic API and local files. Domain depends on nothing. There are no cycles.

**Rules**:
- `domain/` has no I/O and no imports from other project layers.
- Only `infra/llm_client.py` imports `anthropic`; only UI files import `streamlit`.
- Services depend on the `LLMClient` protocol, never on `AnthropicLLMClient` directly; `app.py` wires the real client.

---

### 2. Dependency Matrix

Rows depend on columns ("X" = direct dependency).

| Component | SessionStore | Extraction | Pipeline | FollowUp | Planner | Prompts | Domain | Config | LLM client | Image prep | Prefs store | Data loader | Logging |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| App shell | X | X | X | X | X | | X | X | X | | X | X | X |
| Onboarding / Settings pages | X | | | | | | X | | | | X | | |
| Generator page | X | X | | X | X | | X | | | X | | | |
| Planner page | X | | | X | X | | X | | | | | | |
| Widgets | | | | | | | X | | | | | | |
| SessionStore | | | | | | | X | | | | | | |
| IngredientExtractionService **[R2]** | | | | | | X | X | | X | | | | X |
| RecipePipeline | | | | | | X | X | | X | | | | X |
| FollowUpService | | | X | | | X | X | | X | | | | X |
| PlannerService | | | X | | | | X | | | | | | |
| Prompts | | | | | | | X | | | | | | |
| LLM client | | | | | | | X | X | | | | | X |
| Image prep | | | | | | | X | | | | | | |
| Prefs store | | | | | | | X | | | | | | |
| Data loader | | | | | | | X | | | | | | |

---

### 3. Communication Patterns

| Pattern | Used for |
|---|---|
| Direct synchronous calls | All component interaction (single-process Streamlit app) |
| Constructor injection | `LLMClient`, reference data, and dietary terms passed into services |
| Result objects with status enums | Service -> UI outcomes (Q11: B) |
| Session-scoped state | SessionStore wraps `st.session_state`; services are stateless |
| File I/O | Preferences store (read / write / delete); data loader (read only, once) |
| Outbound HTTPS | LLM client -> Anthropic API only |

---

### 4. Data Flows for the Journeys

#### Journey A - Generator happy path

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
    G->>ES: extract(receipts, photos=[])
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

**Text alternative**: the page prepares each image, stores them, and calls the extraction service (**[R2]** with an empty photo list in this receipt-only journey), which makes one vision call per image in order. The user edits and confirms the list; the page calls the pipeline, which generates, calculates, checks, and returns an `ok` result that is stored in the session.

#### Journey B - Fridge photo, Plan B, and a peanut allergy [R2]

**[R2] Intake (new first part, CR-CQ3: C)**:

```mermaid
sequenceDiagram
    participant U as User
    participant G as Generator page
    participant IP as image_prep
    participant ES as ExtractionService
    participant L as LLMClient
    participant IG as ingredients domain

    U->>G: Upload 1 fridge photo in the photo area
    G->>IP: prepare_image
    IP-->>G: PrepareResult ok
    U->>G: Extract ingredients
    G->>ES: extract(receipts=[], photos=[photo])
    ES->>L: vision_json with photo prompt
    L-->>ES: items incl. unclear greens with alternatives, Unknown container, peanut butter
    ES->>IG: merge_extractions
    IG-->>ES: rows with source Photo 1
    ES-->>G: ExtractionResult
    U->>G: Pick bok choy, remove container, confirm
    G->>IG: resolve_unclear then to_confirmed
    IG-->>G: ConfirmedIngredientList incl. peanut butter
```

**Text alternative**: Omar uploads one fridge photo. The service reads it with the photo prompt; the result includes an unclear leafy green with alternatives, an "Unknown container", and a jar of peanut butter. He picks "bok choy", removes the container, and confirms. Peanut butter stays on the confirmed list; the dietary check later keeps it out of every dish. If photo work is cut, this part is replaced by one receipt in the receipt area.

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

#### Journey C - Generator to Planner

1. Generator page -> `RecipePipeline.run` -> `insufficient_ingredients` with missing list.
2. User clicks "What else do I need to buy?" -> `FollowUpService.handle_action(identify_additional)` -> `domain.shopping.additional_items` (no model call).
3. User clicks "Make a shopping list" -> `PlannerService.from_generator(result, confirmed)` -> SessionStore planner state (no model call).
4. Planner page -> `PlannerService.shopping_list(...)` -> `domain.shopping.build_shopping_list` auto-marks confirmed items.

#### Journey D - Planner from scratch

1. Planner page -> `PlannerService.propose(description, preferences, dietary)` -> `RecipePipeline.run(source="planner")` -> `ok`.
2. User changes to 2 dishes -> `FollowUpService.handle_action(change_dish_count, drop_dish_index)` -> local removal, `apply_totals`, `check_plan` -> `plan_updated`.
3. Planner page -> `PlannerService.shopping_list(...)` recalculated from the updated plan.
4. User marks rice and onions -> `shopping_list(..., manual_marks={"rice", "onion"})`.

---

### 5. Story-to-Component Coverage

| Epic | Main components |
|---|---|
| ONB | C-01, C-02, C-05, C-07, C-24, C-18 |
| UPL | C-03, C-07, C-08, C-12, C-13, C-15, C-23 (**[R2]** incl. UPL-04) |
| REV | C-03, C-06, C-07, C-15 (**[R2]** incl. REV-04) |
| GEN | C-06, C-09, C-12, C-16, C-17, C-18, C-19, C-25 |
| RES | C-06, C-16 |
| PLB | C-06, C-09, C-17, C-18 |
| FUP | C-06, C-07, C-10, C-09, C-20 |
| PLN | C-04, C-11, C-20, C-09 |
| ERR | C-22, C-07, C-06 |
| TRU | C-01, C-21, C-23, C-26, C-06, C-12 |

All **[R2]** 35 stories map to at least one component.

---
