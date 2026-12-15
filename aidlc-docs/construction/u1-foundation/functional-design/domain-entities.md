# U1 Foundation - Domain Entities

**Unit**: U1 Foundation | **Depth**: Minimal (R3-Q1 A) | **Date**: 2026-12-14
**Source**: `component-methods.md` Sections 1, 2, 6, 7 (Application Design Revision 3). This file adds the field rules and the decisions taken in U1 Functional Design (marked **U1-Dn**, listed in `business-rules.md` Section 6).

---

## 1. Shared Contracts Created by U1

U1 creates `domain/models.py` and `domain/results.py` with the full initial set from `component-methods.md` Sections 1 and 2, **except** `IconEntry` / `IconCatalog` (added by U3, C-27). Later units may add models; changing an existing field follows the shared-contract rule (`unit-of-work.md` Section 4).

All models are Pydantic v2 `BaseModel` with `model_config = ConfigDict(extra="forbid", frozen=True)` (**U1-D1**). Frozen models keep session state from being changed in place by accident; widgets return new objects. Lists inside frozen models are still lists, so code never mutates them; it builds new models with `model_copy(update=...)`.

### 1.1 Entities U1 uses directly

| Entity | Fields (type, rule) | Notes |
|---|---|---|
| `DietaryOption` (StrEnum) | `peanuts`, `tree_nuts`, `dairy`, `eggs`, `gluten`, `shellfish`, `vegetarian`, `vegan`, `halal`, `no_pork`, `no_beef` | Display labels in `frontend-components.md` (FR-1.2) |
| `DietaryPreferences` | `options: frozenset[DietaryOption]`; `other_text: str \| None` (stripped, 1-200 chars, empty -> `None`); `onboarding_state: Literal["saved", "none", "skipped"]` | Invariant BR-P3: `none` and `skipped` have no options and no text. `saved` with no options and no text is stored as `none` (BR-P2). |
| `PreferencesLoadResult` | `status: Literal["missing", "ok", "corrupt"]`; `preferences: DietaryPreferences \| None` | `preferences` is set only when `status == "ok"` |
| **U1-D2** `PreferencesFile` | `schema_version: Literal[1]`; `preferences: DietaryPreferences` | On-disk wrapper so the format can change later; any other version is `corrupt` |
| **U1-D3** `PromptMessage` | `role: Literal["user", "assistant"]`; `text: str` (non-empty) | Built by `services/prompts.py` (U2 to U5) |
| **U1-D3** `PromptParts` | `system: str` (non-empty); `messages: list[PromptMessage]` (1+, first and last are `user`) | Was named in Application Design but not defined; placed in `domain/` because infrastructure (C-22) may import only `domain` |
| **U1-D3** `PreparedImage` | `data: bytes` (1 byte to 10 MB); `media_type: Literal["image/jpeg", "image/png", "image/webp"]` | Was named in Application Design but not defined. Created by C-23 (U2); in memory only (NFR-2.2) |
| `LLMResponse[M]` (generic) | `status: Literal["ok", "unavailable", "invalid_output"]`; `value: M \| None`; `error_kind: ErrorKind \| None` | Invariant BR-L4: `ok` has a value and no `error_kind`; the other two have no value and an `error_kind` |
| **U1-D4** `ErrorKind` (Literal) | `"network"`, `"timeout"`, `"rate_limit"`, `"auth"`, `"server"`, `"api_error"`, `"validation"`, `"max_tokens"`, `"refusal"`, `"sample_mode"` | A fixed set, so an error kind can never carry prompt, receipt, or key text (NFR-2.6, US-TRU-01 Scenario 2) |
| `ChatTurn` | `role`; `text: str` (`user` text max 500 chars, NFR-2.4) | Used by SessionStore |

### 1.2 Entities U1 defines for later units

`Cuisine`, `CalorieRange`, `ItemStatus`, `ExtractedItem`, `IngredientRow`, `ConfirmedIngredientList`, `RecipePreferences`, `RecipeIngredient`, `Dish`, `MealPlan`, `CheckProblem`, `ShoppingListItem`, `ShoppingList`, `FollowUpAction`, and the results `PrepareResult`, `ImageExtraction`, `ExtractionResult`, `PipelineResult`, `FollowUpResult`, with the fields in `component-methods.md` Sections 1 and 2 and these length rules from NFR-2.4: ingredient names max 60 characters, `ConfirmedIngredientList.items` max 60, `FollowUpAction.replacement` max 60, `ExtractedItem.image_index` 0 to 2.

**U1-D5**: model fields that the model itself fills in (`Dish.kcal`, `MealPlan.total_kcal`, `changes_from_request`) default to `None` / `[]`, so the same models can be used as output schemas by U3. U3 may still define narrower output schemas in `services/` (as U2 does with `ReceiptExtractionSchema`); that is U3's decision.

---

## 2. Settings (C-21, `infra/config.py`)

| Field | Source | Rule |
|---|---|---|
| `api_key: str \| None` | `ANTHROPIC_API_KEY` (from the environment or the project `.env`) | Empty, whitespace, or the placeholder `your_api_key_here` -> `None` (**U1-D6**, adapted from the prototype) |
| `model: str` | `RECEIPTCHEF_MODEL` | Default `claude-sonnet-5-5` (NFR-1.3) |
| `preferences_path: Path` | `RECEIPTCHEF_PREFERENCES_PATH` | Default `<project root>/.receiptchef/preferences.json` (**U1-D7**; the variable lets tests use a temporary folder) |
| `effort: Literal["low", "medium", "high"]` | `RECEIPTCHEF_EFFORT` | Default `low` (**U1-D8**, `nfr-requirements.md` NR-4) |
| (location of `.env`) | `RECEIPTCHEF_DOTENV_PATH` | Default `<project root>/.env`; already-set environment variables win (**U1-D20**) |

`Settings` is a frozen Pydantic model with `__repr__` hiding `api_key` (`SecretStr`, **U1-D9**), so printing settings never shows the key.

---

## 3. Session State (C-07, `ui/session.py`)

U1 implements SessionStore over `st.session_state` with one key per method pair and typed getters (`None` when empty). U1 includes every method in `component-methods.md` Section 3 whose types exist after U1: `dietary`, `images`, `extraction`, `rows`, `confirmed_list`, `recipe_preferences`, `current_result` / `push_result` / `previous_result`, `conversation` / `append_turn`. `planner_state` is added by U5 and `sample_mode` by the U1 Could slot.

**U1-D10** (new methods): `preferences_changed() -> bool` / `set_preferences_changed(changed: bool)`. Settings sets the flag when preferences are saved while a plan is shown (US-ONB-03 Scenario 3); U3 reads it to offer regeneration and clears it.

---

## 4. Testable Properties (PBT-01)

| ID | Property | Kind | Component | Rule |
|---|---|---|---|---|
| TP-1 | For any valid `DietaryPreferences`, `save` then `load` returns `status="ok"` and an equal value | Round-trip | C-24 | PBT-02 |
| TP-2 | For every U1 model and generated instance, `model_validate_json(m.model_dump_json()) == m` (covers the models used across units; each later unit adds its models' strategies) | Round-trip | C-13, C-14 | PBT-02 |
| TP-3 | For any bytes written to the preferences file, `load` returns `ok`, `corrupt`, or (no file) `missing`, and never raises | Invariant (total function) | C-24 | PBT-03 |
| TP-4 | For any input to the preferences constructor helper, the result satisfies BR-P2 / BR-P3 (`none` / `skipped` have no options or text; `other_text` is `None` or 1-200 stripped characters) | Invariant | C-13 | PBT-03 |
| TP-5 | For any mapped SDK exception, `AnthropicLLMClient` returns `status="unavailable"`, `value=None`, an `error_kind` from the fixed set, and the response never contains the exception message text | Invariant | C-22 | PBT-03 |
| TP-6 | For any `LLMResponse`, the status / value / `error_kind` combination satisfies BR-L4 | Invariant | C-14 | PBT-03 |

Example-based tests cover the rest (retry count, logging allow-list, settings parsing, routing). Generators live in `tests/strategies.py` (PBT-07): `dietary_preferences()`, `preferences_inputs()`, `prompt_parts()`, `prepared_images()`, `llm_responses()`, plus one strategy per shared model used by TP-2.
